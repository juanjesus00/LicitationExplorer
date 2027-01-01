import pytest
from django.core.management import call_command


@pytest.fixture(autouse=True)
def demo_data(db, settings):
    """Carga la demo en cada test. seed_demo exige DEBUG=True (solo desarrollo).

    La app oculta las licitaciones source=seed. Para que los tests de radar y listas
    sigan probando la lógica, se marcan como importación manual.
    """
    settings.DEBUG = True
    # Los tests no deben llamar a una IA real configurada en el .env local.
    settings.AI_PROVIDER = "mock"
    settings.AI_API_KEY = ""
    settings.AI_MODEL = ""
    settings.AI_BASE_URL = ""
    call_command("seed_demo", verbosity=0)
    from apps.tenders.models import Source, Tender

    Tender.objects.filter(source=Source.SEED).update(source=Source.MANUAL)
