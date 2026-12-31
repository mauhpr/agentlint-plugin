# AgentLint for Claude Code

**Local guardrails, hook diagnostics, and guided fixes inside Claude Code.**

This plugin connects [AgentLint](https://github.com/mauhpr/agentlint) to Claude Code's supported Bash, Write, and Edit hooks. It also adds three specialist agents, four slash commands, and an optional MCP connection.

AgentLint checks proposed actions, returns findings to Claude, and can deny pre-tool actions with ERROR findings. Many risky operations warn by default; stricter security and infrastructure packs are opt-in. [See exactly what is covered](https://mauhpr.github.io/agentlint/coverage/).

[Quickstart](https://mauhpr.github.io/agentlint/quickstart/) · [Claude Code guide](https://mauhpr.github.io/agentlint/agents/claude/) · [Rules](https://mauhpr.github.io/agentlint/rules/) · [Plugin changelog](CHANGELOG.md)

## Install

Requires Python 3.11+ and Claude Code.

1. Install the Python package with [uv](https://docs.astral.sh/uv/getting-started/installation/) or pipx:

   ```bash
   uv tool install agentlint
   ```

   Or use `pipx install agentlint`. For the bundled MCP tools as well as hooks, install `"agentlint[mcp]"` instead of `agentlint`.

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

## Agents and commands

| You want to… | Use |
|--------------|-----|
| Investigate codebase security issues | `/agentlint:security-audit` |
| Diagnose configuration and hooks | `/agentlint:doctor` |
| Propose fixes for common findings, then apply with your confirmation | `/agentlint:fix` |
| Inspect coverage, effective policy, and session activity | `/agentlint:lint-status` |
| Review observed edits, test results and intervention outcomes | `/agentlint:lint-session` |
| Preview local changes and missing verification | `/agentlint:lint-impact` |
| Inspect or adjust project policy | `/agentlint:lint-config` |

The first three are agent definitions. The remaining entries are slash commands. Review proposed fixes before approving them. The plugin's agent definitions include their own pre-tool hooks.

The plugin also registers the `agentlint-mcp` server when its optional dependencies are installed. MCP checks are on demand and advisory; native hooks supply enforcement. [MCP setup](https://mauhpr.github.io/agentlint/agents/mcp-hosts/) · [MCP tools](https://mauhpr.github.io/agentlint/mcp/)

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
`uv tool install --python 3.14 --reinstall agentlint==3.0.1` selects that interpreter.

The file-write guard allows read-only AWK filters such as `awk 'NR>1 && /ready/' input`.
If the AWK action redirects output, the denial identifies the destination.

Certainty describes the evidence behind a finding. Severity controls enforcement.
An unresolved write can still block a command. Use
`agentlint ci --staged --rule-coverage --format json` to see individual
[verified facts and analysis gaps](https://mauhpr.github.io/agentlint/ci/#what-a-result-establishes).

Use `agentlint evidence --session-id SESSION` to check why a test earned
no receipt. Node and Python unittest can exit successfully when every case
was skipped. Playwright with `--pass-with-no-tests` needs a positive terminal
summary or a structured report. A failed rerun restores the commit reminder
for edits that lose their last matching pass.

The hook recognizes `java -cp . -version` and a quoted literal comparison
such as `test "$(readlink link)" = "file.txt"`. A copy, a redirect or an
unknown substitution still receives a write check.

For a browser run such as `uv --directory ui run --quiet npx playwright test`,
check the selected checkout and exit status in `agentlint evidence`. Missing
status or ambiguous nested launches leave the commit reminder active.
Ignored, untracked files in known test report directories no longer count
as source edits. Tracked changes in those directories still count.

When reviewing JSX, check the collection that reaches the screen. Filtering can leave
no rows even when the input was nonempty. The heading check recognizes
opposite tests of the same flag. The Python pack identifies local async
contracts. Review the caller before changing a method's signature.

When a JavaScript or TypeScript handler moves into a called helper, inspect
the original site, the call and the possible replacement. The warning stays
visible. A review with one shared feature still lists unmatched files
separately. [Review scope and analysis](https://mauhpr.github.io/agentlint/ci/)

In 2.18.0, `agentlint report --summary --last` separates completed writes,
pre-existing changes and unattributed edits. Use `--session-id SESSION` in
place of `--last` when several sessions share a worktree. The latest review
stays available after Stop. `agentlint feedback ID --last --outcome false-positive`
records your assessment locally without changing enforcement.
[Session review and privacy](https://mauhpr.github.io/agentlint/session-review/)

The engine recognizes wrapped pytest, unittest, Playwright and Cypress runs.
Register custom browser scripts under `evidence.test_commands` or use exact
`evidence.suites` for project coverage. A passing text summary alone leaves
the result unverified. Use `agentlint ci --last` to focus on current changes
and `--show-all` to expand the report.

For an ambiguous grouped test, use `agentlint evidence --session-id SESSION`
to check the checkout, revision, command label, exit status and reason.
Run each suite separately when its result cannot be attributed. If a
session write fails, follow the storage notice, retry and verify recent
work. A missing safety decision blocks the proposed action.

For a committed range, `agentlint ci --review-scope --diff origin/main...HEAD`
shows every finding, a component inventory and the tip's first-parent
changes. Check deployment boundaries before splitting a review.

Run `/agentlint:lint-impact` to preview edits. For a committed PR, use
`agentlint impact --diff origin/main...HEAD` against its immediate target.
Define `evidence.requirements` in the project to request exact suites and
named human reviews. Inspect missing results with `agentlint evidence --explain`.
Use `agentlint verify -- COMMAND` only for an explicitly reviewed suite.

For session evidence, use `agentlint impact --session-id SESSION --adapter claude`.
Add `--agent-id WORKER` to narrow observed writes. An earlier pass can be
stale after an edit or a change of checkout. Check the latest outcome,
the reason and the next suggested step before running another suite.

The [impact guide](https://mauhpr.github.io/agentlint/impact/) explains how
to supply a CI forecast, review reruns and measure the next ten PRs privately.

With the quality pack enabled, 2.16.4 warns when an edit empties an active
Python guard, exception handler or cleanup block. It also checks JavaScript
and TypeScript `catch` and `finally`, Kotlin `catch` and `finally`, and Swift
`catch` and `defer`. Review both locations when a handler may have moved.
The security pack recognizes literal read modes on imported `gzip.open` and
`tarfile.open`. Writes, archive extraction and unresolved modes still require review.

With the security pack enabled, 2.16.3 checks a literal Python file read and
`test "$(git rev-parse HEAD)" = "$expected"` independently in the same shell
request. Python writes and output redirects to maintained paths still trigger
the guard. An unsupported command substitution in these checks gets a line
and column without exposing its arguments.

With the quality pack enabled, core 2.16.2 checks `.mjs`, `.cjs`, `.mts` and `.cts`
files for removed handlers, large changes, unused imports and naming conventions.
The engine installs Tree-sitter and its JavaScript and TypeScript grammars.
It compares handlers in their enclosing functions and ignores comment examples.
Python warnings can also show a call's old and new locations when it moves
outside a `try` block.

The hook keeps exact tool returns in history without repeating the prompt.
Streaming commands can still be running. Check `agentlint status --history`
for the last observation and inspect the host for any live approval request.

Use `agentlint ci --staged --rule-coverage` to see which checks ran by suffix.
For stacked changes, [review scope](https://mauhpr.github.io/agentlint/ci/#compare-an-assembled-stack)
shows ungrouped paths and can compare explicit PR tips with `--stack-parent REF`.

Core 2.16.1 checks Python expressions and SQL clauses before flagging a
message beginning with “Update”. Both Write and Edit keep blocking unsafe
interpolation in database calls.

With 2.16.1 the shell checks recognize quoted search patterns, read-only
Python heredocs and complete runtime credential lookups. File redirects and
embedded credentials still receive independent checks. A test script can
save `rc=$?` immediately, display the log with `tail` and finish with
`exit "$rc"`. An unchecked pipeline cannot prove a pass.

Syntax errors can include the nearest project's Python requirement and
a suggested retry. For sessions spanning worktrees, run
`agentlint status --diagnostics --json` to see the overall file count and
the projects contributing files in this worktree.

Core 2.16.0 scopes test reminders to configured projects. Declare exact
repository-root commands under `evidence.suites` for shared modules or
multi-project suites. Use `agentlint evidence --session-id SESSION` to see
which changes still need tests. A command with unknown scope preserves the
reminder. The plugin never runs suggested tests automatically.

Denials show the running engine version, adapter and a decision ID. For a
local synthetic example, add `--replay-sample` to the engine's
`check --diagnostic-bundle PATH` command. The packaged hooks leave this off.

Read-only AWK comparisons and stderr diagnostics are allowed. Redirects to
maintained files still trigger the write guard. The two size rules keep
their filename defaults. Opt in to Swift and Android test directories with
`rules.exempt_native_test_roots: true` in the engine configuration.

The engine uses Python syntax for bare handlers, wildcard imports and SQL
interpolation. The guard check shows the original line and the enclosing
scope of a removed Python guard. Per-rule settings take precedence over
global defaults.

The engine checks deterministic edits against the same proposed file as writes.
Directory-specific packs apply only in their configured scope. When the exact edit
is unclear, the hook reports that file checks are pending and verifies the result
after the tool runs. CI keeps all errors, fails on invalid policy and requires
error-level external commands to finish by default. Use `--require-complete`
to require all analysis or `--format json` for findings and incomplete checks.

CI identifies each external check's input and accepts `{file.snapshot}` for
checks that need staged or committed bytes. Use
`agentlint evidence --session-id SESSION` for run outcomes and reasons, and
`agentlint status --diagnostics --session-id SESSION` for all paths grouped by
agent in this worktree. Approval notices identify earlier observations and
resolved requests. Only act if the host still shows a pending prompt. If an older
resolved engine lacks passive observation,
the resolver reports unknown activity visibility and requests an upgrade. Existing
policy checks still execute with their original output and exit status.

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

The policy lives in `agentlint.yml`. Start with core defaults, then enable the packs and conventions you need.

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
It has no downloads, telemetry, model or delivery client. A host receives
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
