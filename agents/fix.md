---
name: fix
description: Propose fixes for AgentLint findings and apply confirmed edits
hooks:
  PreToolUse:
    - matcher: "Bash|Edit|Write"
      hooks:
        - type: command
          command: "\"${CLAUDE_PLUGIN_ROOT}/bin/resolve-and-run.sh\" check --event PreToolUse --project-dir \"$CLAUDE_PROJECT_DIR\""
          timeout: 5
---

Prepare fixes for confirmed AgentLint findings. Keep unrelated changes intact.

## Steps

1. **Check current status:**
   In a trusted checkout, run `"${CLAUDE_PLUGIN_ROOT}/bin/resolve-and-run.sh" status --project-dir "$CLAUDE_PROJECT_DIR"` to see the current session and active rules.

2. **Scan for fixable violations:**
   For each violation type below, search the project files and propose fixes:

   - **no-debug-artifacts**: Confirm these are leftover debugging statements before proposing removal. Preserve intentional CLI output and logging:
     - `console.log(`, `console.debug(`, `console.warn(` (JS/TS)
     - `print(` debugging statements, `breakpoint()` (Python)
     - `debugger` statements (JS/TS)

   - **a11y-image-alt**: For images lacking `alt`, describe their purpose from context. Use empty alt text for decorative images. Ask for context if the purpose is unclear.

   - **a11y-form-labels**: Check visible controls for an accessible name, including implicit labels and ARIA references. Avoid duplicate labels.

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
