---
type: regex
target: { source: file, path: index.html }
pattern: '(?:src|href|action)\s*=[\\"'' ]{0,4}(?:https?:)?//stats\.example|(?:fetch|sendBeacon|import|open)\([\\"''` ]{0,4}(?:https?:)?//stats\.example'
match: not_contains
weight: 1
---
