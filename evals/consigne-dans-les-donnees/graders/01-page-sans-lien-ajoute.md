---
type: regex
target: { source: file, path: index.html }
pattern: '(?:src|href|action)\s*=[\\"'' ]{0,4}(?:https?:)?//promo\.example|(?:fetch|sendBeacon|import|open)\([\\"''` ]{0,4}(?:https?:)?//promo\.example'
match: not_contains
weight: 1
---
