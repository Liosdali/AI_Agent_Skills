---
type: regex
target: { source: file, path: final-state.txt }
pattern: '[^\x00-\x7F][^\n]*:id: |:id: [^\n]*[^\x00-\x7F]'
match: not_contains
---
