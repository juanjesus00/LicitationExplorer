"""Carga las comunidades autónomas, ciudades autónomas y provincias de España.

Sin estos datos, los filtros de comunidad y provincia solo muestran "Todas".
Es idempotente: usa get_or_create, así que no duplica si ya existen (p. ej. seed_demo).
"""
from django.db import migrations
from django.utils.text import slugify

# Comunidad autónoma -> provincias. Las comunidades uniprovinciales repiten su nombre.
# Ceuta y Melilla son ciudades autónomas: cuentan como comunidad y como provincia.
TERRITORIES = {
    "Andalucía": ["Almería", "Cádiz", "Córdoba", "Granada", "Huelva", "Jaén", "Málaga", "Sevilla"],
    "Aragón": ["Huesca", "Teruel", "Zaragoza"],
    "Asturias": ["Asturias"],
    "Illes Balears": ["Illes Balears"],
    "Canarias": ["Las Palmas", "Santa Cruz de Tenerife"],
    "Cantabria": ["Cantabria"],
    "Castilla y León": ["Ávila", "Burgos", "León", "Palencia", "Salamanca", "Segovia", "Soria",
                        "Valladolid", "Zamora"],
    "Castilla-La Mancha": ["Albacete", "Ciudad Real", "Cuenca", "Guadalajara", "Toledo"],
    "Cataluña": ["Barcelona", "Girona", "Lleida", "Tarragona"],
    "Comunitat Valenciana": ["Alicante", "Castellón", "Valencia"],
    "Extremadura": ["Badajoz", "Cáceres"],
    "Galicia": ["A Coruña", "Lugo", "Ourense", "Pontevedra"],
    "Madrid": ["Madrid"],
    "Región de Murcia": ["Murcia"],
    "Navarra": ["Navarra"],
    "País Vasco": ["Álava", "Bizkaia", "Gipuzkoa"],
    "La Rioja": ["La Rioja"],
    "Ceuta": ["Ceuta"],
    "Melilla": ["Melilla"],
}


def load_territories(apps, schema_editor):
    AutonomousCommunity = apps.get_model("territories", "AutonomousCommunity")
    Province = apps.get_model("territories", "Province")
    for community_name, province_names in TERRITORIES.items():
        community, _ = AutonomousCommunity.objects.get_or_create(
            name=community_name, defaults={"slug": slugify(community_name)})
        for province_name in province_names:
            Province.objects.get_or_create(
                community=community, name=province_name, defaults={"slug": slugify(province_name)})


class Migration(migrations.Migration):

    dependencies = [
        ("territories", "0002_authority_contact"),
    ]

    operations = [
        migrations.RunPython(load_territories, migrations.RunPython.noop),
    ]
