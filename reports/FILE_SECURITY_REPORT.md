# File Security Report

- Verified empty file, spoofed extension/MIME, embedded PDF `/JavaScript`, and `.sh` script rejection (`test_file_upload_rejects_spoofed_and_malicious_files`).
- Verified unpaid download rejection (`403`), wrong-purpose token rejection (`403`), expired token rejection (`403`), and public QR path traversal protection (`404`) (`test_download_token_security_controls`).
- Verified Page-1 watermarked preview strips `/Author` metadata (`J17`).
- **Not Tested Live:** Firebase Storage bucket upload/download in local unit suite (uses `STORAGE_TYPE=local`); `storage.rules` enforces `allow read, write: if false;` on Firebase Storage.
