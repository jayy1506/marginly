# Ralph Loop Protocol (Iterative Verification Engine)

The **Ralph Loop** is the iterative feedback and verification protocol governing all development tasks on ScholarDesk.

```
       [ 1. PLAN & ISOLATE ]
                 │
                 ▼
       [ 2. PROPOSE & ASK ]
                 │  (User Confirmation)
                 ▼
       [ 3. EXECUTE CLEANLY ]
                 │
                 ▼
       [ 4. TEST & VERIFY ] ───(Failed)───┐
                 │                        │ (Self-Correction)
              (Passed)                    ▼
                 │             [ REFINE & RE-TEST ]
                 ▼
       [ 5. SUMMARIZE & PROCEED ]
```

### Core Invariants of the Ralph Loop:
1. **Never Assume — Ask Before Changing**: Propose the exact file diffs/plans before modifying code.
2. **Deterministic Verification**: No feature is declared complete until an automated test executes against the running code and asserts expectations.
3. **Continuous Build Health**: Every frontend iteration must pass `npm run build` with zero warnings/errors.
4. **Anonymity Auditing**: Run regex checks to confirm administrative emails and personal identities never appear in serialized payloads.
