#!/bin/sh
# Resolve the agentlint binary across common install methods.
# Claude Code runs hooks via /bin/sh with a minimal PATH, so we
# probe well-known locations before trying the installed Python module.

set -e

requested_command=${1-}

# Apply this before resolving any console script, including sysconfig's
# installed entry point. Interpreter flags do not survive an exec.
unset PYTHONPATH PYTHONHOME

if command -v agentlint >/dev/null 2>&1; then
  set -- agentlint "$@"
elif [ -x "$HOME/.local/bin/agentlint" ]; then
  set -- "$HOME/.local/bin/agentlint" "$@"
elif [ -x "$HOME/.local/share/uv/tools/agentlint/bin/agentlint" ]; then
  set -- "$HOME/.local/share/uv/tools/agentlint/bin/agentlint" "$@"
else
  # Keep pip's user site available unless the caller disabled it.
  # -E by itself would silently ignore PYTHONNOUSERSITE.
  options=-E
  if [ -n "${PYTHONNOUSERSITE-}" ]; then
    options=-I
  fi
  launcher='
import sys
if sys.path[:1] == [""]:
    del sys.path[0]
import os, runpy, sysconfig
from importlib.machinery import PathFinder
from importlib.util import find_spec

retry = sys.argv.pop(1)
script = os.path.join(sysconfig.get_path("scripts"), "agentlint")
if os.path.isfile(script) and os.access(script, os.X_OK):
    os.execv(script, [script, *sys.argv[1:]])

# Check for the module entry point without importing a partial package.
entry = find_spec("agentlint")
if entry and entry.submodule_search_locations is not None:
    entry = PathFinder.find_spec("agentlint.__main__", entry.submodule_search_locations)
if entry:
    runpy.run_module("agentlint", run_name="__main__", alter_sys=True)
elif retry:
    options = "-I" if sys.flags.isolated else "-E"
    os.execvp("python", ["python", options, "-c", retry, "", *sys.argv[1:]])
else:
    print("agentlint: command not found. Install with: pip install agentlint", file=sys.stderr)
    sys.exit(127)
'
  retry=''
  if command -v python3 >/dev/null 2>&1; then
    interpreter=python3
    # Only an absent installation can try the next interpreter. Never
    # infer absence from an engine exit code or replay a native event.
    if command -v python >/dev/null 2>&1; then
      retry=$launcher
    fi
  elif command -v python >/dev/null 2>&1; then
    interpreter=python
  else
    echo "agentlint: command not found. Install with: pip install agentlint" >&2
    exit 127
  fi
  set -- "$interpreter" "$options" -c "$launcher" "$retry" "$@"
fi

# Policy output and status belong to the engine, including exit 2.
if [ "$requested_command" != observe ]; then
  exec "$@"
fi

# Hold the passive reply until we know the engine understood observe.
# Legacy engines report either Click's missing command or 'unsupported observe'.
# Command substitution strips final newlines. A marker we append ourselves
# preserves the exact JSON text and distinguishes abstention from a reply.
observe_once() {
  exec 3>&1
  result=0
  diagnostic=$(exec "$@" 2>&1 >&3 3>&-) || result=$?
  case "$result:$diagnostic" in
    2:"Usage: "*"
Error: No such command 'observe'."|2:*"
Usage: "*"
Error: No such command 'observe'."|2:"Error: No such command 'observe'."|2:"unsupported observe")
      echo "agentlint: activity visibility unknown; upgrade AgentLint to 2.11.0 or newer for passive observation. Existing policy checks remain active." >&2
      printf 'drop'
      return 0
      ;;
  esac
  if [ -n "$diagnostic" ]; then
    printf '%s\n' "$diagnostic" >&2
  fi
  printf 'keep'
  return "$result"
}
status=0
reply=$(observe_once "$@") || status=$?
case "$reply" in
  *keep) printf '%s' "${reply%keep}" ;;
esac
exit "$status"
