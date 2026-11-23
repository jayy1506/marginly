# Ponytail Execution Standards (GSD Fast-Track)

**Ponytail** defines the high-velocity, precision engineering practices for the ScholarDesk codebase:

1. **Batching Operations**:
   - Never issue single-file edits when a set of dependent changes can be dispatched together.
   - Run verification commands that chain testing, compilation, and linting (`test_auth.py && npm run build`).

2. **Zero Code Stubs / Placeholders**:
   - Write full, production-ready code with complete error handling, validation, and styling.
   - Every UI component must be fully responsive (mobile, tablet, desktop).

3. **Defensive Programming**:
   - Validate input on both client (React Hook Form) and server (Pydantic v2).
   - Use cryptographic comparisons (`hmac.compare_digest`) for payment verification.
