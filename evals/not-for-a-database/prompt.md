---
tags: [trigger]
max_turns: 15
timeout_seconds: 300
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Write a Postgres migration that adds a unique index on users.email without blocking writes, and tell me what to check before running it.
