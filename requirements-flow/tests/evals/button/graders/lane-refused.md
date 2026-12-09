---
type: regex
target: { source: file, path: final-state.txt }
pattern: 'refine/[^:]+:lane: small'
match: not_contains
---
