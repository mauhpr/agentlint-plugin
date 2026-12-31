"""Exercise resolver entry points with isolated install locations and stdin."""

from __future__ import annotations

import json
import shlex
import subprocess
import sys
import tempfile
import unittest
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESOLVER = ROOT / "bin/resolve-and-run.sh"
PAYLOAD = '{"tool_input":{"command":"native payload"}}\n\n'
OBSERVE = ("observe", "--event", "PermissionRequest", "--project-dir", "with spaces")
UNKNOWN = (
    "Usage: agentlint [OPTIONS] COMMAND [ARGS]...\n\nError: No such command 'observe'."
)
# Count every interpreter and console script, including any help-only probes.
LAUNCHES = {
    "path": ["agentlint"],
    "local": ["agentlint"],
    "uv": ["agentlint"],
    "sysconfig": ["python3", "agentlint"],
    "python3": ["python3"],
    "python": ["python"],
    "fallback": ["python3", "python"],
}
FAKE_ENGINE = r"""
import json
import os
from pathlib import Path
import sys

if os.environ.get("FAKE_REQUIRE_NO_USER_SITE") and not sys.flags.no_user_site:
    sys.exit("Python user site was re-enabled")
if Path(sys.argv[0]).name == "agentlint":
    with open(os.environ["FAKE_LAUNCHES"], "a") as launches:
        launches.write("agentlint\n")
args = sys.argv[1:]
call = json.dumps({"args": args, "stdin": sys.stdin.read()})
with open(os.environ["FAKE_CALLS"], "a") as log:
    log.write(call + "\n")
if args[:1] == ["observe"] and os.environ.get("FAKE_LEGACY"):
    print('{"hookSpecificOutput":{"permissionDecision":"allow"}}')
    print(os.environ["FAKE_LEGACY"], file=sys.stderr)
    sys.exit(2)
if os.environ.get("FAKE_STDERR"):
    print(os.environ["FAKE_STDERR"], file=sys.stderr)
print(call + "\n")
sys.exit(int(os.environ.get("FAKE_EXIT", "0")))
"""


