import io
import os

from pypdf import PdfReader, PdfWriter
from pypdf.errors import FileNotDecryptedError, PdfReadError
from reportlab.lib import colors
from reportlab.pdfgen import canvas


def create_watermark_overlay(width: float, height: float) -> io.BytesIO:
    """Generates a transparent PDF overlay with diagonal watermarks and warnings."""
    packet = io.BytesIO()
    can = canvas.Canvas(packet, pagesize=(width, height))

    # Top & Bottom Warning Banners
    can.setFillColor(colors.HexColor("#DC2626"))
    can.setFont("Helvetica-Bold", 10)
    can.drawCentredString(
        width / 2.0,
        height - 25,
        "MARGINLY — CONFIDENTIAL FIRST-PAGE PREVIEW ONLY — NOT FULL DELIVERABLE",
    )
    can.drawCentredString(
        width / 2.0,
        20,
        "FULL PDF & DOCX UNLOCKED AUTOMATICALLY UPON PAYMENT VERIFICATION",
    )

    # Diagonal Big Watermarks
    can.saveState()
    can.translate(width / 2.0, height / 2.0)
    can.rotate(45)

    can.setFillColor(colors.Color(0.8, 0.2, 0.2, alpha=0.25))
    can.setFont("Helvetica-Bold", 42)
    can.drawCentredString(0, 40, "PREVIEW ONLY — UNPAID")
    can.drawCentredString(0, -20, "MARGINLY ACADEMIC TEAM")
    can.setFont("Helvetica-Bold", 24)
    can.drawCentredString(0, -60, "DO NOT DISTRIBUTE")

    can.restoreState()
    can.save()
    packet.seek(0)
    return packet


def generate_first_page_preview_bytes(pdf_bytes: bytes) -> bytes:
    """
    Extracts the first page from PDF bytes in memory, strips annotations and
    document metadata, stamps it with an indelible Marginly preview watermark,
    and returns the watermarked PDF bytes.
    """
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
    except (PdfReadError, Exception) as exc:
        raise ValueError(f"Invalid or corrupted PDF file: {exc}") from exc

    if reader.is_encrypted:
        raise ValueError("Password-protected or encrypted PDFs are not supported.")

    try:
        num_pages = len(reader.pages)
    except FileNotDecryptedError as exc:
        raise ValueError("Password-protected or encrypted PDFs are not supported.") from exc

    if num_pages == 0:
        raise ValueError("Source PDF has no pages.")

    first_page = reader.pages[0]
    # Strip interactive annotations (links, embedded scripts, hidden comments)
    if "/Annots" in first_page:
        del first_page["/Annots"]

    box = first_page.mediabox
    width = float(box.width)
    height = float(box.height)

    overlay_stream = create_watermark_overlay(width, height)
    overlay_reader = PdfReader(overlay_stream)
    watermark_page = overlay_reader.pages[0]

    first_page.merge_page(watermark_page)

    writer = PdfWriter()
    writer.add_page(first_page)
    # Strip original author/producer metadata from preview
    writer.add_metadata({"/Producer": "Marginly Preview Engine", "/Title": "Marginly Preview"})

    output_stream = io.BytesIO()
    writer.write(output_stream)
    output_stream.seek(0)
    return output_stream.read()


def generate_first_page_preview(input_pdf_path: str, output_preview_path: str) -> str:
    """File-path wrapper for backward compatibility."""
    with open(input_pdf_path, "rb") as f_in:
        preview_bytes = generate_first_page_preview_bytes(f_in.read())
    os.makedirs(os.path.dirname(os.path.abspath(output_preview_path)), exist_ok=True)
    with open(output_preview_path, "wb") as f_out:
        f_out.write(preview_bytes)
    return output_preview_path
