"""Síntesis de la información de empresa con IA.

Si hay proveedor y clave configurados (AI_PROVIDER, AI_API_KEY, AI_MODEL, AI_BASE_URL)
se usa una API compatible con OpenAI. Si no, se usa una síntesis local extractiva
marcada como modo demo. En ambos casos se devuelve un resumen y datos para el perfil.
"""
import json
import re
import urllib.error
import urllib.request

from django.conf import settings

from .summary import analyze

MAX_CONTEXT = 20000


def _clean(text: str) -> str:
    text = re.sub(r"[ \t]+", " ", text or "")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _local_synthesize(text: str) -> dict:
    """Síntesis local sin clave de IA: resumen extractivo y análisis de palabras."""
    clean = _clean(text)
    analyzed = analyze(clean)
    sentences = re.split(r"(?<=[.!?])\s+", clean)
    excerpt = " ".join(sentences[:12])[:4000]
    summary = (
        f"Contexto de empresa (resumen automático). "
        f"Actividad detectada: {', '.join(analyzed['sectors']) or 'no identificada'}. "
        f"Palabras clave: {', '.join(analyzed['positive_keywords']) or 'ninguna'}. "
        f"CPV: {', '.join(analyzed['cpv_codes']) or 'ninguno'}.\n\n{excerpt}"
    )
    return {
        "summary": summary[:MAX_CONTEXT],
        "sectors": analyzed["sectors"],
        "positive_keywords": analyzed["positive_keywords"],
        "cpv_codes": analyzed["cpv_codes"],
        "provider": "mock",
    }


def _llm_synthesize(text: str) -> dict:
    """Llama a una API compatible con OpenAI y devuelve el JSON sintetizado."""
    base = (getattr(settings, "AI_BASE_URL", "") or "https://api.openai.com/v1").rstrip("/")
    url = f"{base}/chat/completions"
    prompt = (
        "Eres un analista de licitaciones públicas en España. Lee este documento de empresa y "
        "devuelve SOLO un JSON válido con las claves: summary (resumen claro en español de máximo "
        "1200 caracteres con actividad, servicios, productos, territorios, certificaciones y "
        "capacidad), sectors (lista de sectores), positive_keywords (lista de palabras clave para "
        "buscar licitaciones), cpv_codes (lista de códigos CPV de 8 dígitos si aparecen). "
        "No inventes datos que no estén en el documento.\n\n"
        f"DOCUMENTO:\n{text[:MAX_CONTEXT]}"
    )
    payload = {
        "model": settings.AI_MODEL,
        "messages": [
            {"role": "system", "content": "Responde únicamente con JSON válido."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.1,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.AI_API_KEY}",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    content = body["choices"][0]["message"]["content"]
    content = content.strip()
    if content.startswith("```"):
        content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content, flags=re.S)
    data = json.loads(content)
    summary = _clean(str(data.get("summary") or ""))[:MAX_CONTEXT]
    if not summary:
        raise ValueError("La IA no devolvió resumen.")
    return {
        "summary": summary,
        "sectors": [str(x) for x in data.get("sectors") or [] if str(x).strip()],
        "positive_keywords": [str(x) for x in data.get("positive_keywords") or [] if str(x).strip()],
        "cpv_codes": [re.sub(r"\D", "", str(x))[:8] for x in data.get("cpv_codes") or [] if re.sub(r"\D", "", str(x))],
        "provider": settings.AI_PROVIDER,
    }


def synthesize(text: str) -> dict:
    """Devuelve {summary, sectors, positive_keywords, cpv_codes, provider}."""
    text = (text or "").strip()
    if not text:
        raise ValueError("El documento no contiene texto legible.")
    configured = (settings.AI_PROVIDER or "mock").lower() != "mock"
    if configured and settings.AI_API_KEY and settings.AI_MODEL:
        try:
            return _llm_synthesize(text)
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError, json.JSONDecodeError, OSError):
            result = _local_synthesize(text)
            result["provider"] = "mock"
            return result
    return _local_synthesize(text)
