from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("analysis", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="tenderanalysis",
            name="ppt_file",
            field=models.FileField(blank=True, upload_to="analysis_ppt/%Y/%m/",
                                   help_text="PPT subido por el usuario para este análisis."),
        ),
        migrations.AddField(
            model_name="tenderanalysis",
            name="ppt_name",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="tenderanalysis",
            name="ppt_text",
            field=models.TextField(blank=True, help_text="Texto extraído del PPT subido."),
        ),
        migrations.AddField(
            model_name="tenderanalysis",
            name="ppt_uploaded_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
