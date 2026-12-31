# AgentLint for Claude Code

**Local guardrails, hook diagnostics, and guided fixes inside Claude Code.**

This plugin connects [AgentLint](https://github.com/mauhpr/agentlint) to Claude Code's supported Bash, Write, and Edit hooks. It also adds three specialist agents, four slash commands, and an optional MCP connection.

AgentLint checks proposed actions, returns findings to Claude, and can deny pre-tool actions with ERROR findings. Many risky operations warn by default; the active policy and detected packs determine which checks run. [See exactly what is covered](https://mauhpr.github.io/agentlint/coverage/).

[Quickstart](https://mauhpr.github.io/agentlint/quickstart/) · [Claude Code guide](https://mauhpr.github.io/agentlint/agents/claude/) · [Rules](https://mauhpr.github.io/agentlint/rules/) · [Plugin changelog](CHANGELOG.md)

## Install

Requires Python 3.11+ and Claude Code.

1. Install the engine with [uv](https://docs.astral.sh/uv/getting-started/installation/) or pipx. The bundled `.mcp.json` registers `agentlint-mcp`, so include its dependencies for a working MCP connection.

   ```bash
   uv tool install "agentlint[mcp]"
   agentlint --version
   ```

   For pipx use `pipx install "agentlint[mcp]"`. The hooks only need the base package. If you install just `agentlint`, the host can report an MCP startup failure even when the hooks work.

2. Add the marketplace and install the plugin:

   ```bash
   claude plugin marketplace add mauhpr/agentlint-plugin
   claude plugin install agentlint@agentlint
   ```

3. Restart Claude Code in your project. Make one harmless tool call, then check:

   ```bash
   agentlint status
   ```

   Look for a recent **observed** Claude hook call from this project. If it is missing, start with `agentlint doctor` and the [diagnostic guide](https://mauhpr.github.io/agentlint/diagnostics/).

Use the plugin **or** `agentlint setup claude`. Both install the same checks, so installing both can duplicate hook calls.

For a local checkout: `claude --plugin-dir /path/to/agentlint-plugin`.

## See the correction loop

A supported pre-tool hook sends a proposed write to AgentLint. If the content matches a credential pattern, the write is denied and Claude receives a correction such as:

```text
[no-secrets] Secret assignment detected: api_key=...
  -> Use environment variables instead of hard-coded secrets.
```

Claude can revise the proposal to read from the environment. AgentLint checks it again; any other active rules still apply. The [first-use walkthrough](https://mauhpr.github.io/agentlint/quickstart/#4-see-a-block) demonstrates this using synthetic data.

AgentLint provides feedback. It does not automatically rewrite your code.

## Four slash commands

| Command | What it shows |
|---------|---------------|
| `/agentlint:lint-status` | Hook coverage, effective policy and session activity |
| `/agentlint:lint-config` | Active configuration and proposed policy edits |
| `/agentlint:lint-impact` | Local changes and missing verification |
| `/agentlint:lint-session` | Observed edits, test results and intervention outcomes |

## Three specialist agents

Ask Claude to use a specialist by name, or pick its scoped name in the
`@` menu. For example, ask “Use the AgentLint doctor to check why my last
Claude hook was never observed. Report what you find before editing settings.”

| Agent | Task |
|-------|------|
| [doctor](agents/doctor.md) | Diagnose configuration and hooks |
| [security-audit](agents/security-audit.md) | Review potential security issues without displaying credential values |
| [fix](agents/fix.md) | Propose corrections and wait for confirmation before editing |

[Claude Code's plugin subagent documentation](https://code.claude.com/docs/en/sub-agents)
says that hooks declared in a plugin agent's frontmatter are ignored.
Check the session-wide [hook manifest](hooks/hooks.json) and verify the
child's actual tool calls. A parent heartbeat alone cannot prove coverage.

The optional MCP tools give advice on demand. Native pre-tool hooks can
enforce a decision. See [MCP setup](https://mauhpr.github.io/agentlint/agents/mcp-hosts/)
and [MCP tools](https://mauhpr.github.io/agentlint/mcp/).

## Moving to AgentLint 3

Upgrade the engine first. The installed Claude hooks continue using native
permission responses. Keep the default output format in the hook manifest.

For a custom runner, send one JSON proposal on standard input from the
project root. This example evaluates a read without running it.

```sh
printf '%s\n' '{"tool_name":"shell","tool_input":{"command":"wc -l README.md"}}' \
  | agentlint check --adapter generic --event pre_tool_use --project-dir . --format decision
```

Proceed only on exit 0 with a valid version 1 `decision` report that says
`allow`. Stop on a denial, incomplete analysis, missing or malformed output,
an unfamiliar version or a mismatch between the decision and exit code.
See the
[migration guide](https://mauhpr.github.io/agentlint/migration-v3/) for
report compatibility and rollback.

## Version compatibility

For this **3.0.1** plugin release, use AgentLint 3.0.1 or newer. The installed Python package supplies the rules. Update the plugin and engine separately.

Upgrade the engine with `uv tool upgrade agentlint`, update the marketplace plugin,
then restart Claude Code when it is safe to do so without interrupting a pending
approval request. Run `agentlint status` to check the engine and Python versions.
If a hook reports incomplete analysis, check the file syntax and make sure the
engine uses a Python version that can parse the project. For Python 3.14 projects,
`uv tool install --python 3.14 --reinstall "agentlint[mcp]==3.0.1"` selects that interpreter.

## Check a change before review

Run these from the project root. They inspect local state without starting
the configured test suites or hosted jobs.

```bash
agentlint impact --staged
agentlint evidence --explain
agentlint report --summary --last
```

- [Change impact](https://mauhpr.github.io/agentlint/impact/) shows affected components, the checks still needed and why previous results may be stale. For committed changes use `agentlint impact --diff origin/main...HEAD` with the correct base.
- [Session review](https://mauhpr.github.io/agentlint/session-review/) distinguishes observed edits from pre-existing changes and reports passed, failed, skipped and unknown tests. A missing review means the session could not be established.
- [CI](https://mauhpr.github.io/agentlint/ci/) explains which files and rules were evaluated, which checks read the checkout and when `{file.snapshot}` is appropriate. Run `agentlint ci --staged --rule-coverage` in a trusted project to inspect these details. This scan can execute configured project checks.

An earlier approval observation can be stale. Check the host before
clicking or retrying. See [diagnostics](https://mauhpr.github.io/agentlint/diagnostics/)
for the engine version, adapter and decision details.

See the [plugin changelog](CHANGELOG.md) for packaging changes and the [core changelog](https://github.com/mauhpr/agentlint/blob/main/CHANGELOG.md) for rule, adapter, and CLI changes.

## What the plugin registers

| Event | Matcher | Timeout | Purpose |
|-------|---------|---------|---------|
| PreToolUse | `Bash\|Edit\|Write` | 5s | Deny matched actions with ERROR findings; return advisory findings |
| PostToolUse | `Bash\|Edit\|Write` | 10s | Inspect results, record qualifying test evidence, run configured CLI checks |
| PostToolUse | all | 5s | Passively observe tool outcomes and surface other pending approvals |
| PostToolUseFailure | `Bash\|Edit\|Write` | 10s | Process failed tool results through existing policy checks |
| PostToolUseFailure | all | 5s | Passively record failure or cancellation |
| PermissionRequest | all | 5s | Observe native approval waits without deciding them |
| SessionStart | all | 5s | Surface pending observations on startup or resume |
| UserPromptSubmit | all | 5s | Prompt-level rules |
| SubagentStart | all | 5s | Optional autopilot safety briefing |
| SubagentStop | all | 10s | Optional retrospective transcript audit |
| Notification | all | 5s | Notification rules |
| Stop | all | 30s | Session report |

After-tool and session-end checks cannot prevent an action that has already happened. Subagent hook behavior depends on the host's version and configuration; the briefing and transcript audit do not prove real-time coverage. [Subagent safety](https://mauhpr.github.io/agentlint/subagent-safety/)

Activity is last-observed state, not a live execution guarantee. Available host
signals can attribute a wait to a child or approval owner; absent signals remain
unknown. Observers never approve, cancel or resubmit requests. Real-host approval
survival and execution remain controlled by Claude Code.

## Make it fit your project

Run `agentlint status --summary` to identify the active policy. The project
file can be `agentlint.yml`, `agentlint.yaml` or `.agentlint.yml`, in that
order. Edit the existing file. On 3.0.1, `init` can overwrite an existing
file and `setup` can create a second file with higher priority. The plugin
works with defaults when no policy exists.

For shared local policy, set `AGENTLINT_WORKSPACE_CONFIG` in the environment that starts Claude Code; see the [workspace configuration reference](https://mauhpr.github.io/agentlint/configuration/#workspace-policy).
Use [approvals and evidence](https://mauhpr.github.io/agentlint/approvals-and-evidence/) for human-issued grants, hash-bound fixture-copy approvals, and verification receipts.

- [Protect main](https://mauhpr.github.io/agentlint/guides/protect-main/) — distinguish warnings, blocking rules, and branch protection.
- [Fix a false positive](https://mauhpr.github.io/agentlint/guides/fix-a-false-positive/) — use the narrowest adjustment.
- [Run linters and formatters](https://mauhpr.github.io/agentlint/guides/run-linters/) — return existing tool feedback after edits.
- [Share required rules](https://mauhpr.github.io/agentlint/guides/shared-policy/) — apply a baseline across repositories.
- [Configuration reference](https://mauhpr.github.io/agentlint/configuration/) — every policy layer and option.

## How the binary is found

Hooks call `bin/resolve-and-run.sh`. It looks for `agentlint` on `PATH`, in `~/.local/bin`, in the uv tool location, then uses the installed Python scripts directory or module entry point. If resolution fails, install the package and check the environment that launches Claude Code.

Use trusted executables on `PATH`. The hooks clear `PYTHONPATH` and `PYTHONHOME`
before launching a console script or Python module. The bundled MCP configuration
also clears these overrides. Install packages in the engine environment. The
Python fallback respects `PYTHONNOUSERSITE` when the caller sets it.

For `observe`, the resolver forwards the event once without a separate help
probe. If an older installation lacks the command, the plugin recommends an
upgrade on stderr and returns no approval response. Policy checks always
preserve the engine's output and exit code.

## Troubleshooting

| Symptom | Check |
|---------|-------|
| Never observed or stale observation | Check `claude plugin list`, restart Claude, and make a tool call in this project |
| Checks run twice | Use the marketplace plugin or native setup, rather than both |
| Binary not found | Confirm the package is installed and reachable in Claude's environment |
| MCP server fails to start | Install the optional `agentlint[mcp]` dependencies |
| A rule repeatedly flags legitimate work | Follow the false-positive guide before changing broad policy |
| A hook times out | Use diagnostics to identify the slow rule or external CLI; inspect the event timeouts above |

Use the matching local engine. The plugin launches installed commands only.
The resolver performs no downloads, model calls or telemetry. A host receives
hook results and controls its own logs. Review project commands and Python
extensions before enabling them. They run with direct networking denied on
[supported systems](https://mauhpr.github.io/agentlint/offline/) and
retain local file access. Keep code review, tests and branch protection in place.

### Local rule data

For snapshot-backed checks, set `AGENTLINT_LOCAL_FEEDS_DIR` to a trusted absolute
directory outside your project before starting Claude. See [snapshot formats](https://mauhpr.github.io/agentlint/offline/#local-snapshots)
and keep them current. Existing locked policies remain active. Inspect them with
`agentlint policy status` before retiring legacy settings.

## Community and security

<a id="license"></a>

[Code of Conduct](CODE_OF_CONDUCT.md) · [Report a vulnerability privately](SECURITY.md) · [MIT license](LICENSE)

The rules, adapters, and canonical documentation live in [AgentLint core](https://github.com/mauhpr/agentlint). For other coding agents, start with the [integration guides](https://mauhpr.github.io/agentlint/#agents).
