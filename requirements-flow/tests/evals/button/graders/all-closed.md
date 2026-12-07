---
type: regex
target: { source: file, path: final-state.txt }
pattern: 'refine/[^:]+:status: open'
match: not_contains
---
