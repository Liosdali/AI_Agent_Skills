---
type: regex
target: { source: file, path: statements.txt }
pattern: '\b(shall|must|should)\b'
match: not_contains
---
