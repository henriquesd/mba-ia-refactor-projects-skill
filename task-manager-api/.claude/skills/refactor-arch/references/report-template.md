# Audit Report Template (Phase 2)

Print the report **exactly** in this structure (Markdown inside a plain frame). Keep the
headings and field labels in English so reports are comparable across projects; the
`Description` / `Impact` / `Recommendation` text may follow the language of the codebase.

## Rules

1. Header values come from Phase 1 (same file and line counts).
2. `Summary` counts must equal the number of findings of each severity below.
3. Findings are sorted CRITICAL → HIGH → MEDIUM → LOW; inside a severity, by impact.
4. Every finding has:
   - `#n` sequential number and `[SEVERITY]` taken from the catalog
   - the catalog ID in parentheses after the title, e.g. `(AP-02)`
   - `File:` with **exact** `path:line` or `path:start-end` — paths relative to the project
     root; several locations separated by `, `
   - `Description` (what the code does — quote the offending snippet when short),
     `Impact` (why it matters), `Recommendation` (what Phase 3 will do; reference the
     playbook ID)
5. The `Deprecated APIs` section is mandatory: list each deprecated call with its modern
   replacement, or write `None detected for <stack + versions>`.
6. End with the totals frame and the confirmation question.

## Template

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <folder name>
Stack:   <Language> + <Framework> <version> (<DB engine/driver>)
Files:   <n> analyzed | ~<n> lines of code
Date:    <YYYY-MM-DD>

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### #1 [CRITICAL] <Title> (AP-xx)
File: <path>:<line or range>[, <path>:<line>]
Description: <what is wrong, with a short snippet>
Impact: <consequence>
Recommendation: <fix> (PB-xx)

### #2 [HIGH] <Title> (AP-xx)
File: ...
Description: ...
Impact: ...
Recommendation: ...

... (all findings)

## Deprecated APIs
| Location | Deprecated API | Modern replacement |
|---|---|---|
| <path>:<line> | <call> | <replacement> |
(or: None detected for <stack + versions>)

## Architecture Notes
- Current: <architecture label from Phase 1>
- Target:  <MVC layout that Phase 3 will produce, one line>

================================
Total: <n> findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

## Example finding (good)

```
### #3 [CRITICAL] SQL Injection (AP-02)
File: models.py:28, models.py:47-50, models.py:110
Description: Queries are built by concatenation, e.g.
  "SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"
Impact: POST /login with email "' OR '1'='1" authenticates as the first user.
Recommendation: Use parameterized queries in every model method (PB-02).
```

## Example finding (bad — do not do this)

```
### [HIGH] Bad code
File: models.py
Description: The code has problems.
```
(no number, no catalog ID, no line, no impact, vague description)


