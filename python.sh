# Sourced by the setup scripts. Prints $PYTHON if set, else python3.11 or python3, whichever is 3.11 or newer.
find_python() {
  local candidate candidates=(python3.11 python3)
  if [[ -n ${PYTHON:-} ]]; then candidates=("$PYTHON"); fi
  for candidate in "${candidates[@]}"; do
    if "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
      printf '%s\n' "$candidate"
      return
    fi
  done
  echo 'Python 3.11 or newer is required. Install it or set PYTHON=/path/to/python3.11.' >&2
  return 1
}
