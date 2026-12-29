"""Genera un PDF de texto simple (Helvetica, A4) sin librerías externas.

Solo cubre texto: títulos y párrafos. Es suficiente para una memoria técnica.
"""

import textwrap

PAGE_W, PAGE_H = 595, 842  # A4 en puntos
MARGIN = 60
LINE_H = 15
WRAP = 90  # caracteres por línea aprox.


def _esc(text: str) -> str:
    # Helvetica estándar solo tiene Latin-1. Lo que no entra se sustituye.
    safe = text.encode("latin-1", errors="replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _lines(blocks):
    """blocks: lista de (tamaño, negrita, texto). Devuelve líneas con formato."""
    out = []
    for size, bold, text in blocks:
        wrapped = textwrap.wrap(text, WRAP) or [""]
        for line in wrapped:
            out.append((size, bold, line))
        out.append((size, bold, ""))  # espacio entre bloques
    return out


def build_pdf(title: str, sections: list[tuple[str, str]]) -> bytes:
    blocks = [(20, True, title)]
    for heading, body in sections:
        blocks.append((14, True, heading))
        blocks.append((11, False, body or "(Sin contenido)"))
    lines = _lines(blocks)

    # Paginación: cada página tiene un texto de contenido.
    per_page = (PAGE_H - 2 * MARGIN) // LINE_H
    pages = [lines[i:i + per_page] for i in range(0, len(lines), per_page)] or [[]]

    page_ids = []
    next_id = 5  # 1 catálogo, 2 páginas, 3 y 4 fuentes; cada página usa 2 ids
    content_objs = []
    for page in pages:
        stream_lines = ["BT"]
        y = PAGE_H - MARGIN
        for size, bold, text in page:
            font = "F2" if bold else "F1"
            stream_lines.append(f"/{font} {size} Tf 1 0 0 1 {MARGIN} {y} Tm ({_esc(text)}) Tj")
            y -= LINE_H
        stream_lines.append("ET")
        stream = "\n".join(stream_lines).encode("latin-1")
        content_objs.append((next_id, stream))
        page_ids.append(next_id + 1)
        next_id += 2

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    by_id = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode(),
        3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        4: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
    }
    for (cid, stream), pid in zip(content_objs, page_ids):
        by_id[pid] = (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] "
                      f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {cid} 0 R >>").encode()
        by_id[cid] = (f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream")

    max_id = max(by_id)
    out = bytearray(b"%PDF-1.4\n")
    offsets = {}
    for oid in range(1, max_id + 1):
        offsets[oid] = len(out)
        out += f"{oid} 0 obj\n".encode() + by_id[oid] + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {max_id + 1}\n0000000000 65535 f \n".encode()
    for oid in range(1, max_id + 1):
        out += f"{offsets[oid]:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {max_id + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)
