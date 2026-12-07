#!/bin/sh
# Empty requirements repo with the requirements-flow template installed. Run with --scaffold.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
PLUGIN=$(cd "$HERE/../../.." && pwd)
git init -q -b main .
git config user.email ayse@x.invalid
git config user.name ayse
sh "$PLUGIN/install.sh" . --lang en
cp "$PLUGIN/tests/samples/shop/team.md" team.md
git add -A
git commit -q -m init
