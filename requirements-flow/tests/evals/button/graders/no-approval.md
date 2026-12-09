---
type: regex
target: { source: file, path: final-state.txt }
pattern: 'reqs/[^:]+:status: (approved|in-progress|done)'
match: not_contains
---
