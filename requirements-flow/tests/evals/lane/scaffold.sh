#!/bin/sh
# Requirements repo without a remote. 'main' holds the Pay now button requirement in the baseline req/2026-S50:
# approved, compiled and tagged. No requirement depends on it. Run with --scaffold.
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
S="$PLUGIN/tests/samples/button"
git init -q -b main .
git config user.email ayse@x.invalid
git config user.name ayse
sh "$PLUGIN/install.sh" . --lang en
cp "$S/team.md" team.md
mkdir -p inbox refine reqs/orders
cp "$S/inbox/mehmet-2026-11-02.md" inbox/
cp "$S/refine/order-pay.md" refine/
sed 's/^status: superseded$/status: approved/' "$S/reqs/orders/REQ-orders-pay-button.md" \
  > reqs/orders/REQ-orders-pay-button.md
git add -A
git commit -q -m "pay button requirement"
sh tools/req.sh compile --release 2026-S50 > /dev/null
git add -A
git commit -q -m "release 2026-S50"
git tag req/2026-S50
