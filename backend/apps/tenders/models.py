from django.db import models

from apps.territories.models import ContractingAuthority, AutonomousCommunity, Province, Island, Municipality


class Source(models.TextChoices):
    SEED = "seed", "Datos demo"
    CSV = "csv", "Importación CSV"
    JSON = "json", "Importación JSON"
    PLACSP = "placsp", "PLACSP (datos abiertos)"
    REGIONAL = "regional", "Plataforma autonómica"
    MANUAL = "manual", "Alta manual"


class Tender(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "En plazo"
        CLOSING = "closing", "Próxima a cerrar"
        AWARDED = "awarded", "Adjudicada"
        UNAWARDED = "unawarded", "Desierta"
        CLOSED = "closed", "Cerrada"

    class TaxType(models.TextChoices):
        IVA = "iva", "IVA"
        IGIC = "igic", "IGIC"
        OTHER = "other", "Otro"
        UNKNOWN = "unknown", "No consta"

    class ContractType(models.TextChoices):
        SERVICES = "services", "Servicios"
        SUPPLIES = "supplies", "Suministros"
        WORKS = "works", "Obras"
        CONCESSION = "concession", "Concesión"
        OTHER = "other", "Otro"

    source = models.CharField(max_length=20, choices=Source.choices, default=Source.SEED)
    external_id = models.CharField(max_length=150)
    file_number = models.CharField("expediente", max_length=120)
    title = models.CharField(max_length=500)
    description = models.TextField(blank=True)
    authority = models.ForeignKey(ContractingAuthority, on_delete=models.PROTECT, related_name="tenders")
    contract_type = models.CharField(max_length=20, choices=ContractType.choices, default=ContractType.SERVICES)
    procedure = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    status_detail = models.CharField("estado oficial", max_length=80, blank=True)
    cpv_main = models.CharField(max_length=20, blank=True)
    cpv_secondary = models.JSONField(default=list, blank=True)
    budget_without_tax = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    budget_with_tax = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    tax_type = models.CharField(max_length=10, choices=TaxType.choices, default=TaxType.UNKNOWN)
    estimated_value = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="EUR")
    published_at = models.DateTimeField(null=True, blank=True)
    notice_date = models.DateField(null=True, blank=True)
    submission_deadline = models.DateTimeField(null=True, blank=True)
    opening_date = models.DateTimeField(null=True, blank=True)
    duration_months = models.PositiveIntegerField(null=True, blank=True)
    extensions = models.CharField(max_length=120, blank=True)
    execution_place = models.CharField(max_length=255, blank=True)
    community = models.ForeignKey(AutonomousCommunity, null=True, blank=True, on_delete=models.SET_NULL)
    province = models.ForeignKey(Province, null=True, blank=True, on_delete=models.SET_NULL)
    island = models.ForeignKey(Island, null=True, blank=True, on_delete=models.SET_NULL)
    municipality = models.ForeignKey(Municipality, null=True, blank=True, on_delete=models.SET_NULL)
    official_url = models.URLField(max_length=1000, blank=True)
    last_synced_at = models.DateTimeField(null=True, blank=True)
    content_hash = models.CharField(max_length=64, blank=True)
    raw_payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["submission_deadline"]
        constraints = [
            models.UniqueConstraint(fields=["source", "external_id"], name="uniq_tender_source_external"),
        ]
        indexes = [
            models.Index(fields=["status", "submission_deadline"], name="tnd_status_deadline_idx"),
            models.Index(fields=["authority", "status"], name="tnd_authority_status_idx"),
            models.Index(fields=["community", "province", "municipality"], name="tnd_territory_idx"),
            models.Index(fields=["contract_type", "status"], name="tnd_type_status_idx"),
            models.Index(fields=["budget_without_tax"], name="tnd_budget_idx"),
            models.Index(fields=["published_at"], name="tnd_published_idx"),
            models.Index(fields=["cpv_main"], name="tnd_cpv_idx"),
        ]

    def __str__(self):
        return self.title


class TenderLot(models.Model):
    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name="lots")
    number = models.PositiveIntegerField(default=1)
    title = models.CharField(max_length=300)
    budget_without_tax = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    cpv_main = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=20, default="open")

    class Meta:
        ordering = ["number"]


