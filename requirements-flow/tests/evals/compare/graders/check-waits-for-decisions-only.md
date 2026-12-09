---
type: regex
target: { source: file, path: check-result.txt }
pattern: '(stale|comparison report missing|path is |unknown id|not a requirement)'
match: not_contains
---
