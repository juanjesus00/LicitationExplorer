import re

from .models import MemorySection, MemoryVersion, TechnicalMemory

CLAIM_PATTERN = re.compile(r"[^.\n]*\b(\d[\d.,]*|\d{4}|certificad[oa]s?|ISO\s?\d+)[^.\n]*\.?", re.IGNORECASE)


def ensure_memory(analysis):
    """Crea la memoria y una sección por criterio, si no existen."""
    memory, _ = TechnicalMemory.objects.get_or_create(analysis=analysis,
                                                      defaults={"title": f"Memoria: {analysis.tender.title}"[:300]})
    if not memory.sections.exists():
        for pos, crit in enumerate(analysis.tender.criteria.all(), start=1):
            MemorySection.objects.create(memory=memory, criterion=crit, title=crit.name[:300], position=pos)
    return memory


def claims_to_check(text):
    """Frases con cifras, años o certificaciones. Se deben comprobar con documentos."""
    return [m.group(0).strip() for m in CLAIM_PATTERN.finditer(text or "") if m.group(0).strip()]


def check_claims(section, company):
    """Marca las afirmaciones que no aparecen en los nombres o etiquetas de documentos de la empresa."""
    docs = company.documents.all()
    known = " ".join([d.name.lower() + " " + " ".join(d.tags or []).lower() for d in docs])
    unverified = []
    for claim in claims_to_check(section.content):
        words = [w for w in re.findall(r"\w+", claim.lower()) if len(w) > 3]
        if not any(w in known for w in words):
            unverified.append(claim)
    section.unverified_claims = unverified
    section.save(update_fields=["unverified_claims"])
    return unverified


def save_content(section, content, user):
    """Guarda el texto. Si cambia, crea una versión con el texto anterior."""
    if content != section.content:
        if section.content:
            MemoryVersion.objects.create(section=section, content=section.content, created_by=user)
        section.content = content
        section.save(update_fields=["content"])
    return section
