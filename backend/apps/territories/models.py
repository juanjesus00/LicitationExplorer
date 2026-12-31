from django.db import models


class AutonomousCommunity(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Province(models.Model):
    community = models.ForeignKey(AutonomousCommunity, on_delete=models.CASCADE, related_name="provinces")
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["community", "slug"], name="uniq_province_slug")]

    def __str__(self):
        return self.name


class Island(models.Model):
    """Isla. En Canarias cada isla tiene un cabildo insular."""

    province = models.ForeignKey(Province, on_delete=models.CASCADE, related_name="islands")
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["province", "slug"], name="uniq_island_slug")]

    def __str__(self):
        return self.name


class Municipality(models.Model):
    province = models.ForeignKey(Province, on_delete=models.CASCADE, related_name="municipalities")
    island = models.ForeignKey(Island, null=True, blank=True, on_delete=models.SET_NULL, related_name="municipalities")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140)
    ine_code = models.CharField(max_length=10, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        indexes = [models.Index(fields=["province", "island"])]
        constraints = [models.UniqueConstraint(fields=["province", "slug"], name="uniq_municipality_slug")]

    def __str__(self):
        return self.name


class ContractingAuthority(models.Model):
    """Órgano de contratación. Un cabildo no es un ayuntamiento."""

    class Type(models.TextChoices):
        MUNICIPALITY = "ayuntamiento", "Ayuntamiento"
        CABILDO = "cabildo", "Cabildo insular"
        DIPUTACION = "diputacion", "Diputación"
        AUTONOMOUS = "comunidad", "Comunidad autónoma"
        PUBLIC_COMPANY = "empresa_publica", "Empresa pública"
        OTHER = "otro", "Otro"

    name = models.CharField(max_length=255)
    type = models.CharField(max_length=30, choices=Type.choices)
    community = models.ForeignKey(AutonomousCommunity, null=True, blank=True, on_delete=models.SET_NULL)
    province = models.ForeignKey(Province, null=True, blank=True, on_delete=models.SET_NULL)
    island = models.ForeignKey(Island, null=True, blank=True, on_delete=models.SET_NULL)
    municipality = models.ForeignKey(Municipality, null=True, blank=True, on_delete=models.SET_NULL)
    tax_id = models.CharField("NIF", max_length=20, blank=True)
    website = models.URLField(max_length=1000, blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=30, blank=True)
    contracting_profile_url = models.URLField(max_length=1000, blank=True)
    external_id = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        indexes = [models.Index(fields=["community", "province", "municipality"])]

    def __str__(self):
        return self.name


class AuthorityAlias(models.Model):
    authority = models.ForeignKey(ContractingAuthority, on_delete=models.CASCADE, related_name="aliases")
    alias = models.CharField(max_length=255)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["authority", "alias"], name="uniq_authority_alias")]

    def __str__(self):
        return self.alias
