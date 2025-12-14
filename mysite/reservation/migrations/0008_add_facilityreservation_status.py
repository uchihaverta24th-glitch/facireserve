from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('reservation', '0007_facility_reservation'),
    ]

    operations = [
        migrations.AddField(
            model_name='facilityreservation',
            name='status',
            field=models.CharField(choices=[('pending', 'Pending'), ('approved', 'Approved'), ('rejected', 'Rejected')], default='pending', max_length=20),
        ),
    ]
