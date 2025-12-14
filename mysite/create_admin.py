import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mysite.settings')
django.setup()

from django.contrib.auth.models import User

# Delete existing admin user
User.objects.filter(username='admin.admin@holychild.edu.ph').delete()

# Create new admin user
admin = User.objects.create_superuser(
    username='admin.admin@holychild.edu.ph',
    email='admin.admin@holychild.edu.ph',
    password='pass123456'
)

print(f'✓ Admin user created: {admin.username}')
print(f'✓ Is staff: {admin.is_staff}')
print(f'✓ Is superuser: {admin.is_superuser}')
print(f'\nLogin credentials:')
print(f'Email: admin.admin@holychild.edu.ph')
print(f'Password: pass123456')
