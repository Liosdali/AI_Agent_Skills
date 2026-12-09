#!/bin/sh
# A dedicated requirements repo with release 2026-S50 compiled and tagged, and a code repo of its own in ./code.
# The code builds one requirement as stated and one with another value (15 days, not 14). Run with --scaffold.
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
cp -R "$HERE/fixture/reqs-repo/." .
echo "code/" >> .git/info/exclude
git add -A
git commit -q -m "requirements for 2026-S50"
sh tools/req.sh compile --release 2026-S50 > /dev/null
git add -A
git commit -q -m "release 2026-S50"
git tag req/2026-S50
mkdir code
cp -R "$HERE/fixture/code/." code
git -C code init -q -b main
git -C code config user.email ayse@x.invalid
git -C code config user.name ayse
git -C code add -A
git -C code commit -q -m "refund rules"
