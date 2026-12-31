# Changelog

## v3.0.2 (2026-12-31) — Policy-aware setup and diagnostics

Use with AgentLint 3.0.2 or newer. Update the Python engine separately.

- Check the active configuration in `/agentlint:lint-config` before proposing an edit. Preserve workspace defaults, locked rules and existing policy files.
- Explain the difference between native checks, the three specialist agents, the four commands and the optional MCP tools. Include the engine's MCP dependencies for the bundled server.
- Document how to verify observed hook coverage, including child tool calls. Keep one hook installation per scope to avoid duplicate events.
- Exercise configuration lookup, command resolution and the policy examples against the matching release.

## v3.0.1 (2026-12-31) — Local snapshot and policy compatibility

Use with AgentLint 3.0.1 or newer. Update the Python engine separately.

- Use trusted local rule snapshots without a hosted account. The plugin passes the operator's snapshot directory to the installed engine.
- Keep existing locked policy effective when old delivery settings are present. The plugin has no upload, credential setup or automatic refresh step.
- Exercise both paths through the packaged Claude hooks and check the [offline migration guide](https://mauhpr.github.io/agentlint/offline/).
- Recognize a legacy observer after a startup warning without replaying the event. Check the active plugin before recommending native setup to avoid duplicate hooks.
- Exercise repeated denials and shared test evidence across workers through the installed plugin entry point.
- Run slash-command diagnostics through the same isolated engine launcher as hooks, including installations outside the shell search path.

## v3.0.0 (2026-12-30) — Support AgentLint 3 decisions

Use with AgentLint 3.0.0 or newer. Update the Python engine separately.

- Keep Claude's native permission responses for installed hooks. Custom runners can opt into the versioned pre-tool decision format.
- Test the resolver with an allowed operation, a denied operation and incomplete input. Follow the [migration guide](https://mauhpr.github.io/agentlint/migration-v3/) before changing enforcement.

## v2.21.0 (2026-12-30) — Readiness for the selected snapshot

Use with AgentLint 2.21.0 or newer. Update the Python engine separately.

- Use `/agentlint:lint-impact` to explain observed edits, current and stale verification, review scope and the next suggested check.
- Distinguish a suite result from the proof required for this checkout and commit. A successful preview alone gives no approval.

## v2.20.0 (2026-12-30) — Local hooks with a single observation process

Use with AgentLint 2.20.0 or newer. Update the Python engine separately.

- Start the installed engine once per passive observation. Keep command output, denial status and missing-engine errors visible without replaying an event.
- Clear Python import path overrides for console scripts and module fallbacks. Respect disabled user sites and put a trusted engine on PATH.
- Remove connected setup instructions. Upgrade the engine to apply the local execution boundary. Project checks and Python rules require macOS or Linux support for offline execution.

## v2.19.0 (2026-12-30) — Explain what a guard established

Use with AgentLint 2.19.0 or newer. Update the Python engine separately.

- Show how to read the certainty attached to an intervention and inspect the supporting facts locally.
- Exercise both an identified file copy and an unresolved substitution through the packaged hooks. A read-only command still passes.
- Check that a component parameter cannot hide an unused import of the same name.

## v2.18.5 (2026-12-30) — Hook decisions for local reads and protected writes

Use with AgentLint 2.18.5 or newer. Update the Python engine separately.

- Exercise archive streams, path renames, forwarded Python parameters and checkout-scoped Git comparisons through the packaged Claude hook. ZIP creation, literal credentials and redirects stay protected.
- Check hidden and visible empty-list messages in both sibling and conditional rendering. Hook registration is unchanged.

## v2.18.4 (2026-12-29) — AWK filters and output files

Use with AgentLint 2.18.4 or newer. Update the Python engine separately.

- Verify that the packaged hook allows AWK filters combining comparisons and regular expressions. Denials for actual writes identify the output file or a computed destination.

## v2.18.3 (2026-12-29) — Test results and reruns

Use with AgentLint 2.18.3 or newer. Update the Python engine separately.

- Verify through the packaged hooks that Node, npm and Python unittest runs with no passes earn no receipt. Passing test titles and logs can mention skipped rows.
- Keep an empty Playwright run with `--pass-with-no-tests` unverified until the runner supplies positive evidence.
- Restore the reminder when a failed rerun leaves edits without a matching pass. Hook registration and permissions are unchanged.

## v2.18.2 (2026-12-29) — Shell comparisons and test evidence

Use with AgentLint 2.18.2 or newer. Update the Python engine separately.

- Verify Java classpath options and literal `readlink` comparisons through the packaged hook. File copies, redirects and unknown substitutions remain blocked.
- Check wrapped browser runs against the selected checkout and exit status. Incomplete and ambiguous results retain the commit reminder.
- Exclude ignored, untracked runner output from drift counts while continuing to count source edits. Hook registration and permissions are unchanged.

## v2.18.1 (2026-12-29) — Review list rendering and handler changes

Use with AgentLint 2.18.1 or newer. Update the Python engine separately.

- Check the displayed list after filtering and distinguish simultaneous headings from opposite views.
- Look for a local async protocol and an awaited caller before proposing changes to a Python method.
- Follow the original handler, call and possible replacement in script files. Handler warnings remain active.
- Keep unrelated paths outside a suggested feature group even when it is the only group. Every path stays in the component review.

## v2.18.0 (2026-12-29) — Review a coding session

Use with AgentLint 2.18.0 or newer. Update the Python engine separately.

- Run `/agentlint:lint-session` for a local summary of observed edits, test activity, security flags and intervention time. Record feedback by decision ID. Only explicit labels count as prevented mistakes, applied suggestions or false positives.
- Compare the checkout with the latest session using `agentlint ci --last`. Repeated size warnings get a compact summary. `--show-all` expands the full report.
- The engine recognizes wrapped runners, inspects supported read-only Python snippets and distinguishes hidden screens in heading checks. Hook registration, permissions and executable resolution stay unchanged.
- The matching engine preserves session history during storage failures, explains grouped test results and checks destinations after heredocs. Binary copy denials point to a trusted import process.
- The engine distinguishes hidden form fields, inherited filenames, JavaScript property names and Boolean URL options. Use the full component and first-parent review for committed ranges.

## v2.17.1 (2026-12-28) — Hook decisions and review evidence

Use with AgentLint 2.17.1 or newer. Update the Python engine separately.

- The engine recognizes runtime Node crypto initializers, simple environment-file reads, string operations on known pathlib attributes, quoted Git status predicates and grouped AWK comparisons. It continues to block literal credentials and file mutations.
- A named HTML or JSX label can wrap a single control. The review report links possible guard relocations and compares large files against the tip commit's first parent.
- Check the receipt store, unmapped paths and grouped test outcomes before rerunning suites. Hook permissions, registration and executable resolution stay unchanged.

## v2.17.0 (2026-12-28) — Change impact and test evidence

Use with AgentLint 2.17.0 or newer. Update the Python engine separately.

- Use `/agentlint:lint-impact` for an offline preview of local changes and missing evidence.
- Pair tool start and completion events with named suite requirements. Inspect skipped, failed or stale results with `agentlint evidence --explain`.
- The engine can read a repository's CI forecast and keep a private PR trial. Hook registration, permissions and executable resolution stay unchanged.

## v2.16.4 (2026-12-28) — Empty handlers and archive reads

Use with AgentLint 2.16.4 or newer. Update the Python engine separately.

- The quality pack flags previously active guards and handlers replaced by an empty body. It now checks Kotlin and Swift cleanup and shows candidate locations for moved guards.
- The security pack accepts literal gzip and tar reads with positional and named modes. Writes, extraction and uncertain bindings retain their protections.
- Packaged hook tests exercise these changes through Claude Code's pre-tool events. Hook registration, permissions and the resolver are unchanged.

## v2.16.3 (2026-12-26) — Shell comparisons and Python file checks

Use with AgentLint 2.16.3 or newer. Update the Python engine separately.

- A Python file read can share a shell request with a quoted Git HEAD comparison in either order. The hook still denies Python writes and shell redirects to maintained files.
- Unsupported command substitutions in shell tests or Python file checks get a line and column without the substitution body.
- Packaged hook tests cover the combined reads, write denials and diagnostic privacy. Hook registration, permissions and binary resolution are unchanged.

## v2.16.2 (2026-12-26) — JavaScript and TypeScript modules

Use with AgentLint 2.16.2 or newer. Update the Python engine separately.

- The quality pack recognizes removed handlers, large changes and unused static bindings in `.mjs`, `.cjs`, `.mts` and `.cts` files.
- Packaged hook tests cover retained handlers, used ES and CommonJS bindings and changes on both sides of the 200-line limit.
- Strict edits detect a removed handler even when a different function or a comment still contains similar syntax. A Python call that loses its surrounding protection can also prompt review.
- An exact tool return without a known result stays in history. A process that returns a streaming handle is shown as running. Neither repeats an earlier click instruction.
- A quoted search for `cp` no longer triggers a write denial. The packaged hooks still deny real copies and file redirects to maintained paths.
- Core CI can show completed checks by suffix, ungrouped paths and the largest changes between explicit PR boundaries.
- Hook registrations, permissions and binary resolution are unchanged.

## v2.16.1 (2026-12-26) — Shell, test evidence and Python checks

Use with AgentLint 2.16.1 or newer. Update the Python engine separately.

- The packaged Claude hooks accept ordinary Python messages beginning with “Update” and still deny interpolated SQL. Regression tests cover both Write and Edit.
- Quoted pipeline patterns, read-only Python heredocs and complete credential lookups pass the hook checks. The tests also cover literal credentials and actual file writes.
- Tests can display a log tail while returning the runner's saved exit status. A masked or unknown result preserves the reminder.
- Syntax diagnostics report nearby Python requirements. File creation warnings distinguish the session total from activity in this worktree and project.
- Hook registrations, permissions and binary resolution are unchanged.

## v2.16.0 (2026-12-24) — Project evidence and clearer review prompts

Use with AgentLint 2.16.0 or newer. Update the Python engine separately.

- Packaged hooks allow read-only AWK comparisons and stderr diagnostics while continuing to deny file redirects.
- Denials identify the engine version, adapter and decision ID. A local synthetic replay example is available through the engine's diagnostic options.
- A successful test in one configured project leaves other projects' reminders intact. Use `evidence.suites` to declare a command that covers multiple projects.
- Both size rules keep their filename defaults. Set `rules.exempt_native_test_roots: true` to include Swift test targets and Android test source sets in the exemption.
- Hook registrations, permissions and binary resolution are unchanged.

## v2.15.0 (2026-12-24) — Python and pack checks

Use with AgentLint 2.15.0 or newer. Update the Python engine separately.

- Packaged hook tests now distinguish Python examples in strings from actual bare handlers, wildcard imports and dynamic SQL.
- Tests verify per-rule settings and the exact guard lost when another function keeps an identical guard.
- Hook registrations, resolver behavior and permissions are unchanged.

## v2.14.1 (2026-12-24) — Consistent native edits and scoped packs

Use with AgentLint 2.14.1 or newer. Update the Python engine separately.

- The same policy now applies to native writes and deterministic edits inside subprojects. Ambiguous replacements get a follow-up check on completion.
- The plugin tests exercise both a scoped denial and an allowed sibling directory through the packaged hook.
- Core CI reports incomplete scans and requires completion of error-level external commands by default. No hook registration or resolver changes are needed.

## v2.14.0 (2026-12-24) — Python analysis and CI findings

Use with AgentLint 2.14.0 or newer. Update the Python engine separately from the plugin.

- The packaged hooks identify incomplete Python checks and point async findings to the function definition. Parsing diagnostics remain advisory.
- Size checks recognize Kotlin, Swift and Java test names. Production files continue to use their configured limits.
- Core CI lists new findings first. Use `--show-existing` for unchanged advisory findings or `--format json` for all findings and analysis diagnostics.
- Hook registrations, permissions and binary resolution are unchanged.

## v2.13.1 (2026-12-24) — Checker inputs and approval history

Use with AgentLint 2.13.1 or newer. Upgrade the Python engine separately.

- Verify both read-only shell examples and real write denials through the packaged hooks.
- Cover earlier host observations, resolved requests, cached Gradle tasks and missing Android instrumentation summaries.
- The engine reports the input for each external CI check and supports `{file.snapshot}` for exact Git file content. The hook registrations and resolver are unchanged.

## v2.13.0 (2026-12-24) — Git snapshots and test evidence

Use with AgentLint 2.13.0 or newer. Update the Python package separately and restart Claude Code when safe, without interrupting an existing approval.

- Packaged hooks use native session and agent identity for worktree-specific drift reminders and report-backed Android results.
- Approval observations remain passive and correlate with tool completion. The resolver, hook permissions and workflow pins are unchanged.
- Core adds `agentlint ci --staged`, snapshot-based PR comparisons, per-project CI commands, expanded runner detection and separate test outcomes. Use `agentlint status --diagnostics --session-id SESSION` for complete path lists.

---

## v2.12.0 (2026-11-07) — Precise Feedback and Scoped Authorization

- Requires AgentLint 2.12.0 or newer for conversation-scoped approval notice
  deduplication, clearer observed-state attribution and compact status filters.
- Core supplies expiring exact-finding and create-only GCS JSON upload grants,
  wrapped-command classification and fewer secret, guard-relocation and
  monorepo-drift false positives. Upgrade the Python engine separately.
- No hook payload or resolver changes; the existing passive observation
  capability floor remains unchanged.
- Add a packaged-hook regression for unchanged approval notices and completion
  changes shared by policy checks and passive observers.

Update both engine and plugin. Restart Claude Code when safe without interrupting
pending host requests. Automated resolver and hook fixtures establish payload
contracts; live approval survival remains host-owned and is not proven on every
Claude Code version.

---

## v2.11.0 (2026-11-05) — Passive Approval and Activity Observations

- Requires AgentLint 2.11.0 or newer, now published on PyPI.
- Add permission, startup, failure and all-tool completion observers matching
  core's Claude integration. Existing policy hooks keep their matchers and decisions.
- Show available child approval waits on startup/resume without approving,
  cancelling or replaying requests. Missing host telemetry remains unknown.
- An older engine receives an upgrade diagnostic for unsupported passive observers;
  policy checks still run and preserve their output and exit status.
- Preserve event stdin during capability probes, and allow Python-only installations
  to resolve when `python3` is absent.
- Quote launcher paths in packaged hooks and all three specialist-agent hooks.
- Test resolver fallback locations, hook parity and native-shaped event payloads
  against the exact published core version in CI.

Restart Claude Code after updating both the engine and plugin. Use the plugin or
native `agentlint setup claude`, since installing both can duplicate hook calls.
Real-host approval survival and execution remain host-owned; tests do not prove
live conformance on every Claude Code version.

---

## v2.10.1 (2026-10-24) — Command Intent and Verification Health

- Requires AgentLint 2.10.1 or newer for executable-aware operation checks,
  requirements-install recognition, clearer hook-health diagnostics and
  pre-write file-size checks.
- Test receipts and drift no longer treat masked shell failures or background
  test jobs as passing evidence. Piped logs require explicit successful pipefail
  setup in the same call.
- No hook payload or resolver changes; behavior comes from the installed core.

---

## v2.10.0 (2026-10-20) — Precise Verification Guardrails

- Requires AgentLint 2.10.0 or newer for session/worktree-scoped test evidence,
  fewer false positives on literal stdin heredocs and JSON evidence, and CLI
  diagnostics that preserve separate tool errors.
- Documents reusable, expiring, human-issued `fixture-copy` approvals bound to
  source SHA-256, and clearer patch inspection boundary errors.
- No hook payload or resolver changes. These improvements come from the
  installed AgentLint core package.
- Refreshes AgentLint's cached package metadata in CI so the exact newly
  published release can be installed without waiting for the index cache to expire.

---

## v2.9.1 (2026-10-08) — AgentLint 2.9.1 Compatibility

- Updates plugin and marketplace metadata to v2.9.1 and requires AgentLint
  2.9.1 or newer.
- Core 2.9.1 fixes `setup` output for the OpenAI Agents SDK, MCP and generic
  integrations, uses Gemini's native event names, and never overwrites an
  agent settings file it can't parse. No hook or resolver changes in this plugin.
- Fixes the README link to the workspace policy reference.

---

## v2.9.0 (2026-10-08) — AgentLint 2.9.0 Compatibility

- Updates plugin and marketplace metadata to v2.9.0 and requires AgentLint
  2.9.0 or newer for this release's documented behavior.
- **PostToolUse now also matches `Bash`.** Completed test commands (for example
  `uv run pytest -q > log 2>&1`) reach AgentLint, so `drift-detector` sees real
  test runs and AgentLint records test-run evidence receipts. Previously the
  plugin only sent `Edit|Write` post-tool events, so Bash test runs were never
  counted. Bash calls appear in the `token-budget` Stop summary but, with
  AgentLint 2.9.0, do not count toward its mid-session "consider wrapping up"
  warning (only file-changing calls do), so longer test-heavy sessions are not
  nudged to stop early.
- Documents core parsed-operation checks (e.g. a feature-branch push followed by
  `gh pr create --base main` is not a push to main), pack drift detection,
  typed human-only approvals (`agentlint approve`) and `agentlint evidence`.
- Release after AgentLint 2.9.0 is published and verified on PyPI; CI verifies
  the exact package version before this plugin release can merge.

---

## v2.8.0 (2026-10-08) — AgentLint 2.8.0 Compatibility

- Updates plugin and marketplace metadata to v2.8.0 and requires AgentLint
  2.8.0 or newer for this release's documented behavior.
- Documents core coverage reporting: `agentlint status` recognizes user-scope
  and wrapper hook installations and shows configured -> enabled -> observed
  per agent, so this plugin's hooks are reported as observed once they run.
- Documents actionable denials (file, line, operation and the policy layer that
  made a rule active), read-only `doctor`, and AgentChute degraded-mode reporting.
- The MCP server bundled by core adds `check_patch`; no plugin wiring changes.
- Release after AgentLint 2.8.0 is published and verified on PyPI; CI verifies
  the exact package version before this plugin release can merge.

---

## v2.7.1 (2026-10-06) — AgentLint 2.7.1 Compatibility

- Updates plugin and marketplace metadata to v2.7.1 and requires AgentLint
  2.7.1 or newer for this release's documented behavior.
- Includes core read-only Python file-check improvements and conservative
  write detection through the installed Python package.
- Documents the core Codex advisory-feedback correction: warnings stay
  visible without blocking, while effective errors retain blocking decisions.
- Release after AgentLint 2.7.1 is published and verified on PyPI; CI verifies
  the exact package version before this plugin release can merge.

---

## v2.7.0 (2026-10-03) — AgentLint 2.7.0 Compatibility

- Updates plugin and marketplace metadata to v2.7.0 and requires AgentLint
  2.7.0 or newer for this release's documented behavior.
- Includes core Codex post-tool feedback, recording redaction, read-only command
  matching, scoped exceptions, and policy diagnostics through the installed
  Python package. Claude hook payloads and the binary resolver are unchanged.

---

## v2.6.1 (2026-10-01) — AgentLint 2.6.1 Compatibility

- Updates plugin and marketplace metadata to v2.6.1 and documents AgentLint
  2.6.1 as the minimum version for this plugin release.
- Includes the core Codex `PostToolUse` hook-output fix through the installed
  Python package. Claude hook payloads and the binary resolver are unchanged.

---

## v2.6.0 (2026-10-01) — AgentLint 2.6.0 Compatibility

- Updates plugin and marketplace metadata to v2.6.0 and requires AgentLint 2.6.0
  or newer for this release's documented functionality.
- Documents opt-in workspace policy composition and required safety rules.
- Includes the core engine's conservative literal-command and cloud-read matching
  improvements through the installed Python package.
- Keeps Claude hook payloads and the binary resolver unchanged. Codex patch support
  belongs to the core Codex adapter, not this Claude marketplace wrapper.
- Release after AgentLint 2.6.0 is published and verified on PyPI; CI verifies the
  exact package version before this plugin release can merge.

---

## v2.5.5 (2026-07-29) — AgentLint 2.5.5 Compatibility

- Aligns the Claude Code plugin release with AgentLint 2.5.5.
- Updates plugin and marketplace metadata to v2.5.5.
- Adds repository CI that validates JSON and version consistency, release
  notes, compatibility documentation, resolver integrity, and exact AgentLint
  availability and runtime resolution from PyPI.
- Adds Contributor Covenant 2.1, private vulnerability reporting guidance,
  Dependabot configuration, and a repeatable local release validator.
- No hook payload or resolver changes.

---

## v2.5.4 (2026-07-29) — AgentLint 2.5.4 Compatibility

- Aligns the Claude Code plugin release with AgentLint 2.5.4.
- Updates plugin and marketplace metadata to v2.5.4.
- No hook payload or resolver changes.
- Users get the Ruff quality baseline, stronger branch-coverage enforcement,
  expanded MCP tests, and hardened release automation through the installed
  `agentlint` Python package.

---

## v2.5.3 (2026-05-25) — AgentLint 2.5.3 Compatibility

- Aligns the Claude Code plugin release with AgentLint 2.5.3.
- Updates plugin and marketplace metadata to v2.5.3.
- No hook payload or resolver changes.
- Users get AgentChute queue baselining, the `agentlint queue
  discard-pending` recovery command, the `agentlint queue flush` fix, and
  clearer policy diagnostics through the installed `agentlint` Python package.

---

## v2.5.2 (2026-05-25) — AgentLint 2.5.2 Compatibility

- Aligns the Claude Code plugin release with AgentLint 2.5.2.
- No hook payload or resolver changes.
- Users get AgentChute credential persistence through the installed
  `agentlint` Python package, so `agentlint login`, `agentlint onboard --yes`,
  and `agentlint test --flush` can run in the same terminal without manually
  sourcing shell profile changes.

---

## v2.5.1 (2026-05-24) — AgentLint 2.5.1 Compatibility

- Aligns the Claude Code plugin release with AgentLint 2.5.1.
- No hook payload or resolver changes.
- Users get the Stop hook session report formatting fix through the installed
  `agentlint` Python package.

---

## v2.5.0 (2026-05-23) — AgentLint 2.5 Compatibility

- Aligns the Claude Code plugin release with AgentLint 2.5.0.
- No hook payload or resolver changes.
- Users get the new local-first `no-nvd-critical-cve-install` universal rule
  through the installed `agentlint` Python package. The rule consumes the
  cached AgentChute `nvd-cves` feed and blocks exact critical/CISA KEV CPE
  product+version matches without requiring network access in the hook path.

---

## v2.4.0 (2026-05-19) — AgentLint 2.4 Compatibility

- Aligns the Claude Code plugin release with AgentLint 2.4.0.
- No hook payload or resolver changes.
- Users get AgentChute local-first onboarding, dashboard pairing, automatic
  background event upload, policy cache diagnostics, and the new `agentlint
  onboard`, `login`, `setup-agent`, `status`, `doctor --fix`, `test`,
  `test-policy`, `queue`, `env`, and `policy` command families through the
  installed `agentlint` Python package.

---

## v2.3.1 (2026-05-15) — AgentChute Onboarding Compatibility

- Aligns the Claude Code plugin release with AgentLint 2.3.1.
- No hook payload or resolver changes.
- Users get clearer AgentChute local setup output, safer AgentChute dry-run
  diagnostics, and improved Codex setup guidance through the installed
  `agentlint` Python package.

---

## v2.3.0 (2026-05-14) — AgentLint 2.3 Compatibility

- Aligns the Claude Code plugin release with AgentLint 2.3.0.
- No hook payload or resolver changes.
- Users get FastAPI-aware async findings, grouped text CI output, and
  accepted-pattern config support through the installed `agentlint` Python
  package.

---

## v2.2.0 (2026-05-10) — Public Docs Cleanup

- Removed the internal 2.1.0 release plan from the public plugin repo.
- Clarified plugin metadata and README copy so this repo reads as the Claude
  Code marketplace wrapper, while non-Claude setup lives in the main AgentLint
  package.
- No runtime hook behavior changes.
