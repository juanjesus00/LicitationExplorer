import random
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.companies.models import Company, CompanyMembership, CompanyRole
from apps.territories.models import (
    AutonomousCommunity, ContractingAuthority, Island, Municipality, Province,
)
from apps.tenders.models import Source, Tender

User = get_user_model()

# Territorio demo: comunidades reales; Canarias con provincias e islas reales.
COMMUNITIES = {
    "Canarias": {
        "provinces": {
            "Las Palmas": ["Gran Canaria", "Lanzarote", "Fuerteventura"],
            "Santa Cruz de Tenerife": ["Tenerife", "La Palma", "La Gomera", "El Hierro"],
        },
    },
    "Madrid": {"provinces": {"Madrid": []}},
    "Andalucía": {"provinces": {"Sevilla": [], "Málaga": []}},
    "Cataluña": {"provinces": {"Barcelona": []}},
}

MUNICIPALITIES = {
    "Gran Canaria": ["Las Palmas de Gran Canaria", "Telde", "Santa Lucía de Tirajana"],
    "Lanzarote": ["Arrecife", "Tías"],
    "Tenerife": ["Santa Cruz de Tenerife", "San Cristóbal de La Laguna", "Adeje"],
    "La Palma": ["Santa Cruz de La Palma"],
    "Madrid": ["Madrid"],
    "Sevilla": ["Sevilla"],
    "Málaga": ["Málaga"],
    "Barcelona": ["Barcelona"],
}

SECTORS = [
    ("Zonas verdes y riego", "90730000-0", "services"),
    ("Limpieza viaria", "90610000-6", "services"),
    ("Alumbrado público", "31527260-5", "works"),
    ("Tecnología y telegestión", "72000000-5", "services"),
    ("Mantenimiento de edificios", "50700000-2", "services"),
    ("Suministro de material", "39000000-0", "supplies"),
    ("Servicios sociales", "85300000-2", "services"),
]

STATUSES = ["open", "closing", "awarded", "unawarded", "closed"]


