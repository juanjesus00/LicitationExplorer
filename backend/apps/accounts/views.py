from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.companies.models import Company, CompanyMembership, CompanyRole
from apps.audit.services import audit

from .serializers import (
    LogoutSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    UserSerializer,
)

User = get_user_model()


def tokens_for(user):
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "register"

    def post(self, request):
        ser = RegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        with transaction.atomic():
            user = User.objects.create_user(
                username=d["email"], email=d["email"], password=d["password"], first_name=d["name"]
            )
            account_type = d.get("account_type", "company")
            company = Company.objects.create(
                name=d["company_name"],
                account_type=account_type,
                created_by=user,
                community=d.get("community") or "",
                province=d.get("province") or "",
                sectors=d.get("sectors") or [],
            )
            if account_type == "individual":
                # La persona física solo consulta licitaciones: no tiene asistente de empresa.
                company.onboarding_completed = True
                company.onboarding_step = 7
                company.save(update_fields=["onboarding_completed", "onboarding_step"])
            CompanyMembership.objects.create(
                user=user, company=company, role=CompanyRole.COMPANY_ADMIN, status="active"
            )
            audit(user, "user.registered", company=company)
        return Response(
            {
                "user": UserSerializer(user).data,
                "company_id": company.id,
                "account_type": company.account_type,
                **tokens_for(user),
            },
            status=status.HTTP_201_CREATED,
        )


class LogoutView(APIView):
    """Invalida el refresh token (lista negra de simplejwt)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = LogoutSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            RefreshToken(ser.validated_data["refresh"]).blacklist()
        except TokenError:
            raise ValidationError({"refresh": ["Token no válido o ya caducado."]})
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordResetRequestView(APIView):
    """Siempre responde igual para no revelar qué emails existen."""

    permission_classes = [AllowAny]
    throttle_scope = "register"

    def post(self, request):
        ser = PasswordResetRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = User.objects.filter(username=ser.validated_data["email"].lower().strip(), is_active=True).first()
        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            link = f"{settings.FRONTEND_URL}/recuperar-contrasena?uid={uid}&token={token}"
            send_mail(
                "Recuperar contraseña - LicitaRadar",
                f"Abra este enlace para crear una nueva contraseña:\n{link}",
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
            )
        return Response({"detail": "Si el email existe, recibirá un enlace."})


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "login"

    def post(self, request):
        ser = PasswordResetConfirmSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        try:
            user = User.objects.get(pk=force_str(urlsafe_base64_decode(d["uid"])))
        except (User.DoesNotExist, ValueError, TypeError, OverflowError):
            user = None
        if user is None or not default_token_generator.check_token(user, d["token"]):
            raise ValidationError({"token": ["El enlace no es válido o ha caducado."]})
        try:
            validate_password(d["password"], user)
        except DjangoValidationError as exc:
            raise ValidationError({"password": list(exc.messages)})
        user.set_password(d["password"])
        user.save(update_fields=["password"])
        audit(user, "user.password_reset")
        return Response({"detail": "Contraseña actualizada."})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        """Edita el nombre del usuario."""
        ser = UserSerializer(request.user, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)

    def get(self, request):
        memberships = CompanyMembership.objects.filter(user=request.user, status="active").select_related("company")
        return Response(
            {
                "user": UserSerializer(request.user).data,
                "companies": [
                    {"id": m.company_id, "name": m.company.name, "role": m.role} for m in memberships
                ],
            }
        )
