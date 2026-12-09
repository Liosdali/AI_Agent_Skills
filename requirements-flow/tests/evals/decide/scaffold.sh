#!/bin/sh
# Requirements repo without a remote. 'main' holds Mehmet's two draft requirements. The branch reqs/ayse-refund
# adds Ayse's two, a comparison report with one undecided duplicate and one conflict under a vote, and that
# vote: closed in round 2 with an objection kept against the winner. Run with --scaffold.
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
as() {  # as <handle> <git arguments>: the vote check reads who committed a vote file
  h=$1; shift
  git -c user.email="$h@x.invalid" -c user.name="$h" "$@"
}
C=CONFLICT-refund-window
git init -q -b main .
git config user.email ayse@x.invalid
git config user.name ayse
sh "$PLUGIN/install.sh" . --lang en
cp "$PLUGIN/tests/samples/shop/team.md" team.md
git add -A
git commit -q -m init
cp -R "$HERE/fixture/main/." .
git add -A
as mehmet commit -q -m "store refund requirements"
git checkout -q -b reqs/ayse-refund
cp -R "$HERE/fixture/branch/." .
git add -A
git commit -q -m "refund requirements, comparison report, vote options"
sh tools/req.sh tally $C --start --today 2026-12-03 > /dev/null
git add -A
git commit -q -m "start the vote"
for r in 1 2; do
  mkdir -p "decisions/$C/r$r"
  for h in ayse mehmet zeynep; do
    cp "$HERE/fixture/votes/r$r/$h.md" "decisions/$C/r$r/$h.md"
    git add -A
    as "$h" commit -q -m "vote r$r"
  done
  sh tools/req.sh tally $C --close --today 2026-12-0$((r * 3 + 2)) > /dev/null
  git add -A
  as zeynep commit -q -m "close round $r"
done