class Command(BaseCommand):
    help = "Carga datos demo (solo en desarrollo)."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo solo se ejecuta con DJANGO_DEBUG=true (desarrollo).")
        random.seed(2026)
        with transaction.atomic():
            self.load_territories()
            self.load_authorities()
            self.load_tenders()
            self.load_demo_company()
        self.stdout.write(self.style.SUCCESS(f"Demo cargada: {Tender.objects.count()} licitaciones."))

    def load_territories(self):
        self.communities, self.provinces, self.islands, self.munis = {}, {}, {}, {}
        for cname, cdata in COMMUNITIES.items():
            community, _ = AutonomousCommunity.objects.get_or_create(
                name=cname, defaults={"slug": slugify(cname)})
            self.communities[cname] = community
            for pname, islands in cdata["provinces"].items():
                province, _ = Province.objects.get_or_create(
                    community=community, name=pname, defaults={"slug": slugify(pname)})
                self.provinces[pname] = province
                for iname in islands:
                    island, _ = Island.objects.get_or_create(
                        province=province, name=iname, defaults={"slug": slugify(iname)})
                    self.islands[iname] = island
        for key, names in MUNICIPALITIES.items():
            parent = self.islands.get(key) or self.provinces.get(key)
            province = parent.province if isinstance(parent, Island) else parent
            island = parent if isinstance(parent, Island) else None
            for mname in names:
                # Buscar por slug: los municipios del INE pueden diferir en mayúsculas del nombre demo.
                muni, _ = Municipality.objects.get_or_create(
                    province=province, slug=slugify(mname), defaults={"name": mname, "island": island})
                self.munis[mname] = muni

    def load_authorities(self):
        self.authorities = []
        specs = [
            ("Ayuntamiento de Las Palmas de Gran Canaria", "ayuntamiento", "Las Palmas de Gran Canaria"),
            ("Ayuntamiento de Telde", "ayuntamiento", "Telde"),
            ("Ayuntamiento de Arrecife", "ayuntamiento", "Arrecife"),
            ("Ayuntamiento de Santa Cruz de Tenerife", "ayuntamiento", "Santa Cruz de Tenerife"),
            ("Ayuntamiento de San Cristóbal de La Laguna", "ayuntamiento", "San Cristóbal de La Laguna"),
            ("Ayuntamiento de Adeje", "ayuntamiento", "Adeje"),
            ("Ayuntamiento de Madrid", "ayuntamiento", "Madrid"),
            ("Ayuntamiento de Sevilla", "ayuntamiento", "Sevilla"),
            ("Ayuntamiento de Barcelona", "ayuntamiento", "Barcelona"),
        ]
        for name, atype, muni_name in specs:
            muni = self.munis[muni_name]
            authority, _ = ContractingAuthority.objects.get_or_create(
                name=name, defaults={"type": atype, "municipality": muni, "province": muni.province,
                                     "community": muni.province.community, "island": muni.island})
            self.authorities.append(authority)
        for name, island_name in [("Cabildo de Gran Canaria", "Gran Canaria"),
                                  ("Cabildo de Tenerife", "Tenerife"),
                                  ("Cabildo de Lanzarote", "Lanzarote")]:
            island = self.islands[island_name]
            authority, _ = ContractingAuthority.objects.get_or_create(
                name=name, defaults={"type": "cabildo", "island": island, "province": island.province,
                                     "community": island.province.community})
            self.authorities.append(authority)
        self.authorities.append(ContractingAuthority.objects.get_or_create(
            name="Comunidad de Madrid", defaults={"type": "comunidad",
                                                  "community": self.communities["Madrid"]})[0])

    def load_tenders(self):
        now = timezone.now()
        canary_auths = [a for a in self.authorities if a.community and a.community.name == "Canarias"]
        for i in range(1, 45):
            sector, cpv, ctype = SECTORS[i % len(SECTORS)]
            status = STATUSES[i % len(STATUSES)]
            authority = canary_auths[i % len(canary_auths)] if i % 3 != 0 else self.authorities[(i * 7) % len(self.authorities)]
            if status == "open":
                deadline = now + timedelta(days=5 + i % 40)
            elif status == "closing":
                deadline = now + timedelta(days=1 + i % 3)
            else:
                deadline = now - timedelta(days=5 + i % 60)
            budget = Decimal(str(15000 + (i * 7919) % 900000)).quantize(Decimal("0.01"))
            is_canary = bool(authority.community and authority.community.name == "Canarias")
            Tender.objects.update_or_create(
                source=Source.SEED,
                external_id=f"DEMO-{i:03d}",
                defaults={
                    "file_number": f"DEMO/{2026}/{i:03d}",
                    "title": f"[DEMO] {sector} - lote {i}",
                    "description": (f"Contrato demo de {sector.lower()} para {authority.name}. "
                                    "Datos ficticios para desarrollo."),
                    "authority": authority,
                    "contract_type": ctype,
                    "procedure": "Abierto" if i % 2 else "Abierto simplificado",
                    "status": status,
                    "cpv_main": cpv,
                    "cpv_secondary": [],
                    "budget_without_tax": budget,
                    "tax_amount": (budget * Decimal("0.07")).quantize(Decimal("0.01")) if is_canary else None,
                    "budget_with_tax": (budget * Decimal("1.07")).quantize(Decimal("0.01")) if is_canary else None,
                    "tax_type": Tender.TaxType.IGIC if is_canary else Tender.TaxType.IVA,
                    "currency": "EUR",
                    "published_at": now - timedelta(days=10 + i),
                    "submission_deadline": deadline,
                    "duration_months": 12 + (i % 4) * 12,
                    "community": authority.community,
                    "province": authority.province,
                    "island": authority.island,
                    "municipality": authority.municipality,
                    "official_url": "",
                },
            )

    def load_demo_company(self):
        company, _ = Company.objects.get_or_create(
            name="VerdeTech Canarias S.L.",
            defaults={
                "tax_id": "B00000000",
                "contact_email": "info@verdetech.example",
                "community": "Canarias",
                "province": "Las Palmas",
                "island": "Gran Canaria",
                "municipality": "Telde",
                "sectors": ["Zonas verdes y riego", "Tecnología y telegestión"],
                "services": ["Jardinería", "Riego", "Telegestión"],
                "positive_keywords": ["riego", "telegestión", "jardinería", "zonas verdes"],
                "cpv_codes": ["90730000-0", "72000000-5"],
                "onboarding_completed": True,
                "onboarding_step": 7,
            },
        )
        password = settings.DEMO_PASSWORD
        users = [
            ("admin@verdetech.example", "Admin Demo", CompanyRole.COMPANY_ADMIN),
            ("tecnico@verdetech.example", "Técnico Demo", CompanyRole.TECHNICAL),
            ("comercial@verdetech.example", "Comercial Demo", CompanyRole.COMMERCIAL),
        ]
        for email, name, role in users:
            user, created = User.objects.get_or_create(username=email, defaults={"email": email, "first_name": name})
            if created:
                user.set_password(password)
                user.save()
            CompanyMembership.objects.get_or_create(
                user=user, company=company, defaults={"role": role, "status": "active"})
        superuser, created = User.objects.get_or_create(
            username="superadmin@licitaradar.example",
            defaults={"email": "superadmin@licitaradar.example", "first_name": "Superadmin Demo",
                      "is_staff": True, "is_superuser": True})
        if created:
            superuser.set_password(password)
            superuser.save()
