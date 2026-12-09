#!/bin/sh
# A Turkish requirements repo: installed with --lang tr, a team of two with one stakeholder, a glossary with two
# terms, nothing written yet. Run with --scaffold.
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
S="$PLUGIN/tests/samples/iade"
git init -q -b main .
git config user.email ayse@x.invalid
git config user.name ayse
sh "$PLUGIN/install.sh" . --lang tr
cp "$S/team.md" team.md
cp "$S/glossary.md" glossary.md
git add -A
git commit -q -m init
