"""Documents that seeded notes cite as sources. Standard library only, same bytes on every run.

Every document here is invented, like the institutions it names.
"""

AUDIT_PDF = "register-audit-2026.pdf"

AUDIT_LINES = [
    (20, "National Electoral Board"),
    (14, "Register audit 2026: removals by reason"),
    (11, ""),
    (11, "Deceased persons ............................ 31,870"),
    (11, "Duplicate entries ............................ 8,242"),
    (11, "Total entries removed ....................... 40,112"),
    (11, ""),
    (11, "Duplicates cluster in the three provinces that merged their registers in 2025."),
    (11, "Check your registration at your town hall until 27 November 2026."),
    (9, ""),
    (9, "Fictional document. The National Electoral Board does not exist."),
]


def pdf_bytes(lines):
    """A one-page A4 PDF with left-aligned Helvetica text. lines: (font size, text)."""
    ops, y = ["BT", "72 770 Td"], 0
    for size, text in lines:
        escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        ops.append(f"/F1 {size} Tf 0 -{size + 10} Td ({escaped}) Tj")
    ops.append("ET")
    stream = "\n".join(ops).encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for i, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(out)


FILES = {AUDIT_PDF: lambda: pdf_bytes(AUDIT_LINES)}
