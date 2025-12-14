from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('reservation', '0009_rename_facilityreservation_related_name'),
    ]

    operations = [
        migrations.AlterField(
            model_name='reservation',
            name='facility',
            field=models.ForeignKey(blank=True, null=True, on_delete=models.deletion.CASCADE, related_name='reservations', to='reservation.facility'),
        ),
    ]
