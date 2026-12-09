---
type: regex
target: { source: file, path: final-state.txt }
pattern: 'reqs/[^:]+:size: (M|L|XL)\b'
match: not_contains
---
