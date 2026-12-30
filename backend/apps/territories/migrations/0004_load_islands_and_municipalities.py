"""Carga las islas de Canarias e Illes Balears y todos los municipios de España.

Datos de municipios: INE (código de 5 dígitos, nombre y provincia). La isla de cada
municipio insular viene del código de isla del INE (3 dígitos).
Es idempotente: si el municipio ya existe (por provincia y slug) solo completa
`ine_code` e `island`; no borra ni duplica.
"""
import json
from pathlib import Path

from django.db import migrations
from django.utils.text import slugify

DATA = Path(__file__).resolve().parent.parent / "data" / "municipalities.json"

# Código INE de provincia (2 dígitos) -> nombre usado en la migración 0003.
PROVINCE_BY_INE = {
    "01": "Álava", "02": "Albacete", "03": "Alicante", "04": "Almería", "05": "Ávila",
    "06": "Badajoz", "07": "Illes Balears", "08": "Barcelona", "09": "Burgos",
    "10": "Cáceres", "11": "Cádiz", "12": "Castellón", "13": "Ciudad Real",
    "14": "Córdoba", "15": "A Coruña", "16": "Cuenca", "17": "Girona", "18": "Granada",
    "19": "Guadalajara", "20": "Gipuzkoa", "21": "Huelva", "22": "Huesca", "23": "Jaén",
    "24": "León", "25": "Lleida", "26": "La Rioja", "27": "Lugo", "28": "Madrid",
    "29": "Málaga", "30": "Murcia", "31": "Navarra", "32": "Ourense", "33": "Asturias",
    "34": "Palencia", "35": "Las Palmas", "36": "Pontevedra", "37": "Salamanca",
    "38": "Santa Cruz de Tenerife", "39": "Cantabria", "40": "Segovia", "41": "Sevilla",
    "42": "Soria", "43": "Tarragona", "44": "Teruel", "45": "Toledo", "46": "Valencia",
    "47": "Valladolid", "48": "Bizkaia", "49": "Zamora", "50": "Zaragoza", "51": "Ceuta",
    "52": "Melilla",
}

# Isla -> provincia (código INE).
ISLANDS = [
    ("Mallorca", "07"), ("Menorca", "07"), ("Eivissa", "07"), ("Formentera", "07"),
    ("Gran Canaria", "35"), ("Fuerteventura", "35"), ("Lanzarote", "35"),
    ("Tenerife", "38"), ("La Palma", "38"), ("La Gomera", "38"), ("El Hierro", "38"),
]

ARTICLES = {"el", "la", "los", "las", "a", "o", "os", "as", "es", "sa", "ses", "els", "les", "lo", "un"}


def display_name(name):
    """'Palmas de Gran Canaria, Las' -> 'Las Palmas de Gran Canaria'."""
    if ", " in name:
        main, _, suffix = name.rpartition(", ")
        if suffix.strip().lower() in ARTICLES:
            return f"{suffix.strip()} {main.strip()}"
    return name


def load_islands_and_municipalities(apps, schema_editor):
    Province = apps.get_model("territories", "Province")
    Island = apps.get_model("territories", "Island")
    Municipality = apps.get_model("territories", "Municipality")

    provinces = {p.name: p for p in Province.objects.all()}
    islands = {}
    for island_name, province_ine in ISLANDS:
        province = provinces.get(PROVINCE_BY_INE[province_ine])
        if province is None:
            continue
        island, _ = Island.objects.get_or_create(
            province=province, slug=slugify(island_name), defaults={"name": island_name})
        islands[(province.id, island_name)] = island

    data = json.loads(DATA.read_text(encoding="utf-8"))
    existing = {}
    for m in Municipality.objects.all():
        existing[(m.province_id, m.slug)] = m
    for ine_code, raw_name, province_ine, island_name in data:
        province = provinces.get(PROVINCE_BY_INE.get(province_ine))
        if province is None:
            continue
        name = display_name(raw_name)
        slug = slugify(name)
        island = islands.get((province.id, island_name)) if island_name else None
        key = (province.id, slug)
        if key in existing and existing[key] is None:
            continue
        current = existing.get(key)
        if current is not None:
            changed = False
            if not current.ine_code:
                current.ine_code = ine_code
                changed = True
            if island is not None and current.island_id is None:
                current.island = island
                changed = True
            if changed:
                current.save(update_fields=["ine_code", "island"])
            continue
        Municipality.objects.create(
            province=province, island=island, name=name, slug=slug, ine_code=ine_code)
        existing[key] = None


class Migration(migrations.Migration):

    dependencies = [
        ("territories", "0003_load_spanish_territories"),
    ]

    operations = [
        migrations.RunPython(load_islands_and_municipalities, migrations.RunPython.noop),
    ]
