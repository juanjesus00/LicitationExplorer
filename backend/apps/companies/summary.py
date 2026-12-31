"""Lee el resumen de empresa que sube el usuario y saca datos para el perfil.

El análisis es local (sin IA externa). Busca palabras de una lista de sectores
y códigos CPV escritos en el texto. El usuario revisa el resultado antes de usarlo.
"""

import io
import os
import re

from pypdf import PdfReader
from docx import Document

# Sector -> palabras que lo indican en el texto (en minúsculas, sin tildes).
SECTOR_KEYWORDS = {
    "limpieza": ["limpieza", "higiene", "desinfeccion", "mantenimiento de edificios"],
    "informatica": ["informatica", "software", "desarrollo", "ciberseguridad", "sistemas", "cloud"],
    "obras": ["obra", "construccion", "albanileria", "reforma", "rehabilitacion"],
    "consultoria": ["consultoria", "asesoramiento", "auditoria", "formacion"],
    "transporte": ["transporte", "logistica", "mensajeria", "reparto"],
    "jardineria": ["jardineria", "poda", "zonas verdes", "riego"],
    "seguridad": ["vigilancia", "seguridad privada", "control de acceso"],
    "suministros": ["suministro", "material", "equipamiento", "mobiliario"],
    "sanidad": ["sanitario", "salud", "hospital", "farmacia"],
}

# Código CPV (8 dígitos + dígito de control opcional) con su división de 2 dígitos.
CPV_RE = re.compile(r"\b(\d{8})(?:-\d)?\b")


def _norm(text: str) -> str:
    table = str.maketrans("áéíóúüñÁÉÍÓÚÜÑ", "aeiouunAEIOUUN")
    return text.translate(table).lower()


def extract_text(filename: str, data: bytes) -> str:
    """Devuelve el texto del archivo. Soporta .md, .txt, .pdf y .docx."""
    ext = os.path.splitext(filename)[1].lower()
    if ext in (".txt", ".md", ".markdown"):
        return data.decode("utf-8", errors="replace")
    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(data))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if ext == ".docx":
        doc = Document(io.BytesIO(data))
        return "\n".join(p.text for p in doc.paragraphs)
    raise ValueError("Formato no admitido. Use .md, .txt, .pdf o .docx.")


def analyze(text: str) -> dict:
    """Saca sectores, palabras clave y CPV del texto. Devuelve listas ordenadas."""
    norm = _norm(text)
    sectors = []
    keywords = []
    for sector, words in SECTOR_KEYWORDS.items():
        hits = [w for w in words if w in norm]
        if hits:
            sectors.append(sector)
            keywords.extend(hits)
    cpv = sorted({m.group(1) for m in CPV_RE.finditer(text)})
    return {
        "sectors": sectors,
        "positive_keywords": sorted(set(keywords)),
        "cpv_codes": cpv,
        "words": len(text.split()),
    }
