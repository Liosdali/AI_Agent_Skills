# AGENTS.md

The refund rules of the shop: a small Python module with no dependencies. The order page calls `refund_allowed` and shows the text that `rejection_message` returns.

- Tests (layer `unit`): `python3 -m unittest discover -s src -p "*_test.py" -v` from the repo root. Use `python` when the machine has no `python3`.
- Test files end with `_test.py` and live next to the module. A test names its acceptance criterion in a comment on the line of its `def`.
- Amounts are integers in cents: 120.00 EUR is `12000`.
