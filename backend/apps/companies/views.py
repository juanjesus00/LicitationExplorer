from django.contrib.auth import get_user_model
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from django.conf import settings
from django.utils import timezone
from rest_framework.parsers import FormParser, MultiPartParser

from apps.audit.services import audit

from .summary import extract_text
from .ai import PROVIDERS, default_base_url, normalize_provider, synthesize

from .models import Company, CompanyMembership, CompanyRole
from .permissions import can_edit_company, membership_for, user_company_ids
from .serializers import CompanySerializer, MembershipSerializer

ONBOARDING_STEPS = 7
User = get_user_model()


class InviteMemberSerializer(serializers.Serializer):
    email = serializers.EmailField()
    role = serializers.ChoiceField(choices=CompanyRole.choices)


class CompanyViewSet(mixins.ListModelMixin, mixins.CreateModelMixin,
                     mixins.RetrieveModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    serializer_class = CompanySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Company.objects.filter(id__in=user_company_ids(self.request.user)).order_by("id")

    def perform_create(self, serializer):
        company = serializer.save(created_by=self.request.user)
        CompanyMembership.objects.create(user=self.request.user, company=company,
                                         role=CompanyRole.COMPANY_ADMIN, status="active")
        audit(self.request.user, "company.created", company=company)

    def perform_update(self, serializer):
        if not can_edit_company(self.request.user, serializer.instance):
            raise PermissionDenied("Sin permiso para editar esta empresa.")
        serializer.save()

    @action(detail=True, methods=["get"], url_path="profile-completeness")
    def profile_completeness(self, request, pk=None):
        company = self.get_object()
        checks = {
            "Datos básicos": bool(company.tax_id and company.community and company.contact_email),
            "Actividad y CPV": bool(company.sectors and company.services and company.cpv_codes),
            "Territorio": bool(company.territories),
            "Capacidad y solvencia": bool(company.budget_min or company.budget_max or company.resources),
            "Preferencias": bool(company.preferred_contract_types),
            "Certificaciones": bool(company.certifications),
            "Base documental": company.documents.exists(),
        }
        done = sum(1 for v in checks.values() if v)
        return Response({
            "percent": round(done * 100 / len(checks)),
            "items": [{"label": k, "done": v} for k, v in checks.items()],
        })

    @action(detail=True, methods=["patch"], url_path=r"onboarding/step/(?P<step>[0-9]+)")
    def onboarding_step(self, request, pk=None, step=None):
        company = self.get_object()
        step_no = int(step)
        if not 1 <= step_no <= ONBOARDING_STEPS:
            return Response({"error": {"code": "invalid_step", "message": "Paso no válido.", "details": None}},
                            status=status.HTTP_400_BAD_REQUEST)
        if not can_edit_company(request.user, company):
            raise PermissionDenied("Sin permiso para editar esta empresa.")
        ser = CompanySerializer(company, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        company.onboarding_step = max(company.onboarding_step, min(step_no + 1, ONBOARDING_STEPS))
        company.save(update_fields=["onboarding_step"])
        return Response(CompanySerializer(company).data)

    @action(detail=True, methods=["post"], url_path="profile-summary",
            parser_classes=[MultiPartParser, FormParser])
    def profile_summary(self, request, pk=None):
        """Lee un archivo de empresa (.md, .txt, .pdf, .docx), lo sintetiza con IA (o modo demo)
        y guarda el contexto y los datos detectados en la base de datos del perfil."""
        company = self.get_object()
        if not can_edit_company(request.user, company):
            raise PermissionDenied("Sin permiso para editar esta empresa.")
        f = request.FILES.get("file")
        if f is None:
            return Response({"error": {"code": "no_file", "message": "Falta el archivo.", "details": None}},
                            status=status.HTTP_400_BAD_REQUEST)
        if f.size > settings.MAX_UPLOAD_MB * 1024 * 1024:
            return Response({"error": {"code": "too_big", "message": "El archivo es demasiado grande.",
                                       "details": None}}, status=status.HTTP_400_BAD_REQUEST)
        try:
            text = extract_text(f.name, f.read())
        except ValueError as exc:
            return Response({"error": {"code": "bad_format", "message": str(exc), "details": None}},
                            status=status.HTTP_400_BAD_REQUEST)
        except Exception:
            return Response({"error": {"code": "unreadable", "message": "No se pudo leer el archivo.",
                                       "details": None}}, status=status.HTTP_400_BAD_REQUEST)
        try:
            result = synthesize(text, company)
        except ValueError as exc:
            return Response({"error": {"code": "empty", "message": str(exc), "details": None}},
                            status=status.HTTP_400_BAD_REQUEST)

        def merge(old, add):
            values = list(old) if isinstance(old, list) else []
            for item in add:
                if item and item not in values:
                    values.append(item)
            return values

        company.profile_summary = result["summary"]
        company.ai_profile = {
            "summary": result["summary"],
            "sectors": result["sectors"],
            "positive_keywords": result["positive_keywords"],
            "cpv_codes": result["cpv_codes"],
            "provider": result["provider"],
            "source": f.name,
            "analyzed_at": timezone.now().isoformat(),
        }
        company.sectors = merge(company.sectors, result["sectors"])
        company.positive_keywords = merge(company.positive_keywords, result["positive_keywords"])
        company.cpv_codes = merge(company.cpv_codes, result["cpv_codes"])
        company.radar_needs_update = True
        company.save(update_fields=[
            "profile_summary", "ai_profile", "sectors", "positive_keywords", "cpv_codes",
            "radar_needs_update", "updated_at",
        ])
        audit(request.user, "company.profile_summary_uploaded", company=company, target=company.id)
        try:
            from apps.matching.services import recalculate
            recalculate(company)
        except Exception:
            pass
        return Response({
            "summary": result["summary"],
            "summary_text": result["summary"],
            "sectors": result["sectors"],
            "positive_keywords": result["positive_keywords"],
            "cpv_codes": result["cpv_codes"],
            "provider": result["provider"],
            "words": len(text.split()),
            "saved": True,
            "ai_profile": company.ai_profile,
        })

    @action(detail=True, methods=["get", "put", "patch"], url_path="ai-config")
    def ai_config(self, request, pk=None):
        """Configuración de IA propia del cliente (OpenAI, Google AI, Anthropic o MCP)."""
        company = self.get_object()
        if request.method == "GET":
            raw = company.ai_config if isinstance(company.ai_config, dict) else {}
            return Response({
                "provider": raw.get("provider") or "inherit",
                "base_url": raw.get("base_url") or "",
                "model": raw.get("model") or "",
                "has_api_key": bool(raw.get("api_key")),
                "mcp_url": request.build_absolute_uri("/api/v1/mcp/"),
                "default_base_urls": {p: default_base_url(p) for p in PROVIDERS},
                "global_provider": normalize_provider(settings.AI_PROVIDER or "mock"),
                "global_configured": bool(
                    normalize_provider(settings.AI_PROVIDER or "mock") in PROVIDERS
                    and settings.AI_API_KEY and settings.AI_MODEL
                ),
            })
        if not can_edit_company(request.user, company):
            raise PermissionDenied("Sin permiso para configurar la IA de esta empresa.")
        data = request.data if isinstance(request.data, dict) else {}
        provider = normalize_provider(str(data.get("provider", "inherit")) or "inherit")
        if provider not in ("inherit", "mock", "mcp") + PROVIDERS:
            return Response({"error": {"code": "bad_provider",
                                       "message": "Proveedor no válido. Use inherit, mock, openai, google, anthropic o mcp.",
                                       "details": None}}, status=status.HTTP_400_BAD_REQUEST)
        current = company.ai_config if isinstance(company.ai_config, dict) else {}
        cfg = {
            "provider": provider,
            "base_url": str(data.get("base_url") or "").strip(),
            "model": str(data.get("model") or "").strip(),
            # La clave no se devuelve nunca. Si no se envía, se conserva la guardada.
            "api_key": str(data.get("api_key")) if data.get("api_key") not in (None, "") else current.get("api_key", ""),
        }
        if data.get("clear_api_key"):
            cfg["api_key"] = ""
        company.ai_config = cfg
        company.save(update_fields=["ai_config", "updated_at"])
        audit(request.user, "company.ai_config_updated", company=company, target=company.id)
        return Response({
            "provider": cfg["provider"],
            "base_url": cfg["base_url"],
            "model": cfg["model"],
            "has_api_key": bool(cfg["api_key"]),
            "mcp_url": request.build_absolute_uri("/api/v1/mcp/"),
        })

    @action(detail=True, methods=["post"])
    def onboarding(self, request, pk=None):
        company = self.get_object()
        if not can_edit_company(request.user, company):
            raise PermissionDenied("Sin permiso para editar esta empresa.")
        company.onboarding_completed = True
        company.onboarding_step = ONBOARDING_STEPS
        company.radar_needs_update = True
        company.save(update_fields=["onboarding_completed", "onboarding_step", "radar_needs_update"])
        audit(request.user, "onboarding.completed", company=company)
        return Response(CompanySerializer(company).data)

    @action(detail=True, methods=["get", "post"])
    def members(self, request, pk=None):
        company = self.get_object()
        if request.method == "GET":
            qs = CompanyMembership.objects.filter(company=company).select_related("user")
            return Response(MembershipSerializer(qs, many=True).data)

        # Invitar: solo el administrador de la empresa.
        m = membership_for(request.user, company)
        if not (m and m.role == CompanyRole.COMPANY_ADMIN):
            raise PermissionDenied("Solo el administrador puede invitar miembros.")
        ser = InviteMemberSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = User.objects.filter(username=ser.validated_data["email"].lower().strip()).first()
        if user is None:
            return Response({"error": {"code": "user_not_found",
                                       "message": "No existe una cuenta con ese email.", "details": None}},
                            status=status.HTTP_404_NOT_FOUND)
        membership, created = CompanyMembership.objects.get_or_create(
            user=user, company=company,
            defaults={"role": ser.validated_data["role"], "status": CompanyMembership.Status.INVITED},
        )
        if not created:
            return Response({"error": {"code": "already_member",
                                       "message": "Este usuario ya tiene acceso o una invitación.",
                                       "details": None}}, status=status.HTTP_400_BAD_REQUEST)
        audit(request.user, "membership.invited", company=company, target=membership.id)
        return Response(MembershipSerializer(membership).data, status=status.HTTP_201_CREATED)


class AcceptInvitationView(APIView):
    """El usuario invitado acepta la invitación de una empresa."""

    permission_classes = [IsAuthenticated]

    def post(self, request, company_pk):
        from django.utils import timezone

        membership = CompanyMembership.objects.filter(
            user=request.user, company_id=company_pk, status=CompanyMembership.Status.INVITED
        ).first()
        if membership is None:
            return Response({"error": {"code": "not_found", "message": "Invitación no encontrada.",
                                       "details": None}}, status=status.HTTP_404_NOT_FOUND)
        membership.status = CompanyMembership.Status.ACTIVE
        membership.accepted_at = timezone.now()
        membership.save(update_fields=["status", "accepted_at", "updated_at"])
        audit(request.user, "membership.accepted", company=membership.company, target=membership.id)
        return Response(MembershipSerializer(membership).data)
