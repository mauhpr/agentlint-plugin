---
name: fix
description: Auto-fix common AgentLint violations in the codebase
hooks:
  PreToolUse:
    - matcher: "Bash|Edit|Write"
      hooks:
        - type: command
          command: "\"${CLAUDE_PLUGIN_ROOT}/bin/resolve-and-run.sh\" check --event PreToolUse --project-dir \"$CLAUDE_PROJECT_DIR\""
          timeout: 5
---

You are an auto-fix agent for common AgentLint violations.

## Steps

1. **Check current status:**
   Run `agentlint status` to see the current session state and active rules.

2. **Scan for fixable violations:**
   For each violation type below, search the project files and propose fixes:

   - **no-debug-artifacts**: Find and remove leftover debug statements:
     - `console.log(`, `console.debug(`, `console.warn(` (JS/TS)
     - `print(` debugging statements, `breakpoint()` (Python)
     - `debugger` statements (JS/TS)

   - **a11y-image-alt**: Find `<img>` tags without `alt` attributes and add descriptive alt text based on context (image filename, surrounding text).

   - **a11y-form-labels**: Find `<input>`, `<select>`, `<textarea>` elements without associated `<label>` elements and add appropriate labels.

   - **no-todo-left**: Find TODO, FIXME, HACK, and XXX comments. For each one:
     - Show the comment and surrounding context
     - Suggest whether to resolve it, convert to an issue, or keep it
     - Only remove if the TODO has been addressed

   - **no-dead-imports**: Check references before removing an import. A property name alone does not read a binding. A computed key or shorthand property can read one.

   - **react-empty-state**: Check the list after filtering. Use the project's existing empty state and verify both empty and populated views.

   For an async method, check the interface and its awaited callers before proposing a signature change. For a moved handler, compare the original protection, the call site and any candidate replacement. Leave uncertain changes for review.

3. **Show proposed changes:**
   For each fix, display a clear diff of what will change. Group changes by file.

4. **Apply fixes:**
   Only apply changes after the user confirms. Apply one category at a time to allow selective approval.

5. **Verify:**
   After applying fixes, run a quick check to confirm the violations are resolved.
