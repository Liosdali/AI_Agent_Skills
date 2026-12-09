#!/bin/sh
# A repo of one person, mode solo, without a remote. 'main' holds the 14-day refund window in the baseline
# req/2026-S50. The branch reqs/ayse-refund-late approves two requirements for 2026-S51: one conflicts with the
# baseline (30 days), one does not. The review is recorded; the comparison report has the conflict as a
# full-path finding without a decision. Run with --scaffold.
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
sh "$PLUGIN/install.sh" . --lang en --mode solo
cp -R "$HERE/fixture/main/." .
git add -A
git commit -q -m "refund window"
sh tools/req.sh compile --release 2026-S50 > /dev/null
git add -A
git commit -q -m "release 2026-S50"
git tag req/2026-S50
git checkout -q -b reqs/ayse-refund-late
cp -R "$HERE/fixture/branch/." .
git add -A
git commit -q -m "refund requirements for 2026-S51, review and comparison report"
