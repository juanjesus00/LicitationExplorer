"""Documentación para presentarse a una licitación, redactada con IA.

Usa el PPT del análisis, el pliego y el contexto de la empresa (perfil y documentos
de empresa). Guía al usuario con una lista de documentos a preparar y borradores.
"""
import json
import re


def _local_draft(analysis):
    tender = analysis.tender
    company = analysis.company
    docs = [d for d in company.documents.all() if d.ai_usage_allowed]
    checklist = []
    for req in tender.requirements.all()[:30]:
        checklist.append(f"Preparar evidencia para el requisito: {req.text}")
    for crit in tender.criteria.all()[:20]:
        checklist.append(f"Aportar documento para el criterio: {crit.name}")
    if not checklist:
        checklist.append("Revise el pliego y prepare la documentación administrativa y técnica.")
    checklist.append("Firme y prepare la oferta en el portal oficial antes del plazo.")

    documents = [
        {
            "title": "Carta de presentación",
            "content": (
                f"{company.name} presenta su candidatura a la licitación «{tender.title}». "
                "Se incluyen los documentos administrativos y técnicos solicitados en el pliego."
            ),
        },
        {
            "title": "Declaración de cumplimiento de requisitos",
            "content": "\n".join(f"- {line}" for line in checklist),
        },
    ]
    return {"checklist": checklist, "documents": documents, "provider": "mock"}


def generate_submission(analysis):
    """Redacta la documentación para presentarse. Devuelve el dict guardado en submission."""
    from apps.companies.ai import company_context, generate

    from .views import ppt_text_for

    tender = analysis.tender
    company = analysis.company
    ppt_text = ppt_text_for(analysis)
    if not ppt_text:
        return None
    context = company_context(company)
    requirements = "\n".join(f"- {r.text}" for r in tender.requirements.all()[:30])
    criteria = "\n".join(f"- {c.name} ({c.max_points} puntos)" for c in tender.criteria.all()[:20])
    checklist = "\n".join(f"- {it.get_coverage_display()}: {it.notes or (it.evidence.title if it.evidence else '')}"
                          for it in analysis.items.select_related("evidence")[:30])
    system = (
        "Eres un técnico de licitaciones públicas en España. Ayudas a la empresa a preparar la "
        "documentación para presentarse a una licitación. Escribe en español claro. No inventes "
        "datos de la empresa que no estén en el contexto; si falta un dato, indícalo como pendiente. "
        "Responde SOLO con JSON válido."
    )
    user = (
        "Genera la documentación para presentarse a esta licitación. Devuelve un JSON con las claves:\n"
        "- checklist: lista de frases cortas con los documentos y acciones necesarios para presentarse.\n"
        "- documents: lista de objetos {title, content} con borradores listos para revisar "
        "(carta de presentación, declaración responsable, resumen de cumplimiento, etc.).\n\n"
        f"LICITACIÓN: {tender.title}\n{tender.description or ''}\n"
        f"REQUISITOS:\n{requirements or 'No constan.'}\n"
        f"CRITERIOS:\n{criteria or 'No constan.'}\n"
        f"MATRIZ:\n{checklist or 'Sin matriz.'}\n\n"
        f"PPT:\n{ppt_text[:10000]}\n\n"
        f"CONTEXTO DE LA EMPRESA Y SUS DOCUMENTOS:\n{context or 'Sin información de empresa.'}"
    )
    text, provider = generate(system, user, company, max_tokens=3000)
    if not text:
        return None
    clean = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.S)
    try:
        raw = json.loads(clean)
    except (ValueError, TypeError):
        raw = {"documents": [{"title": "Documentación para presentarse", "content": text.strip()}]}
    items = []
    for d in raw.get("documents") or []:
        if isinstance(d, dict) and d.get("title"):
            items.append({"title": str(d["title"])[:200], "content": str(d.get("content") or "")})
    check = [str(c).strip() for c in (raw.get("checklist") or []) if str(c).strip()]
    if not items and not check:
        return None
    return {"provider": provider, "checklist": check, "documents": items}
