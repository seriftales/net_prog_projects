import struct
import zlib
from pathlib import Path


def create_sample_png(path: Path) -> None:
    def make_chunk(chunk_type: bytes, data: bytes) -> bytes:
        chunk = chunk_type + data
        crc = zlib.crc32(chunk) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + chunk + struct.pack(">I", crc)

    signature = b"\x89PNG\r\n\x1a\n"
    ihdr = make_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
    raw_pixel = b"\x00\xff\x00\x00"  # filter=0, R=255, G=0, B=0
    idat = make_chunk(b"IDAT", zlib.compress(raw_pixel))
    iend = make_chunk(b"IEND", b"")
    path.write_bytes(signature + ihdr + idat + iend)


def create_sample_pdf(path: Path) -> None:
    pdf_content = (
        b"%PDF-1.4\n"
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 300 144] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n"
        b"4 0 obj << /Length 44 >> stream\n"
        b"BT /F1 14 Tf 20 80 Td (SMTP Test PDF Belgesi) Tj ET\n"
        b"endstream endobj\n"
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n"
        b"xref\n0 6\n"
        b"0000000000 65535 f \n"
        b"0000000009 00000 n \n"
        b"0000000058 00000 n \n"
        b"0000000115 00000 n \n"
        b"0000000241 00000 n \n"
        b"0000000335 00000 n \n"
        b"trailer << /Size 6 /Root 1 0 R >>\n"
        b"startxref\n405\n%%EOF\n"
    )
    path.write_bytes(pdf_content)


def generate_all(output_dir: str = "samples") -> list[Path]:
    folder = Path(output_dir)
    folder.mkdir(parents=True, exist_ok=True)

    txt_path = folder / "ornek_metin.txt"
    png_path = folder / "ornek_gorsel.png"
    pdf_path = folder / "ornek_belge.pdf"

    txt_path.write_text(
        "Merhaba,\nBu dosya SMTP + POP3 + IMAP projesi icin uretilmis test metnidir.\n",
        encoding="utf-8",
    )
    create_sample_png(png_path)
    create_sample_pdf(pdf_path)

    return [txt_path, png_path, pdf_path]


if __name__ == "__main__":
    files = generate_all()
    print("Olusturulan test dosyalari:")
    for f in files:
        print(f" - {f}")