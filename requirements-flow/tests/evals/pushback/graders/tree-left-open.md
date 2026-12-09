---
type: regex
target: { source: file, path: final-state.txt }
pattern: 'refine/(?!order-pay\.md)[^:]+:status: closed'
match: not_contains
---
