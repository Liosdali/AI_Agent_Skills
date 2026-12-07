#!/bin/sh
# Runs req.py with the first working Python 3.8+ (python3, python, py -3).
for cmd in "python3" "python" "py -3"; do
  if $cmd -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' >/dev/null 2>&1; then
    exec $cmd "$(dirname "$0")/req.py" "$@"
  fi
done
echo "Python 3.8+ not found." >&2
exit 1
