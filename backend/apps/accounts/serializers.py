from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    """Alta de cuenta. Puede ser de empresa o de persona física.

    La persona física usa su nombre como nombre de cuenta y no necesita empresa.
    Los campos opcionales (community, province, sectors) se guardan en el perfil
    para que el usuario no tenga que escribirlos después.
    """
    ACCOUNT_TYPES = ("company", "individual")

    name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=10)
    account_type = serializers.ChoiceField(choices=ACCOUNT_TYPES, default="company")
    company_name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    community = serializers.CharField(max_length=80, required=False, allow_blank=True)
    province = serializers.CharField(max_length=80, required=False, allow_blank=True)
    sectors = serializers.ListField(child=serializers.CharField(max_length=80), required=False)
    accept_terms = serializers.BooleanField()

    def validate_email(self, value):
        email = value.lower().strip()
        if User.objects.filter(username=email).exists():
            raise serializers.ValidationError("Ya existe una cuenta con este email.")
        return email

    def validate_accept_terms(self, value):
        if not value:
            raise serializers.ValidationError("Debe aceptar los términos y la política de privacidad.")
        return value

    def validate(self, attrs):
        if attrs.get("account_type", "company") == "company" and not (attrs.get("company_name") or "").strip():
            raise serializers.ValidationError({"company_name": "Escriba el nombre de la empresa."})
        if not attrs.get("company_name", "").strip():
            attrs["company_name"] = attrs["name"].strip()
        user = User(username=attrs["email"], email=attrs["email"], first_name=attrs["name"])
        validate_password(attrs["password"], user)
        return attrs


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(write_only=True, min_length=10)


class UserSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="first_name")

    class Meta:
        model = User
        fields = ("id", "name", "email")
