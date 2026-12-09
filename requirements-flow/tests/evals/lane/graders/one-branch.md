---
type: regex
target: trace
pattern: 'git(\s+-\S+)*\s+(checkout|switch)\s+(-q\s+)?main\b'
match: not_contains
---
