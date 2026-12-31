---
name: lint-config
description: Show or edit AgentLint configuration
---

Read the `agentlint.yml` file in the project root and display:
1. Current severity mode (standard/strict/relaxed)
2. Active packs (built-in and custom)
3. Rule overrides
4. Custom rules directory and custom packs
5. CLI integration commands (if configured)

If the user wants to change settings, edit the agentlint.yml file.

Notes:
- `universal` and `quality` are always active, even with an explicit `packs:` list; `exclude_packs: [quality]` turns one off deliberately.
- The `security` and `autopilot` packs are opt-in.
- Custom packs activate when listed in `packs:` and `custom_rules_dir` is set.
- CLI integration runs external tools (linters, scanners) on PostToolUse.
- Use `"${CLAUDE_PLUGIN_ROOT}/bin/resolve-and-run.sh" list-rules` to see all rules. Add `--pack` with the chosen pack name to filter.
- Run `"${CLAUDE_PLUGIN_ROOT}/bin/resolve-and-run.sh" doctor --project-dir "$CLAUDE_PROJECT_DIR"` to diagnose misconfigurations.
- Full reference: https://github.com/mauhpr/agentlint/blob/main/docs/configuration.md
