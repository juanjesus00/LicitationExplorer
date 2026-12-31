from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('companies', '0002_company_profile_summary'),
    ]

    operations = [
        migrations.AddField(
            model_name='company',
            name='ai_profile',
            field=models.JSONField(blank=True, default=dict, help_text='JSON sintetizado por la IA con el contexto de la empresa.'),
        ),
        migrations.AddField(
            model_name='company',
            name='ai_config',
            field=models.JSONField(blank=True, default=dict, help_text='Configuración de IA propia del cliente (API compatible con OpenAI o MCP).'),
        ),
    ]
