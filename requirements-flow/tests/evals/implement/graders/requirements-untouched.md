---
type: regex
target: { source: file, path: changed-files.txt }
pattern: '(reqs|refine|releases|inbox|tools)/'
match: not_contains
---
