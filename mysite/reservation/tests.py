from django.test import TestCase
from .models import Facility, FacilityType
from django.contrib.auth import get_user_model
from django.urls import reverse


class FacilityModelTests(TestCase):
	def test_is_deleted_field_exists(self):
		"""The Facility model should have an 'is_deleted' BooleanField."""
		# Access field via model _meta to ensure it exists
		field = Facility._meta.get_field('is_deleted')
		self.assertIsNotNone(field)
		# The field should be a BooleanField
		from django.db.models import BooleanField
		self.assertIsInstance(field, BooleanField)

	def test_is_deleted_default_false(self):
		"""A newly created Facility should have is_deleted set to False by default."""
		ft = FacilityType.objects.create(name='Test Type')
		f = Facility.objects.create(
			name='Test Facility',
			type=ft,
			description='Test facility description',
			image='facilities/test.jpg',
			capacity=10,
		)
		self.assertFalse(f.is_deleted)
		# refresh from db to be sure the default was applied at DB level
		f.refresh_from_db()
		self.assertFalse(f.is_deleted)

	def test_is_active_field_exists(self):
		"""The Facility model should have an 'is_active' BooleanField."""
		field = Facility._meta.get_field('is_active')
		self.assertIsNotNone(field)
		from django.db.models import BooleanField
		self.assertIsInstance(field, BooleanField)

	def test_is_active_default_true(self):
		"""A newly created Facility should have is_active set to True by default."""
		ft = FacilityType.objects.create(name='Test Type')
		f = Facility.objects.create(
			name='Test Facility Active',
			type=ft,
			description='Test facility description',
			image='facilities/test.jpg',
			capacity=12,
		)
		self.assertTrue(f.is_active)
		f.refresh_from_db()
		self.assertTrue(f.is_active)

	def test_admin_dashboard_loads_for_staff(self):
		"""Ensure /admin-dashboard/ can be accessed by a staff user and does not raise DB errors."""
		User = get_user_model()
		u = User.objects.create_user(username='staffuser', password='testpass')
		u.is_staff = True
		u.save()
		# login the test client
		logged_in = self.client.login(username='staffuser', password='testpass')
		self.assertTrue(logged_in)
		url = reverse('admin_dashboard')
		resp = self.client.get(url)
		self.assertEqual(resp.status_code, 200)

	def test_admin_create_facility_via_ajax(self):
		"""Facility Admin should be able to create a facility via AJAX POST."""
		from django.contrib.auth.models import Group
		from django.core.files.uploadedfile import SimpleUploadedFile
		User = get_user_model()
		# setup facility type
		ft = FacilityType.objects.create(name='Type A')
		# create and login a facility admin user
		group, _ = Group.objects.get_or_create(name='Facility Admin')
		u = User.objects.create_user(username='fac_admin', password='testpass')
		u.is_staff = True
		u.save()
		u.groups.add(group)
		self.client.login(username='fac_admin', password='testpass')
		# create minimal image file
		image = SimpleUploadedFile('img.jpg', b'\x47\x49\x46\x38\x39\x61', content_type='image/gif')
		post_data = {
			'name': 'New Facility',
			'description': 'Created via AJAX',
			'capacity': '20',
			'type': str(ft.id),
			'is_active': 'on',
		}
		response = self.client.post(reverse('admin_create_facility'), data={**post_data, 'image': image})
		self.assertEqual(response.status_code, 200)
		json = response.json()
		self.assertTrue(json.get('ok'))
		from .models import Facility
		self.assertTrue(Facility.objects.filter(name='New Facility').exists())

	def test_add_facility_button_visible_to_facility_admin(self):
		from django.contrib.auth.models import Group
		User = get_user_model()
		group, _ = Group.objects.get_or_create(name='Facility Admin')
		u = User.objects.create_user(username='fac_member', password='testpass')
		u.is_staff = True
		u.save()
		u.groups.add(group)
		self.client.login(username='fac_member', password='testpass')
		resp = self.client.get(reverse('facilities'))
		self.assertContains(resp, 'data-action="open-add-facility"')

	def test_non_facility_admin_cannot_create(self):
		from django.core.files.uploadedfile import SimpleUploadedFile
		User = get_user_model()
		u = User.objects.create_user(username='staff_user', password='testpass')
		u.is_staff = True
		u.save()
		self.client.login(username='staff_user', password='testpass')
		ft = FacilityType.objects.create(name='Some Type')
		image = SimpleUploadedFile('img.jpg', b'\x47\x49\x46\x38\x39\x61', content_type='image/gif')
		post_data = {
			'name': 'Should Not Be Created',
			'description': 'No perms',
			'capacity': '10',
			'type': str(ft.id),
			'is_active': 'on',
		}
		response = self.client.post(reverse('admin_create_facility'), data={**post_data, 'image': image})
		self.assertEqual(response.status_code, 403)

	def test_non_staff_cannot_create(self):
		from django.core.files.uploadedfile import SimpleUploadedFile
		User = get_user_model()
		u = User.objects.create_user(username='regular', password='testpass')
		self.client.login(username='regular', password='testpass')
		ft = FacilityType.objects.create(name='Some Type')
		image = SimpleUploadedFile('img.jpg', b'\x47\x49\x46\x38\x39\x61', content_type='image/gif')
		post_data = {
			'name': 'Should Not Be Created',
			'description': 'No perms',
			'capacity': '10',
			'type': str(ft.id),
			'is_active': 'on',
		}
		response = self.client.post(reverse('admin_create_facility'), data={**post_data, 'image': image})
		self.assertEqual(response.status_code, 403)

	def test_create_reservation_with_multiple_facilities(self):
		"""Creating a reservation with multiple facilities should create one Reservation and multiple FacilityReservation entries."""
		User = get_user_model()
		u = User.objects.create_user(username='user1', password='pwd')
		self.client.login(username='user1', password='pwd')
		ft = FacilityType.objects.create(name='Type1')
		f1 = Facility.objects.create(name='F1', type=ft, description='d', image='facilities/a.jpg', capacity=10)
		f2 = Facility.objects.create(name='F2', type=ft, description='d', image='facilities/b.jpg', capacity=8)
		start = '2025-01-01T10:00:00'
		end = '2025-01-01T12:00:00'
		resp = self.client.post(reverse('create_reservation'), data={'facilities[]': [str(f1.id), str(f2.id)], 'start': start, 'end': end})
		self.assertEqual(resp.status_code, 200)
		json = resp.json()
		self.assertTrue(json.get('ok'))
		from .models import Reservation, FacilityReservation
		r = Reservation.objects.get(id=json.get('reservation_id'))
		# single Reservation created
		self.assertIsNotNone(r)
		# reservation should reference both facilities via M2M
		self.assertEqual(r.facilities.count(), 2)
		self.assertIn(f1, r.facilities.all())
		self.assertIn(f2, r.facilities.all())
		# FacilityReservation entries created
		frs = FacilityReservation.objects.filter(reservation=r)
		self.assertEqual(frs.count(), 2)

	def test_facility_availability_blocks_overlapping_confirmed(self):
		User = get_user_model()
		u = User.objects.create_user(username='u2', password='pwd')
		ft = FacilityType.objects.create(name='Type1')
		f = Facility.objects.create(name='Booked', type=ft, description='d', image='facilities/b.jpg', capacity=10)
		from .models import Reservation
		# create confirmed reservation
		r = Reservation.objects.create(user=u, start_time='2025-01-01T09:00:00', end_time='2025-01-01T11:00:00', status='confirmed')
		from .models import FacilityReservation
		FacilityReservation.objects.create(reservation=r, facility=f)
		resp = self.client.get(reverse('facility_availability_api') + f'?start=2025-01-01T10:00:00&end=2025-01-01T12:00:00')
		self.assertEqual(resp.status_code, 200)
		json = resp.json()
		self.assertIn(str(f.id), json['availability'])
		self.assertFalse(json['availability'][str(f.id)]['available'])

	def test_admin_approve_reject_per_facility(self):
		from django.contrib.auth.models import Group
		User = get_user_model()
		fac_admin_group, _ = Group.objects.get_or_create(name='Facility Admin')
		admin = User.objects.create_user(username='facadmin', password='pwd')
		admin.is_staff = True
		admin.save()
		admin.groups.add(fac_admin_group)
		self.client.login(username='facadmin', password='pwd')
		# create user and reservation with two facilities
		u = User.objects.create_user(username='u3', password='pwd')
		ft = FacilityType.objects.create(name='Type1')
		f1 = Facility.objects.create(name='FA', type=ft, description='d', image='facilities/a.jpg', capacity=10)
		f2 = Facility.objects.create(name='FB', type=ft, description='d', image='facilities/b.jpg', capacity=8)
		from .models import Reservation, FacilityReservation
		r = Reservation.objects.create(user=u, start_time='2025-02-01T10:00:00', end_time='2025-02-01T12:00:00')
		FacilityReservation.objects.create(reservation=r, facility=f1)
		FacilityReservation.objects.create(reservation=r, facility=f2)
		# Approve only facility f1
		resp = self.client.post(reverse('admin_approve_reservation_facility', args=[r.id]), data={'facility_id': f1.id})
		self.assertEqual(resp.status_code, 302)  # redirect
		fr1 = FacilityReservation.objects.get(reservation=r, facility=f1)
		fr2 = FacilityReservation.objects.get(reservation=r, facility=f2)
		self.assertEqual(fr1.status, 'approved')
		self.assertEqual(fr2.status, 'pending')
		# Approve all
		resp = self.client.post(reverse('admin_approve_reservation_facility', args=[r.id]))
		fr1.refresh_from_db()
		fr2.refresh_from_db()
		self.assertEqual(fr1.status, 'approved')
		self.assertEqual(fr2.status, 'approved')
		# Reject all should set reservation status to rejected
		r2 = Reservation.objects.create(user=u, start_time='2025-03-01T10:00:00', end_time='2025-03-01T12:00:00')
		FacilityReservation.objects.create(reservation=r2, facility=f1)
		FacilityReservation.objects.create(reservation=r2, facility=f2)
		resp = self.client.post(reverse('admin_reject_reservation_facility', args=[r2.id]))
		self.assertEqual(resp.status_code, 302)
		r2.refresh_from_db()
		self.assertEqual(r2.status, 'rejected')
