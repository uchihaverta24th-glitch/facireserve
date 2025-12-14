"""Add FacilityReservation through model and backfill existing reservations.

Revision ID: 0007_facility_reservation
"""
from django.db import migrations, models


def forwards_func(apps, schema_editor):
    Reservation = apps.get_model('reservation', 'Reservation')
    FacilityReservation = apps.get_model('reservation', 'FacilityReservation')
    # Backfill existing reservations: link reservation.facility -> FacilityReservation
    for r in Reservation.objects.all():
        try:
            if r.facility_id:
                FacilityReservation.objects.create(reservation_id=r.id, facility_id=r.facility_id)
        except Exception:
            # Skip any problematic rows
            continue


class Migration(migrations.Migration):

    dependencies = [
        ('reservation', '0006_equipment_reservation_approved_computer_center_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='FacilityReservation',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('facility', models.ForeignKey(on_delete=models.deletion.CASCADE, related_name='facility_reservations', to='reservation.facility')),
                ('reservation', models.ForeignKey(on_delete=models.deletion.CASCADE, related_name='facility_reservations', to='reservation.reservation')),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.RunPython(forwards_func, reverse_code=migrations.RunPython.noop),
    ]
