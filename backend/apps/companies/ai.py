"""Síntesis y redacción con IA.

Resuelve la configuración en este orden:
1. IA propia de la empresa (Company.ai_config): OpenAI, Google AI (Gemini), Anthropic o MCP.
2. Ajustes globales (AI_PROVIDER, AI_API_KEY, AI_MODEL, AI_BASE_URL).

Si no hay proveedor utilizable, se usa una síntesis local extractiva en modo demo.
En todos los casos se devuelve el resumen y los datos para el perfil.
"""
import json
import re
import urllib.error
import urllib.request

from django.conf import settings

from .summary import analyze

MAX_CONTEXT = 20000

DEFAULT_BASE_URLS = {
    "openai": "https://api.openai.com/v1",
    "google": "https://generativelanguage.googleapis.com/v1beta",
    "anthropic": "https://api.anthropic.com/v1",
}
PROVIDERS = ("openai", "google", "anthropic")


def default_base_url(provider: str) -> str:
    return DEFAULT_BASE_URLS.get(provider, DEFAULT_BASE_URLS["openai"])


def _clean(text: str) -> str:
    text = re.sub(r"[ \t]+", " ", text or "")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def resolve_config(company=None) -> dict:
    """Devuelve la configuración efectiva de IA para una empresa."""
    raw = company.ai_config if (company is not None and isinstance(company.ai_config, dict)) else {}
    provider = str(raw.get("provider") or "").strip().lower()
    if provider and provider != "inherit":
        cfg = {
            "provider": provider,
            "api_key": str(raw.get("api_key") or ""),
            "model": str(raw.get("model") or ""),
            "base_url": str(raw.get("base_url") or "").strip().rstrip("/"),
        }
    else:
        cfg = {
            "provider": (settings.AI_PROVIDER or "mock").strip().lower(),
            "api_key": settings.AI_API_KEY or "",
            "model": settings.AI_MODEL or "",
            "base_url": (settings.AI_BASE_URL or "").strip().rstrip("/"),
        }
    # MCP significa que la IA externa del cliente se conecta a nuestra plataforma;
    # no se usa para llamadas salientes.
    if cfg["provider"] in PROVIDERS and not cfg["base_url"]:
        cfg["base_url"] = default_base_url(cfg["provider"])
    cfg["enabled"] = (
        cfg["provider"] in PROVIDERS
        and bool(cfg["api_key"] and cfg["model"] and cfg["base_url"])
    )
    return cfg


def _post_json(url: str, payload: dict, headers: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _chat_openai(cfg: dict, system: str, user: str, max_tokens: int) -> str:
    payload = {
        "model": cfg["model"],
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.1,
        "max_tokens": max_tokens,
    }
    body = _post_json(
        f"{cfg['base_url']}/chat/completions",
        payload,
        {"Authorization": f"Bearer {cfg['api_key']}"},
    )
    return str(body["choices"][0]["message"]["content"] or "").strip()


def _chat_google(cfg: dict, system: str, user: str, max_tokens: int) -> str:
    payload = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": max_tokens},
    }
    body = _post_json(
        f"{cfg['base_url']}/models/{cfg['model']}:generateContent",
        payload,
        {"x-goog-api-key": cfg["api_key"]},
    )
    parts = body["candidates"][0]["content"]["parts"]
    return "".join(str(p.get("text") or "") for p in parts).strip()


def _chat_anthropic(cfg: dict, system: str, user: str, max_tokens: int) -> str:
    payload = {
        "model": cfg["model"],
        "max_tokens": max_tokens,
        "temperature": 0.1,
        "system": system,
        "messages": [{"role": "user", "content": user}],
    }
    body = _post_json(
        f"{cfg['base_url']}/messages",
        payload,
        {
            "x-api-key": cfg["api_key"],
            "anthropic-version": "2023-06-01",
        },
    )
    blocks = body.get("content") or []
    return "".join(str(b.get("text") or "") for b in blocks if b.get("type") == "text").strip()


def _chat(cfg: dict, system: str, user: str, max_tokens: int = 1200) -> str:
    if cfg["provider"] == "google":
        return _chat_google(cfg, system, user, max_tokens)
    if cfg["provider"] == "anthropic":
        return _chat_anthropic(cfg, system, user, max_tokens)
    return _chat_openai(cfg, system, user, max_tokens)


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


def _llm_synthesize(text: str, cfg: dict) -> dict:
    """Llama a la API del proveedor y devuelve el JSON sintetizado."""
    prompt = (
        "Eres un analista de licitaciones públicas en España. Lee este documento de empresa y "
        "devuelve SOLO un JSON válido con las claves: summary (resumen claro en español de máximo "
        "1200 caracteres con actividad, servicios, productos, territorios, certificaciones y "
        "capacidad), sectors (lista de sectores), positive_keywords (lista de palabras clave para "
        "buscar licitaciones), cpv_codes (lista de códigos CPV de 8 dígitos si aparecen). "
        "No inventes datos que no estén en el documento.\n\n"
        f"DOCUMENTO:\n{text[:MAX_CONTEXT]}"
    )
    content = _chat(cfg, "Responde únicamente con JSON válido.", prompt, max_tokens=1200)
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
        "provider": cfg["provider"],
    }


def synthesize(text: str, company=None) -> dict:
    """Devuelve {summary, sectors, positive_keywords, cpv_codes, provider}."""
    text = (text or "").strip()
    if not text:
        raise ValueError("El documento no contiene texto legible.")
    cfg = resolve_config(company)
    if cfg["enabled"]:
        try:
            return _llm_synthesize(text, cfg)
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError, json.JSONDecodeError, OSError):
            result = _local_synthesize(text)
            result["provider"] = "mock"
            return result
    return _local_synthesize(text)


def generate(system: str, user: str, company=None, max_tokens: int = 900) -> tuple:
    """Pide un texto a la IA configurada. Devuelve (texto o None, proveedor)."""
    cfg = resolve_config(company)
    if not cfg["enabled"]:
        return None, ("mcp" if cfg["provider"] == "mcp" else "mock")
    try:
        return _chat(cfg, system, user, max_tokens=max_tokens), cfg["provider"]
    except (urllib.error.URLError, TimeoutError, KeyError, ValueError, json.JSONDecodeError, OSError):
        return None, "mock"


def company_context(company) -> str:
    """Texto con el contexto guardado de la empresa para redactar documentos."""
    profile = company.ai_profile if isinstance(company.ai_profile, dict) else {}
    parts = []
    if profile.get("summary"):
        parts.append(str(profile["summary"]))
    if company.profile_summary:
        parts.append(company.profile_summary)
    if company.description:
        parts.append(f"Descripción: {company.description}")
    for label, field in (
        ("Sectores", "sectors"), ("Servicios", "services"), ("Productos", "products"),
        ("Palabras clave", "positive_keywords"), ("CPV", "cpv_codes"),
        ("Certificaciones", "certifications"), ("Experiencia", "experience"),
        ("Recursos", "resources"),
    ):
        value = getattr(company, field, None) or []
        if value:
            parts.append(f"{label}: {', '.join(str(v) for v in value)}")
    return _clean("\n".join(parts))[:MAX_CONTEXT]
