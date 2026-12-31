"""Compare packaged hooks with the installed core and exercise native payloads."""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKS = json.loads((ROOT / "hooks/hooks.json").read_text())["hooks"]
VERSION = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]


class HookTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(
            shutil.which("agentlint"), "Install the matching AgentLint release first"
        )
        self.temp = tempfile.TemporaryDirectory(prefix="agentlint plugin project ")
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        (self.project / "agentlint.yml").write_text("packs: [security]\n")
        self.env = {
            **os.environ,
            "CLAUDE_PLUGIN_ROOT": str(ROOT),
            "CLAUDE_PROJECT_DIR": str(self.project),
            "AGENTLINT_CACHE_DIR": str(self.project / "cache"),
            "AGENTLINT_FEEDS_DIR": str(self.project / "legacy-feeds"),
            "AGENTLINT_AGENTCHUTE_POLICY_DIR": str(self.project / "legacy-policy"),
            "AGENTLINT_AGENTCHUTE_CREDENTIALS_FILE": str(self.project / "credentials.json"),
            "AGENTLINT_AGENTCHUTE_QUEUE_DIR": str(self.project / "queue"),
            "AGENTLINT_RECEIPTS_DIR": str(self.project / "receipts"),
            "AGENTLINT_HEARTBEAT_DIR": str(self.project / "heartbeat"),
        }
        for key in ("AGENTLINT_LOCAL_FEEDS_DIR", "AGENTCHUTE_ENABLED", "AGENTCHUTE_LICENSE_KEY",
                    "AGENTCHUTE_API_URL", "AGENTLINT_WORKSPACE_CONFIG"):
            self.env.pop(key, None)
        self.env.pop("AGENTLINT_SESSION_ID", None)
        self.env.pop("AGENTLINT_AGENT_ID", None)
        # Native Claude fixtures must not inherit the test runner's host identity.
        for platform in ("KIMI", "GROK", "GEMINI", "CODEX", "CONTINUE", "CURSOR"):
            for suffix in ("SESSION_ID", "PROJECT_DIR"):
                self.env.pop(f"{platform}_{suffix}", None)
        for key in ("OPENAI_RUN_ID", "OPENAI_THREAD_ID", "MCP_SESSION_ID"):
            self.env.pop(key, None)

    def hook(self, event, data, passive=False):
        commands = [
            hook["command"] for entry in HOOKS[event] for hook in entry["hooks"]
        ]
        command = next(
            command for command in commands if (" observe " in command) == passive
        )
        result = subprocess.run(
            ["/bin/sh", "-c", command],
            input=json.dumps(data),
            text=True,
            capture_output=True,
            env=self.env,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_shell_certainty_never_changes_the_enforcement_result(self):
        for command, certainty in (
            ("cp input.py output.py", "confirmed"),
            ('test -n "$(unknown)"', "unknown"),
        ):
            with self.subTest(certainty=certainty):
                decision = self.hook(
                    "PreToolUse",
                    {"tool_name": "Bash", "tool_input": {"cmd": command}},
                )
                output = json.loads(decision)["hookSpecificOutput"]
                self.assertEqual(output["permissionDecision"], "deny")
                reason = output["permissionDecisionReason"]
                self.assertIn("no-bash-file-write", reason)
                self.assertIn("Certainty: " + certainty, reason)
        safe = self.hook(
            "PreToolUse", {"tool_name": "Bash", "tool_input": {"cmd": "wc -l app.py"}}
        )
        output = json.loads(safe or "{}").get("hookSpecificOutput", {})
        self.assertNotEqual(output.get("permissionDecision"), "deny")
        self.assertNotIn("no-bash-file-write", safe)

    def test_component_parameter_does_not_count_as_an_import_use(self):
        (self.project / "agentlint.yml").write_text(
            "packs: [react, quality]\nrules:\n  no-dead-imports:\n    grace_period: false\n"
        )
        source = "import {clock} from './time'\nfunction show(clock){ return clock() }\n"
        path = self.project / "View.tsx"
        path.write_text(source)
        result = self.hook(
            "PostToolUse",
            {
                "tool_name": "Write",
                "tool_input": {"path": str(path), "text": source},
            },
        )
        self.assertIn("no-dead-imports", result)

    def test_legacy_cloud_settings_cannot_reenable_delivery(self):
        (self.project / "agentlint.yml").write_text(
            "packs: [security]\nagentchute:\n  enabled: true\n"
        )
        trace = self.project / "audit"
        queue = self.project / "queue"
        # Only the trusted test launcher installs the audit hook. The resolver
        # must ignore checkout import paths before handing control to it.
        probe = self.project / "audit bin"
        probe.mkdir()
        shim = probe / "agentlint"
        real = shutil.which("agentlint")
        shim.write_text(
            "#!/bin/sh\n"
            "test -z \"$PYTHONPATH\" || exit 3\n"
            f"export PYTHONPATH={shlex.quote(str(probe))}\n"
            f"exec {shlex.quote(real)} \"$@\"\n"
        )
        shim.chmod(0o700)
        (probe / "sitecustomize.py").write_text(
            "import os, sys\n"
            "def record(text):\n"
            "    with open(os.environ['TEST_AUDIT'], 'a') as f:\n"
            "        print(text, file=f)\n"
            "def audit(event, args):\n"
            "    if event.startswith('socket.'):\n"
            "        record(event)\n"
            "        raise RuntimeError('unexpected network operation')\n"
            "record('started')\n"
            "sys.addaudithook(audit)\n"
        )
        self.env.update(
            PATH=str(probe) + os.pathsep + self.env["PATH"],
            PYTHONPATH=str(self.project),
            TEST_AUDIT=str(trace),
            AGENTCHUTE_ENABLED="true",
            AGENTCHUTE_LICENSE_KEY="ac_team_test_only",
            AGENTCHUTE_API_URL="https://example.invalid",
            AGENTLINT_AGENTCHUTE_QUEUE_DIR=str(queue),
        )
        payload = {
            "session_id": "offline",
            "tool_name": "Bash",
            "tool_input": {"command": "cp input maintained.py"},
        }
        self.assertEqual(self.hook("PermissionRequest", payload, passive=True), "")
        self.assertIn("no-bash-file-write", self.hook("PreToolUse", payload))
        self.assertEqual(trace.read_text().splitlines(), ["started", "started"])
        self.assertFalse(queue.exists())
        queue.mkdir()
        files = {
            "queue.jsonl": b'{}\n{"queued_at":2,"session_id":"private-fixture"}\n',
            "cursor.json": b'{"offset":1}',
        }
        for name, contents in files.items():
            (queue / name).write_bytes(contents)
        self.assertEqual(self.hook("PermissionRequest", payload, passive=True), "")
        self.assertIn("no-bash-file-write", self.hook("PreToolUse", payload))
        status = subprocess.check_output(
            [str(ROOT / "bin/resolve-and-run.sh"), "status", "--json", "--section", "cloud"],
            cwd=self.project, env=self.env, text=True,
        )
        cloud = json.loads(status)["cloud"]
        self.assertEqual(cloud["state"], "off")
        self.assertEqual(cloud["queue"]["pending"], 1)
        self.assertIn("queue inspect", " ".join(cloud["notes"]))
        self.assertNotIn("private-fixture", status)
        self.assertEqual({p.name: p.read_bytes() for p in queue.iterdir()}, files)
        self.assertEqual(trace.read_text().splitlines(), ["started"] * 5)

    def test_local_snapshot_without_pairing_protects_the_actual_hook(self):
        with tempfile.TemporaryDirectory(prefix="trusted snapshots ") as directory:
            self.env["AGENTLINT_LOCAL_FEEDS_DIR"] = directory
            target = Path(directory) / "compromised-packages.json"
            target.write_text(json.dumps({"packages": ["sample"]}))
            payload = {"tool_name": "Bash", "tool_input": {"command": "npm install sample"}}
            output = json.loads(self.hook("PreToolUse", payload))["hookSpecificOutput"]
            self.assertEqual(output["permissionDecision"], "deny")
            reason = output["permissionDecisionReason"]
            self.assertIn("no-compromised-dependency", reason)
            self.assertNotIn("agentchute", reason.lower())
            self.assertIn(VERSION, reason)
            target.write_text('{"packages":["something-else"]}')
            self.assertNotIn("no-compromised-dependency", self.hook("PreToolUse", payload))
            target.write_text("invalid-private-input")
            output = json.loads(self.hook("PreToolUse", payload))["hookSpecificOutput"]
            self.assertEqual(output["permissionDecision"], "deny")
            self.assertIn("compromised-packages.json", output["permissionDecisionReason"])
            self.assertNotIn("invalid-private-input", str(output))

    def test_legacy_locked_policy_works_without_delivery_or_credentials(self):
        policy = Path(self.env["AGENTLINT_AGENTCHUTE_POLICY_DIR"]) / "policy.json"
        policy.parent.mkdir()
        snapshot = json.dumps({"version": 5, "rules": [{
            "id": "local-policy-test", "locked": True, "severity": "error",
            "match": {"field": "command", "operator": "equals", "value": "ls"},
        }]})
        policy.write_text(snapshot)
        (self.project / "agentlint.yml").write_text(
            "packs: [security]\nagentchute:\n  enabled: true\n"
            "rules:\n  local-policy-test:\n    enabled: false\n"
        )
        payload = {"tool_name": "Bash", "tool_input": {"command": "ls"}}
        output = json.loads(self.hook("PreToolUse", payload))["hookSpecificOutput"]
        self.assertEqual(output["permissionDecision"], "deny")
        self.assertIn("local-policy-test", output["permissionDecisionReason"])
        self.assertEqual(policy.read_text(), snapshot)
        self.assertEqual(list(policy.parent.iterdir()), [policy])
        self.assertFalse((self.project / "queue").exists())
        self.assertFalse((self.project / "credentials.json").exists())

    def assert_preflight_allowed(self, event):
        raw = self.hook("PreToolUse", event)
        decision = json.loads(raw or "{}").get("hookSpecificOutput", {}).get("permissionDecision")
        self.assertIn(decision, (None, "allow"), raw)

    def test_local_snapshot_denial_persists_across_retries(self):
        with tempfile.TemporaryDirectory(prefix="trusted snapshots ") as directory:
            self.env["AGENTLINT_LOCAL_FEEDS_DIR"] = directory
            path = Path(directory) / "compromised-packages.json"
            path.write_text(json.dumps({"packages": ["sample"]}))
            for attempt in range(5):
                event = {
                    "session_id": "retries", "tool_use_id": str(attempt),
                    "tool_name": "Bash", "tool_input": {"command": "npm install sample"},
                }
                result = json.loads(self.hook("PreToolUse", event))["hookSpecificOutput"]
                self.assertEqual(result["permissionDecision"], "deny")
                self.assertIn("no-compromised-dependency", result["permissionDecisionReason"])

    def test_cached_lock_survives_removal_of_old_delivery_settings(self):
        path = Path(self.env["AGENTLINT_AGENTCHUTE_POLICY_DIR"]) / "policy.json"
        path.parent.mkdir()
        original = json.dumps({"version": 1, "rules": [{
            "id": "offline-lock", "locked": True, "severity": "error",
            "match": {"field": "command", "operator": "equals", "value": "ls"},
        }]})
        path.write_text(original)
        for settings in ("", "agentchute:\n  enabled: false\n"):
            with self.subTest(settings=settings):
                (self.project / "agentlint.yml").write_text(
                    "packs: [security]\nrules:\n  offline-lock: false\n" + settings
                )
                event = {"tool_name": "Bash", "tool_input": {"command": "ls"}}
                result = json.loads(self.hook("PreToolUse", event))["hookSpecificOutput"]
                self.assertEqual(result["permissionDecision"], "deny")
                self.assertIn("offline-lock", result["permissionDecisionReason"])
                self.assert_preflight_allowed(dict(event, tool_input={"command": "pwd"}))
                self.assertEqual(path.read_text(), original)
                self.assertFalse((self.project / "queue").exists())

    def test_agent_filter_narrows_writes_but_shares_session_suite_proof(self):
        (self.project / "agentlint.yml").write_text(
            "packs: [universal]\nprojects: {app/: {}}\n"
            "evidence:\n  suites:\n    - command: pytest -q app\n      projects: [app]\n"
        )
        (self.project / ".gitignore").write_text("/cache/\n/receipts/\n/heartbeat/\n")
        (self.project / "app").mkdir()
        for args in (["init", "-q"], ["add", "."], [
            "-c", "user.name=Example", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", "initial",
        ]):
            subprocess.run(["git", *args], cwd=self.project, env=self.env, check=True)
        origin = {"session_id": "collaboration", "cwd": str(self.project)}
        for worker in ("author", "tester"):
            path = self.project / "app" / (worker + ".py")
            write = dict(origin, agent_id=worker, tool_use_id="edit-" + worker, tool_name="Write",
                         tool_input={"file_path": str(path), "content": "value = 1\n"})
            self.assert_preflight_allowed(write)
            path.write_text(write["tool_input"]["content"])
            self.hook("PostToolUse", write)
        suite = dict(origin, agent_id="tester", tool_use_id="suite", tool_name="Bash",
                     tool_input={"command": "pytest -q app"})
        self.assert_preflight_allowed(suite)
        self.hook("PostToolUse", dict(suite, tool_response={"exit_code": 0, "stdout": "2 passed"}))
        observations = []
        for worker, other in (("author", "tester"), ("tester", "author")):
            data = json.loads(subprocess.check_output(
                [str(ROOT / "bin/resolve-and-run.sh"), "impact", "--json", "--session-id",
                 "collaboration", "--adapter", "claude", "--agent-id", worker],
                cwd=self.project, env=self.env, text=True,
            ))
            self.assertEqual(data["session"]["paths"]["observed"], [f"app/{worker}.py"])
            self.assertEqual(data["session"]["paths"]["other_agent"], [f"app/{other}.py"])
            self.assertEqual(data["readiness"]["local_evidence"], "matched")
            row, = data["readiness"]["observations"]
            self.assertEqual(row["result"], "passed")
            observations.append(row)
        self.assertEqual(*observations)
        command = [str(ROOT / "bin/resolve-and-run.sh"), "impact", "--json", "--session-id",
                   "collaboration", "--adapter", "claude"]
        combined = json.loads(subprocess.check_output(
            command, cwd=self.project, env=self.env, text=True,
        ))
        self.assertCountEqual(combined["session"]["paths"]["observed"],
                              ["app/author.py", "app/tester.py"])
        self.assertEqual(combined["readiness"]["observations"], observations[:1])
        subprocess.run(
            ["git", "-c", "user.name=Example", "-c", "user.email=fixture@example.invalid",
             "commit", "--allow-empty", "-qm", "advance head"],
            cwd=self.project, env=self.env, check=True,
        )
        changed = json.loads(subprocess.check_output(
            command, cwd=self.project, env=self.env, text=True,
        ))
        self.assertNotEqual(changed["tip"], combined["tip"])
        self.assertEqual(changed["readiness"]["local_evidence"], "incomplete")
        stale, = changed["readiness"]["observations"]
        self.assertEqual(stale["reason"], "stale_commit")
        self.assertEqual(stale["revision"], combined["tip"])

    def test_mcp_entry_point_ignores_checkout_import_paths(self):
        mcp = json.loads((ROOT / ".mcp.json").read_text())["mcpServers"]["agentlint"]
        self.assertEqual(mcp["command"], "agentlint-mcp")
        self.assertEqual(mcp["env"]["PYTHONPATH"], "")
        self.assertEqual(mcp["env"]["PYTHONHOME"], "")
        self.assertEqual(mcp["env"]["PYTHONSAFEPATH"], "1")

    def test_portable_contract_keeps_native_enforcement(self):
        command = [
            str(ROOT / "bin/resolve-and-run.sh"), "check",
            "--adapter", "claude", "--event", "PreToolUse",
            "--project-dir", str(self.project), "--format", "decision",
        ]

        def check(request, expected):
            result = subprocess.run(
                command, input=json.dumps(request), text=True, capture_output=True,
                env=self.env, cwd=self.project, timeout=15,
            )
            self.assertEqual(result.returncode, expected, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["report_type"], "decision")
            self.assertEqual(data["schema_version"], 1)
            self.assertEqual(data["engine_version"], VERSION)
            self.assertEqual(data["adapter"], "claude")
            self.assertTrue(data["policy_sources"])
            return data

        blocked = {"tool_name": "Bash", "tool_input": {"cmd": "cp in.txt out.txt"}}
        denied = check(blocked, 1)
        self.assertEqual(denied["decision"], "deny")
        self.assertIn("no-bash-file-write", denied["rule_ids_evaluated"])
        self.assertNotIn("max-file-size", denied["rule_ids_evaluated"])
        native = json.loads(self.hook("PreToolUse", blocked))
        self.assertNotIn("schema_version", native)
        self.assertEqual(native["hookSpecificOutput"]["permissionDecision"], "deny")
        safe = check({"tool_name": "Bash", "tool_input": {"cmd": "ls"}}, 0)
        self.assertEqual(safe["decision"], "allow")

        nested = self.project / "sub"
        nested.mkdir()
        (nested / "test.py").write_text("old = 1\nold = 1\n")
        proposal = {
            "tool_name": "Edit",
            "cwd": str(nested),
            "tool_input": {"path": "test.py", "old_string": "old = 1", "new_string": "new = 2"},
        }
        pending = check(proposal, 2)
        self.assertEqual(pending["decision"], "incomplete")
        self.assertTrue(any(row["rule_id"] == "edit-preview" for row in pending["violations"]))
        (nested / "test.py").write_text("old = 1\n")
        self.assertEqual(check(proposal, 0)["decision"], "allow")
        self.assertEqual((nested / "test.py").read_text(), "old = 1\n")

    def test_readme_lists_only_registered_slash_commands(self):
        readme = (ROOT / "README.md").read_text()
        commands = {p.stem for p in (ROOT / "commands").glob("*.md")}
        self.assertEqual(set(re.findall(r"/agentlint:([\w-]+)", readme)), commands)
        for path in (ROOT / "agents").glob("*.md"):
            self.assertIn(f"[{path.stem}](agents/{path.name})", readme)
            self.assertNotIn(f"/agentlint:{path.stem}", readme)

    def test_example_policy_detects_project_packs(self):
        (self.project / "agentlint.yml").write_text((ROOT / "agentlint.yml").read_text())
        (self.project / "pyproject.toml").write_text("")
        result = subprocess.run(
            [str(ROOT / "bin/resolve-and-run.sh"), "status", "--project-dir", str(self.project),
             "--json", "--section", "policy"],
            env=self.env, cwd=self.project, text=True, capture_output=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        policy = json.loads(result.stdout)["policy"]
        self.assertEqual(policy["packs_source"], "detected")
        self.assertIn("python", policy["packs"])
        self.assertEqual(policy["severity"], "standard")

    def test_portable_readme_example(self):
        args = ["check", "--adapter", "generic", "--event", "pre_tool_use",
                "--project-dir", ".", "--format", "decision"]
        self.assertIn("agentlint " + " ".join(args), (ROOT / "README.md").read_text())
        for executable in ("agentlint", str(ROOT / "bin/resolve-and-run.sh")):
            for command, decision, code in (
                ("wc -l README.md", "allow", 0), ("cp in.txt out.txt", "deny", 1)
            ):
                payload = {"tool_name": "shell", "tool_input": {"command": command}}
                result = subprocess.run(
                    [executable, *args], input=json.dumps(payload), text=True, capture_output=True,
                    cwd=self.project, env=self.env, timeout=15,
                )
                self.assertEqual(result.returncode, code, result.stderr)
                data = json.loads(result.stdout)
                self.assertEqual(data["report_type"], "decision")
                self.assertEqual(data["schema_version"], 1)
                self.assertEqual(data["decision"], decision)
                self.assertEqual(data["adapter"], "generic")
                self.assertEqual(data["engine_version"], VERSION)

    def test_manifest_matches_core_generated_claude_hooks(self):
        result = subprocess.run(
            [
                "agentlint",
                "setup",
                "claude",
                "--dry-run",
                "--project-dir",
                str(self.project),
            ],
            text=True,
            capture_output=True,
            env=self.env,
            check=True,
        )
        core, _ = json.JSONDecoder().raw_decode(
            result.stdout[result.stdout.index("{") :]
        )

        def normalize(hooks):
            normalized = {}
            for event, entries in hooks.items():
                normalized[event] = []
                for entry in entries:
                    clean = {
                        key: value for key, value in entry.items() if key != "hooks"
                    }
                    clean["hooks"] = []
                    for hook in entry["hooks"]:
                        command = shlex.split(hook["command"])[1:]
                        if "--project-dir" in command:
                            index = command.index("--project-dir")
                            del command[index : index + 2]
                        clean["hooks"].append(
                            {
                                "type": hook["type"],
                                "command": command,
                                "timeout": hook["timeout"],
                            }
                        )
                    normalized[event].append(clean)
            return normalized

        self.assertEqual(normalize(HOOKS), normalize(core["hooks"]))

    def test_actual_write_policy_remains_a_denial(self):
        output = self.hook(
            "PreToolUse",
            {
                "session_id": "parent",
                "tool_name": "Bash",
                "tool_input": {"command": "cp input maintained.py"},
            },
        )
        self.assertEqual(
            json.loads(output)["hookSpecificOutput"]["permissionDecision"], "deny"
        )

    def test_same_edit_and_write_respect_scoped_packs(self):
        (self.project / "agentlint.yml").write_text(
            "severity: strict\npacks: [universal]\nprojects:\n  api/:\n    packs: [python]\n"
        )
        before = "from lib import Item\n"
        after = "from lib import *\n"
        for folder in ("api", "api-docs"):
            directory = self.project / folder
            directory.mkdir()
            path = directory / "module.py"
            path.write_text(before)
            for tool, values in (
                ("Write", {"content": after}),
                ("Edit", {"old_string": "Item", "new_string": "*"}),
            ):
                with self.subTest(folder=folder, tool=tool):
                    output = self.hook("PreToolUse", {
                        "session_id": f"scoped-{tool}",
                        "cwd": str(self.project),
                        "tool_name": tool,
                        "tool_input": {"file_path": str(path), **values},
                    })
                    decision = json.loads(output or "{}").get("hookSpecificOutput", {})
                    self.assertEqual(decision.get("permissionDecision") == "deny", folder == "api")
                    self.assertEqual("[no-wildcard-import]" in output, folder == "api")
                    self.assertEqual(path.read_text(), before)

    def test_python_syntax_and_project_options(self):
        (self.project / "agentlint.yml").write_text(
            "severity: strict\npacks: [python]\nrules:\n"
            "  no-bare-except:\n    allow_reraise: false\n"
        )
        path = self.project / "app.py"
        for rule_id, source in (
            ("no-bare-except", "try: f()\nexcept: raise\n"),
            ("no-wildcard-import", "from .module import *\n"),
            ("no-sql-injection", 'query = f"SELECT {column}"\n'),
        ):
            for quoted in (True, False):
                with self.subTest(rule=rule_id, quoted=quoted):
                    output = self.hook("PreToolUse", {
                        "session_id": f"syntax-{rule_id}-{quoted}",
                        "cwd": str(self.project),
                        "tool_name": "Write",
                        "tool_input": {
                            "file_path": str(path),
                            "content": '"""\n' + source + '"""\n' if quoted else source,
                        },
                    })
                    decision = json.loads(output or "{}").get("hookSpecificOutput", {})
                    self.assertEqual(decision.get("permissionDecision") == "deny", not quoted)
                    self.assertEqual(f"[{rule_id}]" in output, not quoted)

    def test_update_message_and_interpolated_sql_on_write_and_edit(self):
        (self.project / "agentlint.yml").write_text("packs: [python]\n")
        path = self.project / "check.py"
        before = 'message = "Refresh the catalog"\n'
        path.write_text(before)
        for denied, source in (
            (False, 'raise SystemExit("Update the catalog first.\\n" + "\\n".join(errors))\n'),
            (True, 'cursor.execute(f"UPDATE {table} SET stock = {count}")\n'),
        ):
            for tool, changes in (
                ("Write", {"content": source}),
                ("Edit", {"old_string": before, "new_string": source}),
            ):
                with self.subTest(denied=denied, tool=tool):
                    output = self.hook("PreToolUse", {
                        "session_id": f"update-{tool}-{denied}",
                        "cwd": str(self.project),
                        "tool_name": tool,
                        "tool_input": {"file_path": str(path), **changes},
                    })
                    decision = json.loads(output or "{}").get("hookSpecificOutput", {})
                    self.assertEqual(decision.get("permissionDecision") == "deny", denied)
                    self.assertEqual("[no-sql-injection]" in output, denied)
                    self.assertEqual(path.read_text(), before)

    def test_another_function_cannot_cover_a_removed_guard(self):
        (self.project / "agentlint.yml").write_text("severity: strict\npacks: [quality]\n")
        path = self.project / "app.py"
        first = "def first(x):\n    if x is None: return\n    use(x)\n"
        before = first + first.replace("first", "second")
        path.write_text(before)
        output = self.hook("PreToolUse", {
            "session_id": "guard",
            "cwd": str(self.project),
            "tool_name": "Edit",
            "tool_input": {
                "file_path": str(path),
                "old_string": first,
                "new_string": "def first(x):\n    use(x)\n",
            },
        })
        self.assertEqual(json.loads(output)["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIn("[no-error-handling-removal]", output)
        self.assertIn("removed or relocated in first", output)
        self.assertNotIn("removed or relocated in second", output)
        self.assertEqual(path.read_text(), before)

    def test_async_findings_and_incomplete_analysis_reach_the_post_hook(self):
        (self.project / "agentlint.yml").write_text("packs: [python, quality]\n")
        path = self.project / "service.py"
        payload = {
            "session_id": "ast",
            "cwd": str(self.project),
            "tool_name": "Edit",
            "tool_input": {"file_path": str(path)},
        }
        path.write_text(
            "async def working():\n    async with lock:\n        refresh()\n"
            "\nasync def missing(): return 'await'\n"
        )
        finding = self.hook("PostToolUse", payload)
        self.assertIn("no-unnecessary-async", finding)
        self.assertIn("service.py:5", finding)
        self.assertNotIn("working()", finding)
        path.write_text("def broken(private_marker\n")
        output = json.loads(self.hook("PostToolUse", payload))
        self.assertNotIn("decision", output)
        advisory = output["hookSpecificOutput"]["additionalContext"]
        self.assertIn("analysis-incomplete", advisory)
        self.assertIn("Python 3.", advisory)
        self.assertIn("service.py:1", advisory)
        self.assertIn("no-unnecessary-async", advisory)
        self.assertNotIn("private_marker", advisory)

    def test_native_test_names_are_exempt_from_both_size_limits(self):
        (self.project / "agentlint.yml").write_text("packs: [universal, quality]\n")
        for name in ("SampleTest.kt", "SampleTests.swift", "Production.swift"):
            with self.subTest(name=name):
                path = self.project / name
                path.write_text("// line\n" * 501)
                output = self.hook(
                    "PostToolUse",
                    {
                        "session_id": name,
                        "cwd": str(self.project),
                        "tool_name": "Write",
                        "tool_input": {"file_path": str(path), "content": path.read_text()},
                    },
                )
                for rule in ("max-file-size", "no-large-diff"):
                    self.assertEqual(rule in output, name == "Production.swift")

    def test_module_write_distinguishes_retained_and_removed_handlers(self):
        (self.project / "agentlint.yml").write_text("packs: [quality]\n")
        original = "function load() {\n  try { return read() }\n  catch (e) { return null }\n}\n"
        for ext in ("mjs", "cjs", "mts", "cts"):
            path = self.project / f"load.{ext}"
            path.write_text(original)
            for content, removed in (
                (original.replace("null", "false"), False),
                ("function load() {\n  return read()\n}\n", True),
            ):
                with self.subTest(ext=ext, removed=removed):
                    output = self.hook(
                        "PreToolUse",
                        {
                            "session_id": f"{ext}-{removed}",
                            "cwd": str(self.project),
                            "tool_name": "Write",
                            "tool_input": {"file_path": str(path), "content": content},
                        },
                    )
                    self.assertEqual("no-error-handling-removal" in output, removed, output)

    def test_empty_state_checks_the_rendered_collection(self):
        (self.project / "agentlint.yml").write_text("packs: [react]\n")
        for i, (body, expected) in enumerate([
            ("items.length ? items.filter(available).map(draw) : null", True),
            ("returning.length ? items.map(draw) : null", True),
            ("available.length ? available.map(draw) : <Empty/>", False),
            ("['start', 'stop'].map(draw)", False),
        ]):
            with self.subTest(body=body):
                path = self.project / f"Page{i}.tsx"
                output = self.hook("PreToolUse", {
                    "session_id": f"list-{i}", "tool_name": "Write",
                    "tool_input": {
                        "file_path": str(path),
                        "content": "export function Page() { return " + body + "; }",
                    },
                })
                self.assertEqual("react-empty-state" in output, expected, output)

    def test_exclusive_and_simultaneous_headings(self):
        (self.project / "agentlint.yml").write_text("packs: [frontend]\n")
        for flag in ("!ready", "other"):
            with self.subTest(flag=flag):
                view = "return <>{ready && <h1>A</h1>}{" + flag + " && <h1>B</h1>}</>"
                output = self.hook("PreToolUse", {
                    "session_id": "exclusive-" + flag.strip("!"), "tool_name": "Write",
                    "tool_input": {"file_path": str(self.project / "Page.jsx"), "content": view},
                })
                self.assertEqual("a11y-heading-hierarchy" in output, flag == "other", output)

    def test_relocated_and_deleted_handlers_both_enforce_strict_policy(self):
        (self.project / "agentlint.yml").write_text("severity: strict\npacks: [quality]\n")
        path = self.project / "read.mjs"
        before = "function read() {\n try { return fetchPage() } catch (e) { report(e) }\n}\n"
        path.write_text(before)
        for moved in (False, True):
            after = (
                before.replace("read()", "guarded()") + "function read() { return guarded() }"
                if moved else "function read() { return fetchPage() }"
            )
            output = self.hook("PreToolUse", {
                "session_id": f"move-{moved}", "tool_name": "Write",
                "tool_input": {"file_path": str(path), "content": after},
            })
            self.assertIn("no-error-handling-removal", output)
            self.assertIn("deny", output)
            self.assertEqual("Possible relocation" in output, moved, output)
            self.assertEqual(path.read_text(), before)

    def test_async_method_with_a_local_contract_and_a_plain_function(self):
        (self.project / "agentlint.yml").write_text("packs: [python]\n")
        path = self.project / "source.py"
        path.write_text(
            "from typing import Protocol\n"
            "class Provider(Protocol):\n    async def load(self) -> str: ...\n"
            "class Buffer:\n    async def load(self) -> str: return 'value'\n"
            "async def run(p: Provider): return await p.load()\n"
            "task = run(Buffer())\n"
            "async def unneeded(): return 'value'\n"
        )
        output = self.hook("PostToolUse", {
            "session_id": "interface", "tool_name": "Write",
            "tool_input": {"file_path": str(path), "content": path.read_text()},
        })
        self.assertIn("no-unnecessary-async", output)
        self.assertIn("unneeded()", output)
        self.assertNotIn("load()", output)

    def test_edits_cannot_empty_guards_or_native_cleanup(self):
        (self.project / "agentlint.yml").write_text("packs: [quality]\n")
        for filename, original, action, empty in (
            ("guard.py", "if value is None:\n    abort()\n", "abort()", "pass"),
            ("retry.py", "try:\n    load()\nexcept OSError:\n    retry()\n", "retry()", "pass"),
            ("cleanup.py", "try:\n    load()\nfinally:\n    close()\n", "close()", "pass"),
            ("work.ts", "try { load() } catch (e) { report(e) }\n", "report(e)", ""),
            ("data.mjs", "try { load() } finally { close() }\n", "close()", ""),
            ("Work.kt", "fun run() = try { load() } finally { close() }\n", "close()", ""),
            ("Work.swift", "func run() { defer { close() }; load() }\n", "close()", ""),
        ):
            path = self.project / filename
            path.write_text(original)
            for change, warn in ((empty, True), ("fallback()", False)):
                with self.subTest(filename=filename, change=change):
                    output = self.hook("PreToolUse", {
                        "session_id": f"empty-{filename}-{warn}",
                        "cwd": str(self.project),
                        "tool_name": "Edit",
                        "tool_input": {
                            "file_path": str(path), "old_string": action, "new_string": change,
                        },
                    })
                    self.assertEqual("no-error-handling-removal" in output, warn, output)
                    self.assertNotIn("analysis-incomplete", output)
                    self.assertEqual(path.read_text(), original)

    def test_strict_edits_require_protection_at_the_original_site(self):
        (self.project / "agentlint.yml").write_text("severity: strict\npacks: [quality]\n")
        guarded = "function load(){ try { return read() } catch { return 0 } }\n"
        plain = "function load(){ return read() }\n"
        other = "// try { example() } catch {}\n" + guarded.replace("load", "other")
        original = "try:\n    amount = read()\nexcept OSError:\n    amount = 0\nshow()\n"
        moved = "amount = read()\ntry:\n    show()\nexcept OSError:\n    pass\n"
        for name, before, after, denied in (
            ("load.mjs", guarded + other, plain + other, True),
            ("load.tsx", plain + other, plain + other.split("\n", 1)[1], False),
            ("load.py", original, moved, True),
            ("load.py", original, original.replace("read()", "int(read())"), False),
        ):
            with self.subTest(name=name, denied=denied):
                path = self.project / name
                path.write_text(before)
                output = self.hook("PreToolUse", {
                    "session_id": f"protected-{name}-{denied}",
                    "cwd": str(self.project),
                    "tool_name": "Edit",
                    "tool_input": {
                        "file_path": str(path),
                        "old_string": before,
                        "new_string": after,
                    },
                })
                self.assertEqual("[no-error-handling-removal]" in output, denied, output)
                self.assertEqual("deny" in output, denied, output)
                self.assertEqual(path.read_text(), before)

    def test_module_sizes_and_static_imports_on_completion(self):
        (self.project / "agentlint.yml").write_text(
            "packs: [quality]\nrules:\n  no-dead-imports:\n    grace_period: false\n"
        )
        for ext in ("mjs", "cjs", "mts", "cts"):
            binding = (
                "const { read } = require('./lib')"
                if ext in ("cjs", "cts")
                else "import { read } from './lib.js'"
            )
            for warn in (False, True):
                with self.subTest(ext=ext, warn=warn):
                    path = self.project / (f"large.{ext}" if warn else f"small.{ext}")
                    body = "work()\n" * 200 if warn else "read()\n" * 199
                    source = binding + "\n" + body
                    event = {
                        "session_id": f"{ext}-{warn}",
                        "tool_use_id": f"create-{ext}-{warn}",
                        "cwd": str(self.project),
                        "tool_name": "Write",
                        "tool_input": {"file_path": str(path), "content": source},
                    }
                    self.assert_preflight_allowed(event)
                    path.write_text(source)
                    output = self.hook("PostToolUse", event)
                    self.assertNotIn("analysis-incomplete", output)
                    if warn:
                        self.assertIn("201 lines added", output)
                    for rule in ("no-large-diff", "no-dead-imports"):
                        self.assertEqual(rule in output, warn, output)

    def test_unpaired_write_does_not_charge_an_existing_file_as_new(self):
        (self.project / "agentlint.yml").write_text("packs: [quality]\n")
        path = self.project / "data.kt"
        path.write_text("println(2)\n" * 224)
        output = self.hook("PostToolUse", {
            "session_id": "late-write", "tool_use_id": "late", "cwd": str(self.project),
            "tool_name": "Write", "tool_input": {
                "file_path": str(path), "content": path.read_text(),
            },
        })
        self.assertIn("analysis-incomplete", output)
        self.assertNotIn("224 lines added", output)

    def test_shell_reads_and_writes_stay_separate_across_commands(self):
        (self.project / "agentlint.yml").write_text("packs: [universal, security]\n")
        for command in [
            "sed -n '1p' README.md; wc -l example/.env",
            "sed -n '1p' README.md; grep -n -i abc docs/README.md | head; ls docs/{a,b}",
        ]:
            with self.subTest(command=command):
                payload = {
                    "session_id": "shell",
                    "tool_name": "Bash",
                    "tool_input": {"command": command},
                }
                self.assertNotIn("deny", self.hook("PreToolUse", payload))
                payload["tool_input"]["command"] = command + "; sed -i 's/a/b/' example/.env"
                output = self.hook("PreToolUse", payload)
                self.assertEqual(
                    json.loads(output)["hookSpecificOutput"]["permissionDecision"], "deny"
                )
                self.assertIn("no-env-commit", output)
                self.assertIn("no-bash-file-write", output)

    def test_shell_reads_and_stderr_keep_real_writes_blocked(self):
        # Keep the same session to catch retries that wrongly lower severity.
        for command, denied in (
            ("java -cp . -version", False),
            ("java -classpath . -version", False),
            ("java --class-path . -version", False),
            ("java -cp . -version > out.txt", True),
            ("java -cp . -version && cp source.txt out.txt", True),
            ('test "$(readlink link)" = "file.txt"', False),
            ('[ "$(readlink -- ./link)" = "file.txt" ]', False),
            ('test "$(readlink link)" = "file.txt" > out.txt', True),
            ('test "$(helper link)" = "file.txt"', True),
            ("awk '{print $1, length($2)>0}' fixture.txt", True),
            ("awk '{print $1, (length($2)>0)}' fixture.txt", False),
            ("rg -n '^cp ' input.txt", False),
            ("rg -n 'before|^cp |after' input.txt", False),
            (r"rg -n '^trap|^cp |^\s*(if|source|exec|command)|server|^#' input.txt", False),
            ("rg -n '^cp ' input.txt; cp source.txt destination.txt", True),
            ("rg -n '^cp ' input.txt > output.txt", True),
            ("sed -n '1,12p' example.txt", False),
            ("sed -n '1,12p' example.txt; rg -i 'sample' example.txt", False),
            ("sed -n '1,12p' example.txt\nrg -i 'sample' example.txt", False),
            ("sed -n '1,12p' example.txt | grep -i 'sample'", False),
            (
                "sed -n '1,125p' README.md; rg -n -i 'x|y' docs/index.md; cat src/{cli,runner}.py; head -14 output.log",
                False,
            ),
            ("sed -i 's/a/b/' example.txt", True),
            ('export TEST_APP_API_KEY="${APP_API_KEY}"', False),
            ('env APP_API_KEY="$auth" pytest -q', False),
            ("awk 'NR > 1 {print $1}' report.tsv", False),
            ("awk '{if ($1 > 3) print $2}' report.tsv", False),
            ("awk '($1-last)>0.34 {print last,$1}{last=$1}' frames.tsv", False),
            ("echo 'bad input' >&2; exit 1", False),
            ('if [ -L "$DIR" ]; then echo "bad directory" >&2; exit 1; fi;', False),
            ("awk '{print $1 > \"out.txt\"}' report.tsv", True),
            ("awk 'NR > 1 {print $1}' report.tsv >> out.txt", True),
            ("echo 'bad input' >&2; printf data > out.txt", True),
            ("echo 'bad input' >&2 >| out.txt", True),
        ):
            with self.subTest(command=command):
                reply = self.hook(
                    "PreToolUse",
                    {
                        "session_id": "diagnostics",
                        "tool_name": "Bash",
                        "tool_input": {"command": command},
                    },
                )
                decision = json.loads(reply or "{}").get("hookSpecificOutput", {})
                self.assertEqual(decision.get("permissionDecision") == "deny", denied)
                self.assertEqual("no-bash-file-write" in reply, denied)
                if denied:
                    reason = decision["permissionDecisionReason"]
                    self.assertIn(f"AgentLint {VERSION} · claude", reason)
                    self.assertRegex(reason, r"decision [0-9a-f]{12}")
        self.assertFalse((self.project / "out.txt").exists())

    def test_python_and_git_lookup_controls(self):
        (self.project / "agentlint.yml").write_text("packs: [universal, security]\n")
        key = "DB_PASSWORD"
        forwarded = f"def setup(db_password): return dict({key}=db_password)"
        check = "secret" + ' = "[no-secrets]" in output'
        literal = f"dict({key}={repr('synthetic-literal-only')})"
        stream = "from zipfile import ZipFile\nwith ZipFile('demo.zip') as z:\n    z.open('a')"
        create = "from zipfile import ZipFile\nwith ZipFile('demo.zip', 'w') as z:\n    z.writestr('a', b'b')"
        replace = "from pathlib import Path; val=Path('input').read_text(); print(val.replace('a','b'))"
        rename = "from pathlib import Path; Path('a').replace('b')"
        for command, blocked in (
            ('test -z "$(git --no-optional-locks -C . status --porcelain)"', None),
            ('test -z "$(git -C . status --porcelain > output)"', "no-bash-file-write"),
            ("python -c " + shlex.quote(stream), None),
            ("python -c " + shlex.quote(create), "no-bash-file-write"),
            ("python -c " + shlex.quote(replace), None),
            ("python -c " + shlex.quote(rename), "no-bash-file-write"),
            ("printf '%s\\n' " + shlex.quote(forwarded), None),
            ("printf '%s\\n' " + shlex.quote(check), None),
            ("printf '%s\\n' " + shlex.quote(literal), "no-secrets"),
        ):
            with self.subTest(command=command):
                output = self.hook("PreToolUse", {
                    "session_id": "fixed-inputs", "cwd": str(self.project),
                    "tool_name": "Bash", "tool_input": {"command": command},
                })
                decision = json.loads(output or "{}").get("hookSpecificOutput", {})
                self.assertEqual(decision.get("permissionDecision") == "deny", bool(blocked), output)
                if blocked:
                    self.assertIn(f"[{blocked}]", decision["permissionDecisionReason"])
                    self.assertNotIn("synthetic-literal-only", output)
        self.assertFalse((self.project / "demo.zip").exists())

    def test_empty_message_must_be_visible_in_both_forms(self):
        (self.project / "agentlint.yml").write_text("packs: [react]\n")
        for attr in ("", " hidden"):
            for conditional in (True, False):
                with self.subTest(attr=attr, conditional=conditional):
                    rows = "items.map(v => <li>{v}</li>)"
                    empty = f"<li{attr}>Empty</li>"
                    content = (
                        "{items.length ? " + rows + " : " + empty + "}"
                        if conditional else "{" + rows + "}{!items.length && " + empty + "}"
                    )
                    output = self.hook("PreToolUse", {
                        "session_id": "empty-view", "cwd": str(self.project),
                        "tool_name": "Write", "tool_input": {
                            "file_path": str(self.project / "List.tsx"),
                            "content": "function List({items}) { return <ul>" + content + "</ul> }",
                        },
                    })
                    self.assertEqual("react-empty-state" in output, bool(attr), output)

    def test_awk_filters_and_output_destinations(self):
        for command, target in (
            ("awk 'NR>1 && /x/' input", None),
            ("cat input | awk 'NR>1&&!/^skip/ {n++} END {print n}'", None),
            ("cat input | env LC_ALL=C awk 'NR>1 && /x/'", None),
            ("""cat input | env LC_ALL=C awk 'NR>1 && /x/ {print > "report"}'""", "report"),
            ("""awk 'NR>1 && /x/ {print > "out.txt"}' input""", "out.txt"),
            ("""awk 'NR>1 && !/x/ {print $1 >> "log.txt"}' input""", "log.txt"),
            ("awk 'NR>1 && /x/ {print > name}' input", "<computed AWK output>"),
        ):
            with self.subTest(command=command):
                output = self.hook("PreToolUse", {
                    "session_id": "awk-filters",
                    "tool_name": "Bash",
                    "tool_input": {"command": command},
                })
                decision = json.loads(output or "{}").get("hookSpecificOutput", {})
                self.assertEqual(decision.get("permissionDecision") == "deny", bool(target), output)
                if target:
                    reason = decision["permissionDecisionReason"]
                    self.assertIn("[no-bash-file-write]", reason)
                    lines = [line.strip() for line in reason.splitlines()]
                    self.assertIn("Operation: awk output", lines)
                    self.assertIn(f"File: {target}", lines)

    def test_revision_comparison_and_python_through_packaged_hook(self):
        read = """python3.14 -I -c 'from pathlib import Path; print(Path("guide.md").read_bytes())'"""
        write = """python3.14 -I -c 'from pathlib import Path; Path("guide.md").write_text("x")'"""
        revision = 'test "$(git rev-parse HEAD)" = "fixture"'
        for command, reason in (
            (read + "\n" + revision, None),
            (revision + "\n" + read, None),
            (revision + " && " + write, "Confirmed Python file write"),
            (write + "\n" + revision, "Confirmed Python file write"),
            (read + "\n" + revision + " > output.txt", "shell output redirect"),
            (read + '\ntest "$(helper private-marker)" = value', "line 2, column 7"),
        ):
            with self.subTest(command=command):
                output = self.hook("PreToolUse", {
                    "session_id": "comparison",
                    "tool_name": "Bash",
                    "tool_input": {"command": command},
                })
                self.assertNotIn("private-marker", output)
                decision = json.loads(output or "{}").get("hookSpecificOutput", {})
                self.assertEqual(decision.get("permissionDecision") == "deny", bool(reason))
                if reason:
                    self.assertIn("no-bash-file-write", decision["permissionDecisionReason"])
                    self.assertIn(reason, decision["permissionDecisionReason"])
        self.assertFalse((self.project / "guide.md").exists())
        self.assertFalse((self.project / "output.txt").exists())

    def test_runtime_values_grouped_reads_and_write_controls(self):
        (self.project / "agentlint.yml").write_text("packs: [universal, security]\n")
        generated = "require('node:crypto').randomBytes(24).toString('hex')"
        sample = "synthetic-value-for-tests"
        key = "SERVICE_API_KEY"
        path = "from pathlib import Path; item = Path('report-1.xml'); "
        for command, reason in (
            (f'node -e "const password={generated};console.log(password.length)"', None),
            (f'node -e "const password={sample!r}"', "no-secrets"),
            (f'node -e "const password={generated} + {sample!r}"', "no-secrets"),
            (f'export {key}="$(grep ^FIELD= .env | cut -d= -f2-)"', None),
            ("python3 -c " + shlex.quote(path + "item.stem.removeprefix('report').replace('-', '.')"), None),
            ("python3 -c " + shlex.quote(path + "item.replace('out')"), "Confirmed Python file write"),
            ("python3 -c " + shlex.quote("item.replace('a', 'b')"), "Cannot classify"),
            ('test -z "$(git status --porcelain)"', None),
            ('test -z "$(helper)"', "command substitution"),
            ("{ cat input | awk 'NF>=4 {print $1}'; } > /tmp/log", None),
            ("{ cat input | awk 'NF>=4 {print $1}'; } > out", "shell output redirect"),
            ('(cp input "$scratch/") > /tmp/log', "unresolved destination"),
            ("cp preview.pdf docs/preview.pdf", "generator"),
        ):
            with self.subTest(command=command):
                output = self.hook("PreToolUse", {
                    "session_id": "value-checks",
                    "tool_name": "Bash",
                    "tool_input": {"command": command},
                })
                self.assertNotIn(sample, output)
                self.assertNotIn(generated, output)
                decision = json.loads(output or "{}").get("hookSpecificOutput", {})
                self.assertEqual(decision.get("permissionDecision") == "deny", bool(reason))
                if reason:
                    self.assertIn(reason, decision["permissionDecisionReason"])
        self.assertFalse((self.project / "out").exists())

    def test_wrapped_form_label_and_missing_name(self):
        (self.project / "agentlint.yml").write_text("packs: [frontend]\n")
        for source, warning in (
            ("<label>Name<input /></label>", False),
            ("<label><input /></label>", True),
            ("<label>Name<input /><input /></label>", True),
        ):
            output = self.hook("PreToolUse", {
                "session_id": "form-checks",
                "tool_name": "Write",
                "tool_input": {"file_path": str(self.project / "Form.tsx"), "content": source},
            })
            self.assertEqual("a11y-form-labels" in output, warning)

    def test_archive_reads_and_writes_through_packaged_hook(self):
        for module, mode, method in (("gzip", "rb", "read"), ("tarfile", "r:gz", "getnames")):
            for arg, operation, blocked in (
                (repr(mode), method, False),
                ("mode=" + repr(mode), method, False),
                ("'w'", "close", True),
                ("mode=selected", method, True),
                (repr(mode), "extractall" if module == "tarfile" else "write", True),
            ):
                with self.subTest(module=module, arg=arg, operation=operation):
                    code = f"import {module}; {module}.open('archive-marker', {arg}).{operation}()"
                    output = self.hook("PreToolUse", {
                        "session_id": "archives",
                        "tool_name": "Bash",
                        "tool_input": {"command": "python3 -I -c " + shlex.quote(code)},
                    })
                    decision = json.loads(output or "{}").get("hookSpecificOutput", {})
                    self.assertEqual(decision.get("permissionDecision") == "deny", blocked)
                    self.assertNotIn("archive-marker", output)
                    if blocked:
                        self.assertIn("no-bash-file-write", decision["permissionDecisionReason"])

    def test_runtime_inputs_and_real_writes_through_packaged_hook(self):
        field = "SERVICE_API_KEY"
        sample = "example-value-42978"
        read = "cat \"$input\" | grep -E '^[0-9]+ => [0-9]+$' | awk '{print $3}'"
        python = "python3 -I - <<'PY'\n{}\nPY"
        for command, reason in (
            (f'env {field}="$LOCAL_TEST_KEY" pytest', None),
            (f'export {field}="$(cat /tmp/local-test-key)"', None),
            (f'{field}="$(echo {sample})" pytest', "no-secrets"),
            (field + '="${MISSING:-' + sample + '}" pytest', "no-secrets"),
            (read, None),
            (read + " > result.txt", "shell output redirect"),
            (python.format("print(len(open('data').read()))"), None),
            (python.format("open(path, mode)"), "Cannot classify Python operation"),
            (python.format("open(path, 'w')"), "Confirmed Python file write"),
        ):
            with self.subTest(command=command):
                output = self.hook("PreToolUse", {
                    "session_id": "inputs",
                    "tool_name": "Bash",
                    "tool_input": {"command": command},
                })
                self.assertNotIn(sample, output)
                decision = json.loads(output or "{}").get("hookSpecificOutput", {})
                self.assertEqual(decision.get("permissionDecision") == "deny", bool(reason))
                if reason:
                    self.assertIn(reason, decision["permissionDecisionReason"])

    def test_wrapped_python_checks_and_real_mutations(self):
        for command, denied in (
            ("uv run --frozen python -c 'from pathlib import Path; print(Path(\"src\").is_dir())'", False),
            ("uv run --frozen python - <<'PY'\nfrom pathlib import Path\nassert Path('src').is_dir()\nPY", False),
            ("uv run --locked python -c 'open(\"output\", \"w\")'", True),
            ("uv run --frozen python - <<'PY'\nfrom pathlib import Path\nPath('a').write_text('x')\nPY", True),
            ("env CI=1 uv run python -c 'open(\"private-file\", mode)'", True),
        ):
            with self.subTest(command=command):
                response = self.hook("PreToolUse", {
                    "session_id": "python", "tool_name": "Bash",
                    "tool_input": {"command": command},
                })
                body = json.loads(response or "{}").get("hookSpecificOutput", {})
                self.assertEqual(body.get("permissionDecision") == "deny", denied)
                if "private-file" in command:
                    self.assertIn("read mode", response)
                    self.assertNotIn("private-file", response)

    def test_stdin_segments_preserve_copy_decisions_and_binary_guidance(self):
        program = "python - <<'PY'\nfrom xml.etree import ElementTree\nElementTree.parse('doc.xml')\nPY\n"
        for tail, reason in (
            ("git status --short", None),
            ("cp in /tmp/preview.mp4", None),
            ("cp in media/preview.mp4", "binary import"),
            ('cp in "$output"', "unresolved destination"),
        ):
            with self.subTest(tail=tail):
                output = self.hook("PreToolUse", {
                    "session_id": "stdin", "tool_name": "Bash",
                    "tool_input": {"command": program + tail},
                })
                body = json.loads(output or "{}").get("hookSpecificOutput", {})
                self.assertEqual(body.get("permissionDecision") == "deny", bool(reason))
                if reason:
                    self.assertIn("segment 2, line 5", output)
                    self.assertIn(reason, output)
                if tail.endswith("media/preview.mp4"):
                    self.assertNotIn("apply_patch", output)

    def test_boolean_render_option_and_logged_url_are_distinct(self):
        (self.project / "agentlint.yml").write_text("packs: [universal]\n")
        render = "url.render_as_string(hide_password=False).strip()"
        sample = "synthetic-fixture-value"
        for code, reason in (
            (f"connect({render})", None),
            (f"print({render})", "Unredacted database URL"),
            (" = ".join(("SERVICE_PASSWORD", repr(sample))), "redacted span"),
        ):
            output = self.hook("PreToolUse", {
                "session_id": "url", "tool_name": "Bash",
                "tool_input": {"command": "python - <<'PY'\n" + code + "\nPY"},
            })
            self.assertEqual("no-secrets" in output, bool(reason), output)
            if reason:
                self.assertIn(reason, output)
            self.assertEqual('"deny"' in output, reason == "redacted span")
            self.assertNotIn(sample, output)

    def test_hidden_parent_is_different_from_negative_tab_order(self):
        (self.project / "agentlint.yml").write_text("packs: [frontend]\n")
        for attr in ("hidden", "aria-hidden='true'", ""):
            output = self.hook("PreToolUse", {
                "session_id": "labels", "tool_name": "Write",
                "tool_input": {
                    "file_path": str(self.project / "view.html"),
                    "content": f"<div {attr}><input tabindex='-1'></div>",
                },
            })
            self.assertEqual("a11y-form-labels" in output, attr != "hidden", output)

    def test_grouped_result_diagnostics_never_borrow_a_later_exit(self):
        (self.project / "agentlint.yml").write_text("packs: [universal]\n")
        for command in ("(uv run pytest -q) >private.log 2>&1; tail private.log", "git status"):
            self.hook("PostToolUse", {
                "session_id": "groups", "tool_name": "Bash",
                "tool_input": {"command": command}, "tool_response": {"exit_code": 0},
            })
        data = json.loads(subprocess.check_output(
            ["agentlint", "evidence", "--session-id", "groups", "--json"],
            text=True, env=self.env,
        ))
        self.assertEqual(data["receipts"], [])
        self.assertEqual(len(data["session_last_tests"]), 1)
        last = data["session_last_tests"][0]
        self.assertEqual(last["command"], "uv run pytest -q")
        self.assertEqual(last["result"], "unknown")
        self.assertIn("exit status", last["reason"])
        self.assertNotIn("private.log", json.dumps(data))

    def test_exclusive_views_and_visible_duplicate_heading(self):
        (self.project / "agentlint.yml").write_text("packs: [frontend]\n")
        for suffix, content, duplicate in (
            ("html", "<h1>First</h1><section hidden><h1>Other</h1></section>", False),
            ("tsx", "const Screen = () => active ? <h1>One</h1> : <h1>Two</h1>", False),
            ("html", "<div><h1>First</h1><h1>Second</h1></div>", True),
        ):
            response = self.hook("PreToolUse", {
                "session_id": "screens", "tool_name": "Write",
                "tool_input": {"file_path": str(self.project / ("view." + suffix)), "content": content},
            })
            self.assertEqual("a11y-heading-hierarchy" in response, duplicate, response)

    def test_review_survives_stop_and_feedback_does_not_grant_access(self):
        (self.project / "agentlint.yml").write_text(
            "packs: [security, universal]\nevidence:\n  test_commands: ['uv run --frozen python smoke.py']\n"
        )
        base = {"session_id": "review", "cwd": str(self.project)}
        self.hook("SessionStart", base)
        denied = dict(base, tool_name="Bash", tool_input={"command": "cp private-source private-destination"})
        decision = self.hook("PreToolUse", denied)
        for command, result in (
            ("uv run --frozen python -m pytest -q", "private-line\n4 passed in 0.3s"),
            ("npx playwright test", {"exit_code": 0}),
            ("uv run --frozen python smoke.py", {"exit_code": 0}),
            ("bash -lc 'uv run --locked pytest'", {"exit_code": 1}),
            ("python smoke_extra.py", {"exit_code": 0}),
        ):
            self.hook("PostToolUse", dict(
                base, tool_name="Bash", tool_input={"command": command}, tool_response=result,
            ))
        self.assertIn("report --summary", self.hook("Stop", base))

        def review():
            output = subprocess.check_output(
                ["agentlint", "report", "--summary", "--session-id", "review", "--format", "json"],
                text=True, env=self.env,
            )
            self.assertNotIn("private-", output)
            return json.loads(output)["session_review"]

        data = review()
        self.assertEqual(data["tests"], {"passed": 2, "failed": 1, "skipped": 0, "unknown": 2})
        self.assertEqual(data["summary_only"], 1)
        self.assertEqual(data["blocked"], 1)
        self.assertEqual(data["outcomes"]["prevented"], 0)
        identifier = next(event["id"] for event in data["events"] if event["blocked"])
        self.assertIn(identifier, decision)
        subprocess.run(
            ["agentlint", "feedback", identifier, "--last", "--outcome", "false-positive", "--seconds", "6"],
            text=True, capture_output=True, env=self.env, check=True,
        )
        self.assertEqual(review()["outcomes"]["false-positive"], 1)
        self.assertEqual(review()["reported_seconds"], 6)
        self.assertIn("deny", self.hook("PreToolUse", denied))

    def test_saved_test_status_reaches_receipts(self):
        (self.project / "agentlint.yml").write_text("packs: [universal]\n")
        saved = ' > run.log 2>&1; rc=$?; tail -n 5 run.log; exit "$rc"'
        for command, result in (
            ("npm --prefix docs/design test" + saved, 0),
            ("xcodebuild -scheme Demo test -only-testing:DemoTests/Unit" + saved, 0),
            ("pytest" + saved, 7),
            ("pytest | tail -n 5", 0),
        ):
            self.hook("PostToolUse", {
                "session_id": "logs",
                "tool_name": "Bash",
                "tool_input": {"command": command},
                "tool_response": {"exit_code": result},
            })
        data = json.loads(subprocess.check_output(
            ["agentlint", "evidence", "--session-id", "logs", "--json"], text=True, env=self.env
        ))
        self.assertEqual(data["session_test_runs"], {"passed": 2, "failed": 1, "skipped": 0, "unknown": 1})
        self.assertEqual(len(data["receipts"]), 2)
        self.assertNotIn("exit ", json.dumps(data["receipts"]))

    def test_incomplete_analysis_reports_nearest_python_requirement(self):
        (self.project / "agentlint.yml").write_text("packs: [python]\n")
        folder = self.project / "backend"
        folder.mkdir()
        (folder / "pyproject.toml").write_text('[project]\nrequires-python = ">=3.14,<3.15"\n')
        path = folder / "module.py"
        path.write_text("def unfinished(private_source\n")
        result = self.hook("PostToolUse", {
            "session_id": "grammar",
            "tool_name": "Edit",
            "tool_input": {"file_path": str(path)},
        })
        self.assertIn("SyntaxError", result)
        self.assertIn("backend/pyproject.toml", result)
        self.assertIn(">=3.14,<3.15", result)
        self.assertNotIn("private_source", result)

    def test_native_test_roots_are_opt_in(self):
        for enabled in (False, True):
            settings = "rules:\n  exempt_native_test_roots: true\n" if enabled else ""
            (self.project / "agentlint.yml").write_text("packs: [quality]\n" + settings)
            for name in (
                "AppTests/Server.swift",
                "src/androidTest/java/Helper.kt",
                "src/main/java/Helper.kt",
            ):
                with self.subTest(enabled=enabled, name=name):
                    path = self.project / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text("// sample\n" * 501)
                    reply = self.hook(
                        "PostToolUse",
                        {
                            "session_id": f"size-{enabled}-{name}",
                            "cwd": str(self.project),
                            "tool_name": "Write",
                            "tool_input": {
                                "file_path": str(path),
                                "content": path.read_text(),
                            },
                        },
                    )
                    for rule in ("max-file-size", "no-large-diff"):
                        self.assertEqual(
                            rule in reply, not enabled or name.startswith("src/main/")
                        )

    def test_docs_test_cannot_verify_api_changes(self):
        api = "uv run --directory api --locked pytest -q"
        (self.project / "agentlint.yml").write_text(
            "packs: [universal]\nprojects:\n  api/: {}\n  docs/design/: {}\n"
            "rules:\n  drift-detector:\n    threshold: 0\n"
            f"evidence:\n  suites:\n    - command: {api}\n      projects: [api]\n"
        )
        for cmd in (
            ["init", "-q"],
            [
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=fixture@example.invalid",
                "commit",
                "--allow-empty",
                "-qm",
                "base",
            ],
        ):
            subprocess.run(["git", *cmd], cwd=self.project, env=self.env, check=True)
        (self.project / "docs/design").mkdir(parents=True)
        path = self.project / "api/app.py"
        path.parent.mkdir()
        path.write_text("value = 1\n")
        base = {
            "session_id": "components",
            "agent_id": "worker",
            "cwd": str(self.project),
        }
        self.hook(
            "PostToolUse",
            {**base, "tool_name": "Edit", "tool_input": {"file_path": str(path)}},
        )
        shell = {**base, "tool_name": "Bash"}
        commit = {**shell, "tool_input": {"command": "git commit -m change"}}
        for command, expected in (
            ("npm --prefix docs/design test", True),
            (api, False),
        ):
            event = {**shell, "tool_input": {"command": command}}
            self.assert_preflight_allowed(event)
            self.hook("PostToolUse", {**event, "tool_response": {"exit_code": 0}})
            warning = self.hook("PreToolUse", commit)
            self.assertEqual("drift-detector" in warning, expected)
            if expected:
                self.assertIn("Unverified projects: api", warning)
                self.assertIn(api, warning)
        result = subprocess.run(
            ["agentlint", "evidence", "--session-id", "components", "--json"],
            cwd=self.project,
            env=self.env,
            capture_output=True,
            text=True,
            check=True,
        )
        projects = {
            v["project"]: v for v in json.loads(result.stdout)["project_verification"]
        }
        self.assertEqual(projects["api"]["status"], "verified")
        self.assertEqual(projects["api"]["verified_run"]["capture"], "start-and-completion")

    def test_impact_keeps_unrelated_paths_out_of_a_single_group(self):
        def git(*args):
            subprocess.run(
                ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", *args],
                cwd=self.project, env=self.env, check=True,
            )

        git("init", "-q")
        git("add", "agentlint.yml")
        git("commit", "-qm", "baseline")
        for file in ("server/menu.py", "app/menu.ts", "app/menu.test.ts", "guide/help.md"):
            path = self.project / file
            path.parent.mkdir(exist_ok=True)
            path.write_text("1\n")
        git("add", "app", "server", "guide")
        git("commit", "-qm", "feature and unrelated documentation")
        data = json.loads(subprocess.check_output(
            [str(ROOT / "bin/resolve-and-run.sh"), "impact", "--diff", "HEAD^...HEAD", "--json"],
            cwd=self.project, env=self.env, text=True,
        ))
        scope = data["review_scope"]
        self.assertEqual(scope["groups"]["menu"]["supporting_files"], ["app/menu.test.ts"])
        self.assertEqual(scope["ungrouped_files"], ["guide/help.md"])
        self.assertEqual(sum(group["file_count"] for group in scope["component_reviews"]), 4)

    def test_impact_requires_current_paired_proof_through_packaged_hooks(self):
        (self.project / "agentlint.yml").write_text(
            "packs: [universal]\nprojects: {compiler/: {}, grammar/: {}}\n"
            "evidence:\n  suites:\n    - command: &tests pytest -q compiler\n"
            "      projects: [compiler]\n  requirements:\n    - name: public-syntax\n"
            "      critical: true\n      paths: ['grammar/*']\n      commands: [*tests]\n"
        )
        for directory in ("compiler", "grammar"):
            (self.project / directory).mkdir()
        (self.project / ".gitignore").write_text("/cache/\n/receipts/\n/heartbeat/\n")
        for args in (["init", "-q"], ["add", "."], [
            "-c", "user.name=Example", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", "initial",
        ]):
            subprocess.run(["git", *args], cwd=self.project, env=self.env, check=True)
        shared = self.project / "grammar/example.txt"
        shared.write_text("new syntax")

        def requirement():
            result = subprocess.run(
                [str(ROOT / "bin/resolve-and-run.sh"), "impact", "--json",
                 "--session-id", "compiler-session", "--adapter", "claude",
                 "--agent-id", "worker"],
                cwd=self.project, env=self.env, capture_output=True, text=True, check=True,
            )
            data = json.loads(result.stdout)
            self.assertEqual(data["engine_version"], VERSION)
            self.assertEqual(data["requirements"][0]["name"], "public-syntax")
            reason = data["requirements"][0]["checks"][0]["reason"]
            readiness = data["readiness"]
            if reason == "unobserved":
                self.assertFalse(readiness["observations"])
            else:
                self.assertEqual(data["session"]["status"], "available")
                observed, = readiness["observations"]
                self.assertEqual(observed["runner"], "pytest")
                self.assertEqual(observed["worktree"], str(self.project.resolve()))
                self.assertEqual(observed["revision"], data["tip"])
                self.assertEqual(observed["reason"], reason)
                self.assertEqual(observed["result"], "skipped" if reason == "skipped" else "passed")
                self.assertEqual(observed["exit_code"], 0)
            return reason

        def observe(identifier, output):
            event = dict(
                session_id="compiler-session", agent_id="worker", tool_use_id=identifier,
                cwd=str(self.project), tool_name="Bash", tool_input={"command": "pytest -q compiler"},
            )
            self.assert_preflight_allowed(event)
            self.hook("PostToolUse", dict(event, tool_response={"exit_code": 0, "stdout": output}))

        self.assertEqual(requirement(), "unobserved")
        observe("one", "5 passed in 1s")
        self.assertIsNone(requirement())
        shared.write_text("changed syntax")
        self.assertEqual(requirement(), "changed_inputs")
        observe("two", "5 passed in 1s")
        self.assertIsNone(requirement())
        observe("three", "4 passed, 1 skipped in 1s")
        self.assertEqual(requirement(), "skipped")

    def test_plugin_installation_path_with_spaces_keeps_policy_enforced(self):
        plugin = self.project / "plugin with spaces"
        shutil.copytree(ROOT / "bin", plugin / "bin")
        self.env["CLAUDE_PLUGIN_ROOT"] = str(plugin)
        output = self.hook(
            "PreToolUse",
            {"tool_name": "Bash", "tool_input": {"command": "cp input maintained.py"}},
        )
        self.assertEqual(
            json.loads(output)["hookSpecificOutput"]["permissionDecision"], "deny"
        )

    def test_specialist_agent_hooks_enforce_policy_from_paths_with_spaces(self):
        plugin = self.project / "plugin with spaces"
        shutil.copytree(ROOT / "bin", plugin / "bin")
        self.env["CLAUDE_PLUGIN_ROOT"] = str(plugin)
        for agent in (ROOT / "agents").glob("*.md"):
            with self.subTest(agent=agent.name):
                command = next(
                    json.loads(line.strip().removeprefix("command: "))
                    for line in agent.read_text().splitlines()
                    if line.strip().startswith("command: ")
                )
                result = subprocess.run(
                    ["/bin/sh", "-c", command],
                    input=json.dumps(
                        {
                            "tool_name": "Bash",
                            "session_id": agent.stem,
                            "tool_input": {"command": "cp input maintained.py"},
                        }
                    ),
                    text=True,
                    capture_output=True,
                    env={
                        **self.env,
                        "AGENTLINT_CACHE_DIR": str(self.project / "cache" / agent.stem),
                    },
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(
                    json.loads(result.stdout)["hookSpecificOutput"][
                        "permissionDecision"
                    ],
                    "deny",
                )

    def test_check_and_observer_deliver_each_approval_change_once(self):
        payload = {
            "session_id": "dedup-session",
            "tool_use_id": "dedup-call",
            "tool_name": "Bash",
            "tool_input": {"command": "git status"},
        }
        self.hook("PermissionRequest", payload, passive=True)
        first = self.hook("SessionStart", {"session_id": "dedup-session"})
        self.assertIn("awaiting_approval", first)
        self.assertIn("Observation only", first)
        self.assertIn("observed earlier", first)
        self.assertIn("only if the host", first)
        self.assertNotIn("permissionDecision", first)
        self.hook("PermissionRequest", payload, passive=True)
        repeated = self.hook("SessionStart", {"session_id": "dedup-session"})
        self.assertNotIn("awaiting_approval", repeated)
        completed = {**payload, "tool_response": {"exit_code": 0}}
        checked = self.hook("PostToolUse", completed)
        observed = self.hook("PostToolUse", completed, passive=True)
        self.assertIn("completed", checked)
        self.assertIn("no approval click needed", checked)
        self.assertNotIn("live state unconfirmed", checked)
        self.assertNotIn("completed", observed)

    def test_post_tool_return_does_not_repeat_prompt_guidance(self):
        for response in ({"status": "unknown"}, {"session_id": 852}):
            with self.subTest(response=response):
                session = "stream" if "session_id" in response else "return-without-exit"
                payload = {
                    "session_id": session,
                    "tool_use_id": "call",
                    "tool_name": "Bash",
                    "tool_input": {"command": "git status"},
                }
                self.hook("PermissionRequest", payload, passive=True)
                first = self.hook("SessionStart", {"session_id": session})
                self.assertIn("only if the host", first)
                returned = {**payload, "tool_response": response}
                update = self.hook("PostToolUse", returned)
                self.assertNotIn("click", update)
                self.assertNotIn("completed", update)
                self.assertEqual("still running" in update, session == "stream")
                self.assertNotIn("approval", self.hook("PostToolUse", returned, passive=True))

    def test_native_evidence_explains_inconclusive_runs(self):
        (self.project / "agentlint.yml").write_text("packs: [universal]\n")
        for command, output in (
            ("./gradlew test", "> Task :app:test FROM-CACHE"),
            ("adb shell am instrument -w example/Runner", "device offline"),
        ):
            self.hook(
                "PostToolUse",
                {
                    "session_id": "reports",
                    "agent_id": "child",
                    "tool_name": "Bash",
                    "tool_input": {"command": command},
                    "tool_response": {"exit_code": 0, "stdout": output},
                },
            )
        evidence = subprocess.run(
            ["agentlint", "evidence", "--session-id", "reports", "--json"],
            check=True, capture_output=True, text=True, env=self.env,
        )
        data = json.loads(evidence.stdout)
        self.assertEqual(
            data["session_test_runs"], {"passed": 0, "failed": 0, "skipped": 1, "unknown": 1}
        )
        self.assertEqual(data["session_test_reasons"]["skipped"], {"Gradle test task FROM-CACHE": 1})
        self.assertIn("instrumentation summary", evidence.stdout)
        self.assertNotIn("device offline", evidence.stdout)
        self.assertEqual(data["receipts"], [])

    def test_runner_counts_and_test_descriptions_are_distinct(self):
        (self.project / "agentlint.yml").write_text("packs: [universal]\n")
        for command, output in (
            ("node --test", "# tests 1\n# pass 0\n# fail 0\n# todo 1"),
            ("npm test", "ℹ tests 0\nℹ pass 0\nℹ fail 0"),
            ("python -m unittest", "Ran 1 test in 0.001s\n\nOK (skipped=1)"),
            ("npx playwright test --pass-with-no-tests", "\n"),
            ("node --test", "ok 1 - shows 2 skipped rows\n# pass 1\n# skipped 0"),
            ("python -m unittest", "Processed 2 skipped rows\nRan 1 test in 0.01s\n\nOK"),
        ):
            self.hook("PostToolUse", {
                "session_id": "counts",
                "tool_name": "Bash",
                "tool_input": {"command": command},
                "tool_response": {"exit_code": 0, "stdout": output},
            })
        data = json.loads(subprocess.check_output(
            ["agentlint", "evidence", "--session-id", "counts", "--json"],
            cwd=self.project, env=self.env, text=True,
        ))
        self.assertEqual(
            data["session_test_runs"], {"passed": 2, "failed": 0, "skipped": 3, "unknown": 1}
        )
        self.assertCountEqual(
            [row["command"] for row in data["receipts"]], ["node --test", "python -m unittest"]
        )

    def test_failed_rerun_reopens_the_commit_reminder(self):
        (self.project / "agentlint.yml").write_text(
            "packs: [universal]\nrules:\n  drift-detector:\n    threshold: 0\n"
        )
        path = self.project / "sample.py"
        path.write_text("n = 1\n")
        origin = {"cwd": str(self.project), "session_id": "rerun", "agent_id": "worker"}
        self.hook(
            "PostToolUse",
            {**origin, "tool_name": "Edit", "tool_input": {"file_path": str(path)}},
        )
        shell = {**origin, "tool_name": "Bash"}
        commit = {**shell, "tool_input": {"command": "git commit -m update"}}
        suite = {**shell, "tool_input": {"command": "python -m unittest discover"}}
        for code in (0, 1, 0):
            self.assert_preflight_allowed(suite)
            self.hook("PostToolUse", {**suite, "tool_response": {"exit_code": code}})
            message = self.hook("PreToolUse", commit)
            self.assertEqual("drift-detector" in message, bool(code))
            if code:
                self.assertIn("sample.py", message)
                self.assertIn("failed", message)
        data = json.loads(subprocess.check_output(
            ["agentlint", "evidence", "--session-id", "rerun", "--json"],
            cwd=self.project, env=self.env, text=True,
        ))
        self.assertEqual(len(data["receipts"]), 1)

    def test_ignored_report_does_not_count_as_a_source_edit(self):
        subprocess.run(["git", "init", "-q"], cwd=self.project, env=self.env, check=True)
        (self.project / "agentlint.yml").write_text(
            "packs: [universal]\nrules:\n  drift-detector:\n    threshold: 0\n"
        )
        (self.project / ".gitignore").write_text("test-results/\n")
        (self.project / "test-results").mkdir()
        origin = {"cwd": str(self.project), "session_id": "generated"}
        commit = {**origin, "tool_name": "Bash", "tool_input": {"command": "git commit -m test"}}
        for name, expected in (("test-results/report.js", False), ("app.js", True)):
            path = self.project / name
            path.write_text("const value = 1;\n")
            self.hook(
                "PostToolUse",
                {**origin, "tool_name": "Edit", "tool_input": {"file_path": str(path)}},
            )
            self.assertEqual("drift-detector" in self.hook("PreToolUse", commit), expected)

    def test_wrapped_browser_status_controls_the_commit_reminder(self):
        (self.project / "agentlint.yml").write_text(
            "packs: [universal]\nrules:\n  drift-detector:\n    threshold: 0\n"
        )
        path = self.project / "page.js"
        path.write_text("const value = 1;\n")
        direct = "uv --directory . run --quiet npx playwright test"
        for index, (command, code, reminder) in enumerate((
            (direct, 0, False),
            (direct, 1, True),
            (direct, None, True),
            ("uv run python checks/browser.py", 0, True),
            ("uv run uv --directory other run playwright test", 0, True),
        )):
            with self.subTest(command=command, code=code):
                origin = {"cwd": str(self.project), "session_id": f"browser-{index}"}
                self.hook(
                    "PostToolUse",
                    {**origin, "tool_name": "Edit", "tool_input": {"file_path": str(path)}},
                )
                shell = {**origin, "tool_name": "Bash"}
                response = {"stdout": "12 passed (1.2s)"}
                if code is not None:
                    response["exit_code"] = code
                self.hook(
                    "PostToolUse",
                    {**shell, "tool_input": {"command": command}, "tool_response": response},
                )
                commit = {**shell, "tool_input": {"command": "git commit -m change"}}
                self.assertEqual("drift-detector" in self.hook("PreToolUse", commit), reminder)

    def test_android_runner_and_parallel_agent_drift(self):
        (self.project / "agentlint.yml").write_text(
            "packs: [universal]\nrules:\n  drift-detector:\n    threshold: 1\n"
        )
        origin = {
            "session_id": "shared",
            "agent_id": "author",
            "cwd": str(self.project),
        }
        for name in ("one.swift", "two.swift"):
            path = self.project / name
            path.write_text("let value = 1")
            self.hook(
                "PostToolUse",
                {**origin, "tool_name": "Edit", "tool_input": {"file_path": str(path)}},
            )
        shell = {**origin, "tool_name": "Bash"}
        self.hook(
            "PostToolUse",
            {
                **shell,
                "tool_input": {"command": "adb shell am instrument -w example/Runner"},
                "tool_response": {"exit_code": 0, "stdout": "FAILURES!!!"},
            },
        )
        self.assertFalse(list((self.project / "receipts").glob("*.json")))
        tests = {
            **shell,
            "tool_input": {"command": "swift test"},
            "tool_response": {"exit_code": 0},
        }
        self.hook("PostToolUse", {**tests, "agent_id": "sibling"})
        commit = {**shell, "tool_input": {"command": "git commit -m change"}}
        warning = self.hook("PreToolUse", commit)
        self.assertIn("drift-detector", warning)
        self.assertIn("Agent=author", warning)
        self.assertIn("failed", warning)
        self.hook("PostToolUse", tests)
        self.assertNotIn("drift-detector", self.hook("PreToolUse", commit))

    def test_approval_wait_resume_and_failure_are_passive(self):
        payload = {
            "session_id": "parent",
            "agent_id": "child",
            "tool_use_id": "call",
            "tool_name": "Bash",
            "tool_input": {"command": "printf confidential-value"},
        }
        self.assertEqual(self.hook("PermissionRequest", payload, passive=True), "")
        resume = json.loads(
            self.hook("SessionStart", {"session_id": "parent", "source": "resume"})
        )
        context = resume["hookSpecificOutput"]["additionalContext"]
        self.assertIn("awaiting_approval", context)
        self.assertIn("do not interrupt or resubmit", context)
        self.assertNotIn("confidential-value", context)
        self.assertNotIn("permissionDecision", json.dumps(resume))
        self.hook(
            "PostToolUseFailure",
            {**payload, "tool_response": {"status": "cancelled"}},
            passive=True,
        )
        status = subprocess.run(
            ["agentlint", "status", "--json", "--project-dir", str(self.project)],
            text=True,
            capture_output=True,
            env=self.env,
            check=True,
        )
        activity = json.loads(status.stdout)["activity"]
        self.assertEqual(activity["actions"][0]["state"], "cancelled")
        self.assertNotIn("confidential-value", json.dumps(activity))


if __name__ == "__main__":
    unittest.main()
