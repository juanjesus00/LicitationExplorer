from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.companies.models import Company, CompanyMembership, CompanyRole
from apps.audit.services import audit

from .serializers import RegisterSerializer, UserSerializer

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
            company = Company.objects.create(name=d["company_name"], created_by=user)
            CompanyMembership.objects.create(
                user=user, company=company, role=CompanyRole.COMPANY_ADMIN, status="active"
            )
            audit(user, "user.registered", company=company)
        return Response(
            {"user": UserSerializer(user).data, "company_id": company.id, **tokens_for(user)},
            status=status.HTTP_201_CREATED,
        )


class MeView(APIView):
    permission_classes = [IsAuthenticated]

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
