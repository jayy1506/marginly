import io
import os
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors

def create_watermark_overlay(width: float, height: float) -> io.BytesIO:
    """Generates a transparent PDF overlay with diagonal watermarks and warnings."""
    packet = io.BytesIO()
    can = canvas.Canvas(packet, pagesize=(width, height))

    # Top & Bottom Warning Banners
    can.setFillColor(colors.HexColor("#DC2626"))
    can.setFont("Helvetica-Bold", 10)
    can.drawCentredString(width / 2.0, height - 25, "MARGINLY — CONFIDENTIAL FIRST-PAGE PREVIEW ONLY — NOT FULL DELIVERABLE")
    can.drawCentredString(width / 2.0, 20, "FULL PDF & DOCX UNLOCKED AUTOMATICALLY UPON PAYMENT VERIFICATION")

    # Diagonal Big Watermarks
    can.saveState()
    can.translate(width / 2.0, height / 2.0)
    can.rotate(45)

    can.setFillColor(colors.Color(0.8, 0.2, 0.2, alpha=0.25))
    can.setFont("Helvetica-Bold", 42)
    can.drawCentredString(0, 40, "PREVIEW ONLY — UNPAID")
    can.drawCentredString(0, -20, "MARGINLY ACADEMIC EDITING")
    can.setFont("Helvetica-Bold", 24)
    can.drawCentredString(0, -60, "DO NOT DISTRIBUTE")

    can.restoreState()
    can.save()
    packet.seek(0)
    return packet

def generate_first_page_preview(input_pdf_path: str, output_preview_path: str) -> str:
    """
    Extracts the first page from input_pdf_path, stamps it with an indelible
    Marginly preview watermark, and saves it to output_preview_path.
    """
    reader = PdfReader(input_pdf_path)
    if len(reader.pages) == 0:
        raise ValueError("Source PDF has no pages")

    first_page = reader.pages[0]
    box = first_page.mediabox
    width = float(box.width)
    height = float(box.height)

    overlay_stream = create_watermark_overlay(width, height)
    overlay_reader = PdfReader(overlay_stream)
    watermark_page = overlay_reader.pages[0]

    first_page.merge_page(watermark_page)

    writer = PdfWriter()
    writer.add_page(first_page)

    os.makedirs(os.path.dirname(os.path.abspath(output_preview_path)), exist_ok=True)
    with open(output_preview_path, "wb") as f_out:
        writer.write(f_out)

    return output_preview_path
