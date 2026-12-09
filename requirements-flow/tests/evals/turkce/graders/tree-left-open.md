---
type: regex
target: { source: file, path: final-state.txt }
pattern: 'refine/[^:]+:status: closed'
match: not_contains
---
