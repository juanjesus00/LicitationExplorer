import pytest
from django.core.management import call_command


@pytest.fixture(autouse=True)
def demo_data(db, settings):
    """Carga la demo en cada test. seed_demo exige DEBUG=True (solo desarrollo)."""
    settings.DEBUG = True
    call_command("seed_demo", verbosity=0)
