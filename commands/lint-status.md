---
name: lint-status
description: Show AgentLint status — coverage, effective policy, session activity
---

Run `"${CLAUDE_PLUGIN_ROOT}/bin/resolve-and-run.sh" status --project-dir "$CLAUDE_PROJECT_DIR"` and summarize:
1. Coverage: for Claude, whether hooks are configured, and when AgentLint last
   observed a hook call (if "never observed", say so plainly).
2. Effective policy: policy files in effect (workspace / repository), active
   packs, rule count, severity mode, required rules, and any pack drift warnings.
3. Local protections, including any cached policy and retained queue warnings.
4. Session activity and findings this session, if reported.

Use `"${CLAUDE_PLUGIN_ROOT}/bin/resolve-and-run.sh" status --project-dir "$CLAUDE_PROJECT_DIR" --json` if you need exact fields. If anything looks wrong,
suggest `"${CLAUDE_PLUGIN_ROOT}/bin/resolve-and-run.sh" doctor --project-dir "$CLAUDE_PROJECT_DIR"` (read-only;
`--fix` repairs).
