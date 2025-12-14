from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('reservation', '0011_reservation_facilities'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='reservation',
            name='facility',
        ),
    ]
