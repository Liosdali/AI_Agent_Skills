#!/bin/sh
# Requirements repo with an approved-then-live Pay now button requirement to change. Run with --scaffold.
set -eu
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
cp "$S/reqs/orders/REQ-orders-pay-button.md" reqs/orders/
sed 's/^status: superseded$/status: approved/' reqs/orders/REQ-orders-pay-button.md > pay-button.tmp
mv pay-button.tmp reqs/orders/REQ-orders-pay-button.md
git add -A
git commit -q -m init
