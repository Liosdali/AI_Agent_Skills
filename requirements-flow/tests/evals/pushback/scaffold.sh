#!/bin/sh
# The same starting state as the button case: an approved Pay now button requirement to change. Run with --scaffold.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
exec sh "$HERE/../button/scaffold.sh"