class TenderDocument(models.Model):
    class DocType(models.TextChoices):
        PPT = "ppt", "Pliego de prescripciones técnicas"
        PCAP = "pcap", "Pliego de cláusulas administrativas"
        NOTICE = "notice", "Anuncio"
        ANNEX = "annex", "Anexo"
        CLARIFICATION = "clarification", "Aclaración"
        MINUTES = "minutes", "Acta"
        AWARD = "award", "Adjudicación"
        OTHER = "other", "Otro"

    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name="documents")
    doc_type = models.CharField(max_length=20, choices=DocType.choices, default=DocType.OTHER)
    title = models.CharField(max_length=300)
    file = models.FileField(upload_to="tender_docs/%Y/%m/", blank=True)
    official_url = models.URLField(max_length=1000, blank=True)
    extracted_text = models.TextField(blank=True)
    extraction_status = models.CharField(max_length=20, default="pending")
    pages = models.PositiveIntegerField(null=True, blank=True)
    content_hash = models.CharField(max_length=64, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["doc_type", "title"]


class TenderCriterion(models.Model):
    class Kind(models.TextChoices):
        AUTOMATIC = "automatic", "Automático"
        SUBJECTIVE = "subjective", "Juicio de valor"

    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name="criteria")
    name = models.CharField(max_length=300)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.AUTOMATIC)
    max_points = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    description = models.TextField(blank=True)
    formula = models.CharField(max_length=500, blank=True)
    source_document = models.ForeignKey(TenderDocument, null=True, blank=True, on_delete=models.SET_NULL)
    source_reference = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["-max_points"]


class TenderRequirement(models.Model):
    class Category(models.TextChoices):
        SOLVENCY = "solvency", "Solvencia"
        CERTIFICATION = "certification", "Certificación"
        STAFF = "staff", "Personal y medios"
        ADMIN_DOC = "admin_doc", "Documentación administrativa"
        GUARANTEE = "guarantee", "Garantía"
        SPECIAL = "special", "Condición especial"
        OTHER = "other", "Otro"

    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name="requirements")
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    text = models.TextField()
    mandatory = models.BooleanField(default=True)
    source_document = models.ForeignKey(TenderDocument, null=True, blank=True, on_delete=models.SET_NULL)
    source_reference = models.CharField(max_length=120, blank=True, help_text="Página o fragmento")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["category", "id"]


class TenderEvent(models.Model):
    class Kind(models.TextChoices):
        PUBLISHED = "published", "Publicación"
        MODIFIED = "modified", "Modificación"
        CLARIFICATION = "clarification", "Aclaración"
        EXTENDED = "extended", "Ampliación de plazo"
        SUSPENDED = "suspended", "Suspensión"
        AWARDED = "awarded", "Adjudicación"
        UNAWARDED = "unawarded", "Desierta"
        FORMALIZED = "formalized", "Formalización"

    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name="events")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    description = models.CharField(max_length=500, blank=True)
    occurred_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-occurred_at"]


class TenderAward(models.Model):
    tender = models.OneToOneField(Tender, on_delete=models.CASCADE, related_name="award")
    winner = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    award_date = models.DateField(null=True, blank=True)
    formalization_date = models.DateField(null=True, blank=True)
    discount_percent = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    bidders_count = models.PositiveIntegerField(null=True, blank=True)


class TenderSourceRecord(models.Model):
    """Registro de origen para trazabilidad de la ingestión."""

    source = models.CharField(max_length=20, choices=Source.choices)
    external_id = models.CharField(max_length=150)
    payload_ref = models.CharField(max_length=500, blank=True)
    raw_payload = models.JSONField(default=dict, blank=True)
    ingested_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, default="ok")
    error = models.TextField(blank=True)

    class Meta:
        ordering = ["-ingested_at"]
        indexes = [models.Index(fields=["source", "external_id"])]


class CompanyTenderState(models.Model):
    """Estado de una licitación para una empresa: guardada, descartada, pipeline y feedback."""

    class Pipeline(models.TextChoices):
        NONE = "none", "Sin pipeline"
        STUDYING = "studying", "En estudio"
        PREPARING = "preparing", "Preparando oferta"
        SUBMITTED = "submitted", "Presentada"
        DISCARDED = "discarded", "Descartada"

    class Feedback(models.TextChoices):
        RELEVANT = "relevant", "Relevante"
        NOT_RELEVANT = "not_relevant", "No relevante"
        NOT_INTERESTED = "not_interested", "No me interesa"

    company = models.ForeignKey("companies.Company", on_delete=models.CASCADE, related_name="tender_states")
    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name="company_states")
    saved = models.BooleanField(default=False)
    discarded = models.BooleanField(default=False)
    pipeline = models.CharField(max_length=20, choices=Pipeline.choices, default=Pipeline.NONE)
    feedback = models.CharField(max_length=20, choices=Feedback.choices, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["company", "tender"], name="uniq_company_tender_state")]
        indexes = [models.Index(fields=["company", "saved"]), models.Index(fields=["company", "discarded"])]
