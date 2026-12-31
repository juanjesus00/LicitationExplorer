"""Servidor MCP mínimo (JSON-RPC 2.0 sobre HTTP).

Permite que una IA externa del cliente (Claude, agentes, etc.) consulte el contexto
de la empresa y las licitaciones recomendadas. Autenticación: JWT en Authorization y
cabecera X-Company-Id (o argumento company_id en la herramienta).
"""
import json

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.companies.models import Company
from apps.companies.permissions import user_company_ids
from apps.matching.models import TenderMatch
from apps.matching.serializers import TenderMatchSerializer
from apps.matching.services import RADAR_STATUSES, REAL_SOURCES

PROTOCOL_VERSION = "2024-11-05"

TOOLS = [
    {
        "name": "get_company_profile",
        "description": "Devuelve el perfil de la empresa, el resumen y el JSON de palabras clave sintetizado por la IA.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "list_recommended_tenders",
        "description": "Lista las licitaciones recomendadas para la empresa, ordenadas por encaje.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10},
                "min_fit": {"type": "integer", "minimum": 0, "maximum": 100},
            },
        },
    },
]


def _company(request, data=None):
    raw = request.headers.get("X-Company-Id") or (data or {}).get("company_id")
    if not raw or str(raw).isdigit() is False:
        return None
    cid = int(raw)
    if cid not in set(user_company_ids(request.user)):
        return None
    return Company.objects.filter(pk=cid).first()


class McpView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        body = request.data if isinstance(request.data, dict) else {}
        method = body.get("method")
        rid = body.get("id")

        def ok(result):
            return Response({"jsonrpc": "2.0", "id": rid, "result": result})

        if method == "initialize":
            return ok({
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "licitaradar", "version": "1.0.0"},
            })
        if method in ("notifications/initialized", "ping"):
            return Response({"jsonrpc": "2.0", "id": rid, "result": {}})
        if method == "tools/list":
            return ok({"tools": TOOLS})
        if method == "tools/call":
            params = body.get("params") or {}
            name = params.get("name")
            args = params.get("arguments") or {}
            company = _company(request, args)
            if company is None:
                return Response({"jsonrpc": "2.0", "id": rid,
                                 "error": {"code": -32001, "message": "Empresa no indicada o sin acceso."}})
            if name == "get_company_profile":
                data = {
                    "name": company.name,
                    "description": company.description,
                    "profile_summary": company.profile_summary,
                    "ai_profile": company.ai_profile,
                    "sectors": company.sectors,
                    "services": company.services,
                    "products": company.products,
                    "positive_keywords": company.positive_keywords,
                    "cpv_codes": company.cpv_codes,
                    "certifications": company.certifications,
                    "territories": company.territories,
                }
                return ok({"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}]})
            if name == "list_recommended_tenders":
                try:
                    limit = max(1, min(50, int(args.get("limit") or 10)))
                except (TypeError, ValueError):
                    limit = 10
                matches = (TenderMatch.objects.filter(
                    company=company, tender__status__in=RADAR_STATUSES, tender__source__in=REAL_SOURCES)
                    .select_related("tender", "tender__authority").order_by("-total", "id"))
                if args.get("min_fit") is not None:
                    matches = matches.filter(total__gte=int(args["min_fit"]))
                data = TenderMatchSerializer(matches[:limit], many=True).data
                return ok({"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}]})
            return Response({"jsonrpc": "2.0", "id": rid,
                             "error": {"code": -32602, "message": f"Herramienta desconocida: {name}"}})
        return Response({"jsonrpc": "2.0", "id": rid,
                         "error": {"code": -32601, "message": "Método no encontrado."}})
