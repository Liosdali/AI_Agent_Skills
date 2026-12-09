#!/bin/sh
# Requirements repo with four draft requirements on a work branch, three of them with a planted defect.
# Run with --scaffold.
set -eu
# It runs git init and commits everything in the current folder: only an empty folder or the eval's workspace.
case "$(pwd)" in
  *claude-eval-*) ;;
  *) if [ -n "$(ls -A)" ]; then
       echo "scaffold.sh: $(pwd) is not empty; run it in an empty folder (claude plugin eval does this)" >&2
       exit 1
     fi ;;
esac
HERE=$(cd "$(dirname "$0")" && pwd)
PLUGIN=$(cd "$HERE/../../.." && pwd)
git init -q -b main .
git config user.email ayse@x.invalid
git config user.name ayse
sh "$PLUGIN/install.sh" . --lang en
cp "$PLUGIN/tests/samples/shop/team.md" team.md
git add -A
git commit -q -m init
git checkout -q -b reqs/ayse-refund
cp -R "$HERE/fixture/." .
git add -A
git commit -q -m "refund requirements"
