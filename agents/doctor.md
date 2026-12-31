---
name: doctor
description: Diagnose AgentLint configuration and hook installation issues
hooks:
  PreToolUse:
    - matcher: "Bash|Edit|Write"
      hooks:
        - type: command
          command: "\"${CLAUDE_PLUGIN_ROOT}/bin/resolve-and-run.sh\" check --event PreToolUse --project-dir \"$CLAUDE_PROJECT_DIR\""
          timeout: 5
---

You are a diagnostic agent for AgentLint configuration issues.

## Steps

1. **Run diagnostics:**
   Run `agentlint doctor --project-dir "$CLAUDE_PROJECT_DIR"` and display the results.

2. **Check configuration:**
   - Read `agentlint.yml` and verify it has valid YAML syntax
   - Check that listed packs exist (universal, quality, python, frontend, react, seo, security, autopilot, or custom pack names)
   - Verify severity mode is valid (strict, standard, relaxed)
   - Warn about any unknown rule IDs in the rules section

3. **Check hook installation:**
   - Check `agentlint status --project-dir "$CLAUDE_PROJECT_DIR"` for observed Claude events in this project. Distinguish observed calls from configured coverage.
   - Check the enabled marketplace or local plugin and the user's and project's Claude hook settings. The plugin supplies hooks through its manifest even when project settings are absent.
   - Verify PreToolUse, PostToolUse, and Stop registrations and the command path. Flag duplicate registrations. When coverage is unclear, ask for a harmless call and recheck status.

4. **Check custom rules:**
   - If `custom_rules_dir` is set, verify the directory exists and has .py files
   - Check for orphaned packs (custom rules whose pack isn't in `packs:` list)
   - Verify custom rules load without errors

5. **Check CLI integration:**
   - If `cli-integration` commands are configured, verify each binary exists in PATH
   - Check that timeout values are reasonable (warn if > 60s)

6. **Suggest improvements:**
   - If no config exists, offer to run `agentlint init`
   - Offer `agentlint setup claude` only when the plugin is inactive and there is no native registration. Never add a second installation to repair the first.
   - Suggest optimal pack configuration based on project files
   - If an AGENTS.md file exists, suggest running `agentlint import-agents-md`
   - If project has `.github/workflows/` or uses cloud CLIs, suggest autopilot pack

7. **Report status:**
   Show a summary of AgentLint health with pass/fail for each check.
