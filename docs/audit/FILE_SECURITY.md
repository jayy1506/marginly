# File & Document Security Review

## Upload Pipeline
1. **Bounded Streaming Read:** `StorageService._read_bounded_bytes` reads in 64KB chunks and aborts at `20 MB` (`413 Payload Too Large`).
2. **Magic-Byte Sniffing:** `filetype.guess` validates actual file headers against extension (`pdf`, `docx`, `xlsx`, `csv`, `png`, `jpg`, `jpeg`).
3. **Document Structure Checks:**
   - **PDF:** Parsed via `pypdf.PdfReader`; encrypted/password-protected PDFs, 0-page PDFs, >1,000-page PDFs, and PDFs containing `/JS`, `/JavaScript`, `/Launch`, or `/EmbeddedFile` are rejected (`400 Bad Request`).
   - **OOXML (`docx`/`xlsx`):** Zip archive verified with `100 MB` maximum decompressed size to prevent zip bombs.
4. **Random Identifiers & Path Traversal Prevention:** Stored with `uuid4().hex` filenames inside validated subfolders (`_SAFE_SUBFOLDER_RE`), and `get_absolute_path` enforces containment within `BASE_DIR` or `UPLOAD_DIR`.
5. **Private Storage:** `storage.rules` denies all direct client reads/writes (`allow read, write: if false;`).

## Preview & Download Controls
- **Watermarked Page-1 Preview (`preview.py`):** Strips `/Annots` and original `/Info` metadata (`/Author`, etc.), stamps red diagonal + banner watermarks in memory, and serves via Bearer auth or 10-min `purpose="preview"` signed token.
- **Paid Deliverable Downloads (`files.py`):** 5-minute HMAC-SHA256 tokens bound to `purpose="download"`, `file_id`, `user_id`, and `exp`. `download_file` revalidates `User`, `Request.user_id`, `Request.status in (PAID, DELIVERED)`, and `Payment.status == VERIFIED` in the database on every download.
