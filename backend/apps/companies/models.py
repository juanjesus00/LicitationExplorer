from django.conf import settings
from django.db import models


class CompanyRole(models.TextChoices):
    COMPANY_ADMIN = "company_admin", "Administrador de empresa"
    COMMERCIAL = "commercial", "Comercial"
    TECHNICAL = "technical", "Técnico"
    READ_ONLY = "read_only", "Lectura"


class Company(models.Model):
    """Empresa (tenant). Todos los datos privados cuelgan de una empresa.

    account_type distingue entre cuenta de empresa y cuenta de persona física.
    """

    class AccountType(models.TextChoices):
        COMPANY = "company", "Empresa"
        INDIVIDUAL = "individual", "Persona física"

    name = models.CharField(max_length=200)
    account_type = models.CharField(max_length=20, choices=AccountType.choices, default=AccountType.COMPANY)
    legal_name = models.CharField(max_length=200, blank=True)
    tax_id = models.CharField("CIF/NIF", max_length=20, blank=True)
    website = models.URLField(blank=True)
    contact_email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    address = models.CharField(max_length=255, blank=True)
    community = models.CharField("comunidad autónoma", max_length=80, blank=True)
    province = models.CharField(max_length=80, blank=True)
    island = models.CharField(max_length=80, blank=True)
    municipality = models.CharField(max_length=120, blank=True)
    founded_year = models.PositiveSmallIntegerField(null=True, blank=True)
    employees = models.PositiveIntegerField(null=True, blank=True)
    annual_revenue_range = models.CharField(max_length=80, blank=True)
    description = models.TextField(blank=True)
    profile_summary = models.TextField(blank=True, help_text="Resumen subido por el usuario para el radar.")
    ai_profile = models.JSONField(default=dict, blank=True,
                                  help_text="JSON sintetizado por la IA con el contexto de la empresa.")
    ai_config = models.JSONField(default=dict, blank=True,
                                 help_text="Configuración de IA propia del cliente (API compatible con OpenAI o MCP).")

    # Actividad
    sectors = models.JSONField(default=list, blank=True)
    services = models.JSONField(default=list, blank=True)
    products = models.JSONField(default=list, blank=True)
    positive_keywords = models.JSONField(default=list, blank=True)
    negative_keywords = models.JSONField(default=list, blank=True)
    cpv_codes = models.JSONField(default=list, blank=True)

    # Territorio
    territories = models.JSONField(default=list, blank=True, help_text="Lista de {scope, value, priority}")
    max_travel_km = models.PositiveIntegerField(null=True, blank=True)
    excluded_authorities = models.JSONField(default=list, blank=True)

    # Capacidad
    budget_min = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    budget_max = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    certifications = models.JSONField(default=list, blank=True)
    resources = models.JSONField(default=list, blank=True)
    experience = models.JSONField(default=list, blank=True)

    # Preferencias y radar
    preferred_contract_types = models.JSONField(default=list, blank=True)
    min_days_to_prepare = models.PositiveIntegerField(default=7)
    alert_frequency = models.CharField(max_length=20, default="daily")
    weights = models.JSONField(default=dict, blank=True)
    onboarding_step = models.PositiveSmallIntegerField(default=1)
    onboarding_completed = models.BooleanField(default=False)
    radar_needs_update = models.BooleanField(default=True)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class CompanyMembership(models.Model):
    class Status(models.TextChoices):
        INVITED = "invited", "Invitado"
        ACTIVE = "active", "Activo"
        SUSPENDED = "suspended", "Suspendido"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships")
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField(max_length=30, choices=CompanyRole.choices, default=CompanyRole.READ_ONLY)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    invited_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "company"], name="uniq_membership_user_company")]


class CompanyDocument(models.Model):
    """Documento de la base de conocimiento de empresa. Privado por empresa."""

    class DocType(models.TextChoices):
        CORPORATE = "corporate", "Presentación corporativa"
        CATALOG = "catalog", "Catálogo"
        DATASHEET = "datasheet", "Ficha técnica"
        CERTIFICATE = "certificate", "Certificación"
        CV = "cv", "CV del equipo"
        ORG_CHART = "org_chart", "Organigrama"
        MACHINERY = "machinery", "Maquinaria"
        QUALITY = "quality", "Protocolo de calidad/seguridad/medio ambiente"
        REFERENCE = "reference", "Experiencia y referencias"
        PREVIOUS_MEMORY = "previous_memory", "Memoria técnica anterior"
        TEMPLATE = "template", "Plantilla corporativa"
        LOGO = "logo", "Logotipo"

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="documents")
    file = models.FileField(upload_to="company_docs/%Y/%m/")
    name = models.CharField(max_length=200)
    doc_type = models.CharField(max_length=30, choices=DocType.choices)
    description = models.TextField(blank=True)
    valid_until = models.DateField(null=True, blank=True)
    version = models.PositiveIntegerField(default=1)
    tags = models.JSONField(default=list, blank=True)
    ai_usage_allowed = models.BooleanField(default=True)
    extraction_status = models.CharField(max_length=20, default="pending")
    extracted_text = models.TextField(blank=True)
    ai_review = models.JSONField(default=dict, blank=True,
                                 help_text="Revisión breve con IA: {valid, reason, useful_for, provider, reviewed_at}.")
    ai_reviewed_at = models.DateTimeField(null=True, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["company", "doc_type"])]
