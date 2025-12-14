from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('reservation', '0008_add_facilityreservation_status'),
    ]

    operations = [
        migrations.AlterField(
            model_name='facilityreservation',
            name='facility',
            field=models.ForeignKey(related_name='facility_reservation_links', on_delete=models.deletion.CASCADE, to='reservation.facility'),
        ),
    ]