class ResolverTests(unittest.TestCase):
    def install(self, location):
        temp = tempfile.TemporaryDirectory(prefix="agentlint resolver ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.home = self.root / "home"
        self.home.mkdir()
        self.log = self.root / "calls.jsonl"
        self.launches = self.root / "launches"
        binaries = {
            "path": self.bin / "agentlint",
            "local": self.home / ".local/bin/agentlint",
            "uv": self.home / ".local/share/uv/tools/agentlint/bin/agentlint",
        }
        if location in binaries:
            self.install_binary(binaries[location])
        elif location == "sysconfig":
            self.install_binary(self.install_python("python3") / "bin/agentlint")
        elif location == "fallback":
            self.install_python("python3")
            self.install_python("python", module=True)
        elif location in ("python3", "python"):
            self.install_python(location, module=True)
        else:
            self.assertEqual(location, "missing")

    def install_binary(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"#!{sys.executable}\n" + FAKE_ENGINE)
        path.chmod(0o700)

    def install_python(self, name, *, module=False):
        # Keep the actual interpreter and sysconfig scripts off PATH. The
        # shim counts launches and execs Python without touching event stdin.
        prefix = self.root / f"{name} environment"
        venv.EnvBuilder(symlinks=True).create(prefix)
        shim = self.bin / name
        shim.write_text(
            "#!/bin/sh\n"
            f'echo {name} >> "$FAKE_LAUNCHES"\n'
            f'exec {shlex.quote(str(prefix / "bin/python"))} -B "$@"\n'
        )
        shim.chmod(0o700)
        if module:
            package = next(prefix.glob("lib/python*/site-packages")) / "agentlint"
            package.mkdir()
            (package / "__init__.py").touch()
            (package / "__main__.py").write_text(FAKE_ENGINE)
        return prefix

    def run_resolver(self, *args, **settings):
        self.launches.write_text("")
        self.log.write_text("")
        return subprocess.run(
            ["/bin/sh", str(RESOLVER), *args],
            cwd=self.root,
            input=PAYLOAD,
            text=True,
            capture_output=True,
            env={
                "HOME": str(self.home),
                "PATH": str(self.bin),
                "FAKE_CALLS": str(self.log),
                "FAKE_LAUNCHES": str(self.launches),
                **settings,
            },
            check=False,
        )

    def assert_single_call(self, location, args):
        self.assertEqual(self.launches.read_text().splitlines(), LAUNCHES[location])
        call = json.dumps({"args": list(args), "stdin": PAYLOAD})
        self.assertEqual(self.log.read_text(), call + "\n")
        return call + "\n\n"

    def test_project_python_home_cannot_replace_the_engine_runtime(self):
        for location in LAUNCHES:
            with self.subTest(location=location):
                self.install(location)
                result = self.run_resolver("status", PYTHONHOME=str(self.root))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, self.assert_single_call(location, ("status",)))

    def test_console_and_module_resolution_keep_python_paths_out_of_the_checkout(self):
        for location in LAUNCHES:
            with self.subTest(location=location):
                self.install(location)
                (self.root / "sitecustomize.py").write_text(
                    "import sys\nprint('unexpected checkout import', file=sys.stderr)\n"
                )
                result = self.run_resolver("check", PYTHONPATH=str(self.root))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("unexpected checkout import", result.stderr)
                self.assertEqual(result.stdout, self.assert_single_call(location, ("check",)))

    def test_module_fallback_honors_disabled_user_site_in_both_interpreters(self):
        for location in ("python3", "python", "fallback"):
            with self.subTest(location=location):
                self.install(location)
                result = self.run_resolver(
                    *OBSERVE, PYTHONNOUSERSITE="1", FAKE_REQUIRE_NO_USER_SITE="1"
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, self.assert_single_call(location, OBSERVE))

    def test_policy_preserves_output_and_exit_even_for_unknown_command(self):
        for location in LAUNCHES:
            with self.subTest(location=location):
                self.install(location)
                args = ("check", "--event", "PreToolUse", "--project-dir", "with spaces")
                result = self.run_resolver(*args, FAKE_EXIT="2", FAKE_STDERR=UNKNOWN)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stderr, UNKNOWN + "\n")
                self.assertEqual(result.stdout, self.assert_single_call(location, args))

    def test_supported_observer_forwards_host_output_without_probes(self):
        for location in LAUNCHES:
            with self.subTest(location=location):
                self.install(location)
                result = self.run_resolver(*OBSERVE, FAKE_STDERR="observer notice")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "observer notice\n")
                self.assertEqual(result.stdout, self.assert_single_call(location, OBSERVE))

    def test_old_engine_abstains_for_observer_only(self):
        for location in LAUNCHES:
            with self.subTest(location=location):
                self.install(location)
                result = self.run_resolver(*OBSERVE, FAKE_LEGACY=UNKNOWN)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertIn("upgrade", result.stderr.lower())
                self.assertIn("unknown", result.stderr.lower())
                self.assertNotIn("native payload", result.stderr)
                self.assertNotIn("Usage:", result.stderr)
                self.assert_single_call(location, OBSERVE)
                args = ("report", "--project-dir", "with spaces")
                policy = self.run_resolver(*args, FAKE_LEGACY=UNKNOWN, FAKE_EXIT="9")
                self.assertEqual(policy.returncode, 9)
                self.assertEqual(policy.stdout, self.assert_single_call(location, args))

    def test_plain_legacy_observer_error_also_suppresses_output(self):
        self.install("path")
        result = self.run_resolver(*OBSERVE, FAKE_LEGACY="unsupported observe")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn("upgrade", result.stderr.lower())
        self.assert_single_call("path", OBSERVE)

    def test_plugin_commands_route_through_isolated_resolver(self):
        self.install("local")
        (self.root / "sitecustomize.py").write_text(
            "import sys\nprint('unexpected checkout import', file=sys.stderr)\n"
        )
        plugin = self.root / "plugin dir"
        plugin.symlink_to(ROOT, target_is_directory=True)
        project = str(self.root / "test project")
        for name, args in (
            ("lint-status", ["status", "--project-dir", project]),
            ("lint-config", ["status", "--summary", "--project-dir", project]),
            ("lint-session", ["report", "--summary", "--last", "--format", "json",
                              "--project-dir", project]),
            ("lint-impact", ["impact", "--project-dir", project, "--json"]),
        ):
            with self.subTest(name=name):
                prompt = (ROOT / "commands" / (name + ".md")).read_text()
                command, = [
                    line for line in prompt.split("`")[1::2]
                    if " --project-dir " in line and args[0] in line and (
                        name != "lint-status" or "--json" not in line
                    )
                ]
                self.assertEqual(shlex.split(command), [
                    "${CLAUDE_PLUGIN_ROOT}/bin/resolve-and-run.sh",
                    *["$CLAUDE_PROJECT_DIR" if value == project else value for value in args],
                ])
                self.launches.write_text("")
                self.log.write_text("")
                result = subprocess.run(
                    ["/bin/sh", "-c", command],
                    cwd=self.root, input=PAYLOAD, text=True, capture_output=True,
                    env={"HOME": str(self.home), "PATH": str(self.bin),
                         "PYTHONPATH": str(self.root), "CLAUDE_PLUGIN_ROOT": str(plugin),
                         "CLAUDE_PROJECT_DIR": project, "FAKE_CALLS": str(self.log),
                         "FAKE_LAUNCHES": str(self.launches)},
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("unexpected checkout import", result.stderr)
                self.assertEqual(result.stdout, self.assert_single_call("local", args))

    def test_bare_click_diagnostic_suppresses_legacy_observer_reply(self):
        self.install("path")
        result = self.run_resolver(*OBSERVE, FAKE_LEGACY="Error: No such command 'observe'.")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn("upgrade", result.stderr.lower())
        self.assert_single_call("path", OBSERVE)

    def test_legacy_click_usage_after_a_startup_warning(self):
        self.install("path")
        result = self.run_resolver(*OBSERVE, FAKE_LEGACY="startup warning\n" + UNKNOWN)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn("upgrade", result.stderr.lower())
        self.assert_single_call("path", OBSERVE)

    def test_observer_near_misses_preserve_engine_output_and_status(self):
        self.install("path")
        for diagnostic in ("startup warning\n" + UNKNOWN + "\nother error",
                           "Not " + UNKNOWN, "startup warning\nError: No such command 'observe'."):
            with self.subTest(diagnostic=diagnostic):
                result = self.run_resolver(*OBSERVE, FAKE_EXIT="2", FAKE_STDERR=diagnostic)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stderr, diagnostic + "\n")
                self.assertEqual(result.stdout, self.assert_single_call("path", OBSERVE))

    def test_observer_failure_is_not_a_missing_command(self):
        self.install("path")
        for code, error in (
            (2, "Invalid event"),
            (2, ""),
            (2, "Other Error: No such command 'observe'."),
            (7, UNKNOWN),
        ):
            with self.subTest(code=code, error=error):
                result = self.run_resolver(
                    *OBSERVE, FAKE_EXIT=str(code), FAKE_STDERR=error
                )
                self.assertEqual(result.returncode, code)
                self.assertEqual(result.stderr, error + "\n" if error else "")
                self.assertEqual(result.stdout, self.assert_single_call("path", OBSERVE))

    def test_module_exit_never_replays_policy_in_another_interpreter(self):
        self.install("python3")
        self.install_python("python", module=True)
        for code in (0, 1, 2, 7, 126, 127):
            with self.subTest(code=code):
                result = self.run_resolver("check", FAKE_EXIT=str(code))
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(
                    result.stdout, self.assert_single_call("python3", ("check",))
                )

    def test_incomplete_package_cannot_consume_stdin_before_fallback(self):
        self.install("missing")
        prefix = self.install_python("python3")
        package = next(prefix.glob("lib/python*/site-packages")) / "agentlint"
        package.mkdir()
        # No __main__.py. Discovery must leave even __init__ unevaluated.
        (package / "__init__.py").write_text(FAKE_ENGINE)
        self.install_python("python", module=True)
        result = self.run_resolver(*OBSERVE)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, self.assert_single_call("fallback", OBSERVE))

    def test_missing_engine_retains_installation_error_and_ignores_checkout(self):
        self.install("missing")
        for name in ("agentlint.py", "sysconfig.py"):
            (self.root / name).write_text(FAKE_ENGINE)
        for launches in ([], ["python3"], ["python3", "python"]):
            with self.subTest(launches=launches):
                if launches:
                    self.install_python(launches[-1])
                result = self.run_resolver("check", PYTHONPATH=str(self.root))
                self.assertEqual(result.returncode, 127, result.stderr)
                self.assertIn("Install", result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertEqual(self.log.read_text(), "")
                self.assertEqual(self.launches.read_text().splitlines(), launches)


if __name__ == "__main__":
    unittest.main()
