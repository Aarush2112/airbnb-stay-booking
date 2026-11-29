from datetime import date, timedelta
from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse
from website.models import Stay, BookingInquiry, ContactMessage
from website.seed_data import ensure_stays_seeded


class StayVistaTests(TestCase):
    def setUp(self):
        self.client = Client()
        ensure_stays_seeded()

    def test_home_page(self):
        response = self.client.get(reverse('website:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'StayVista')
        self.assertContains(response, 'Featured stays')

    def test_stays_page_and_filtering(self):
        response = self.client.get(reverse('website:stays'))
        self.assertEqual(response.status_code, 200)
        self.assertGreater(len(response.context['stays']), 0)

        # Filter by category
        res_category = self.client.get(reverse('website:stays'), {'category': 'cabins'})
        self.assertEqual(res_category.status_code, 200)
        for stay in res_category.context['stays']:
            self.assertEqual(stay.category, 'cabins')

        # Filter by search keyword
        res_search = self.client.get(reverse('website:stays'), {'q': 'Manali'})
        self.assertEqual(res_search.status_code, 200)
        self.assertTrue(any('Manali' in s.location for s in res_search.context['stays']))

    def test_stay_detail_page(self):
        stay = Stay.objects.first()
        response = self.client.get(reverse('website:stay_detail', kwargs={'slug': stay.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, stay.title)
        self.assertContains(response, stay.host_name)
        self.assertIsInstance(stay.amenity_list, list)
        self.assertGreater(len(stay.amenity_list), 0)

    def test_booking_inquiry_submission(self):
        stay = Stay.objects.first()
        tomorrow = date.today() + timedelta(days=1)
        day_after = tomorrow + timedelta(days=3)

        post_data = {
            'guest_name': 'Test Guest',
            'guest_email': 'guest@example.com',
            'check_in': tomorrow.isoformat(),
            'check_out': day_after.isoformat(),
            'guests': '2',
            'notes': 'Looking forward to the stay!',
        }
        response = self.client.post(
            reverse('website:stay_detail', kwargs={'slug': stay.slug}),
            post_data,
            follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(BookingInquiry.objects.filter(guest_email='guest@example.com').exists())

    def test_booking_inquiry_past_date_rejected(self):
        stay = Stay.objects.first()
        yesterday = date.today() - timedelta(days=2)
        tomorrow = date.today() + timedelta(days=1)

        post_data = {
            'guest_name': 'Test Guest',
            'guest_email': 'guest@example.com',
            'check_in': yesterday.isoformat(),
            'check_out': tomorrow.isoformat(),
            'guests': '2',
            'notes': '',
        }
        response = self.client.post(
            reverse('website:stay_detail', kwargs={'slug': stay.slug}),
            post_data,
            follow=True
        )
        self.assertFalse(BookingInquiry.objects.filter(guest_name='Test Guest', check_in=yesterday).exists())

    def test_booking_inquiry_invalid_checkout_rejected(self):
        stay = Stay.objects.first()
        tomorrow = date.today() + timedelta(days=1)

        post_data = {
            'guest_name': 'Test Guest',
            'guest_email': 'guest@example.com',
            'check_in': tomorrow.isoformat(),
            'check_out': tomorrow.isoformat(),  # same day as check-in
            'guests': '2',
            'notes': '',
        }
        response = self.client.post(
            reverse('website:stay_detail', kwargs={'slug': stay.slug}),
            post_data,
            follow=True
        )
        self.assertFalse(BookingInquiry.objects.filter(guest_name='Test Guest', check_in=tomorrow).exists())

    def test_booking_inquiry_exceeding_max_guests(self):
        stay = Stay.objects.first()
        tomorrow = date.today() + timedelta(days=1)
        day_after = tomorrow + timedelta(days=2)

        post_data = {
            'guest_name': 'Party Guest',
            'guest_email': 'party@example.com',
            'check_in': tomorrow.isoformat(),
            'check_out': day_after.isoformat(),
            'guests': str(stay.max_guests + 10),
            'notes': '',
        }
        response = self.client.post(
            reverse('website:stay_detail', kwargs={'slug': stay.slug}),
            post_data,
            follow=True
        )
        self.assertFalse(BookingInquiry.objects.filter(guest_email='party@example.com').exists())

    def test_about_contact_submission(self):
        post_data = {
            'name': 'Inquirer Name',
            'email': 'inquirer@example.com',
            'subject': 'Question about listing',
            'message': 'Hello, how can I list my cabin?',
        }
        response = self.client.post(reverse('website:about'), post_data, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(ContactMessage.objects.filter(email='inquirer@example.com').exists())

    def test_signup_validation_and_flow(self):
        # Invalid username with spaces
        res = self.client.post(reverse('website:signup'), {
            'full_name': 'Space User',
            'username': 'space user',
            'email': 'space@example.com',
            'password': 'password123',
            'confirm_password': 'password123',
        }, follow=True)
        self.assertFalse(User.objects.filter(username='space user').exists())

        # Password mismatch
        res = self.client.post(reverse('website:signup'), {
            'full_name': 'Mismatch User',
            'username': 'mismatch',
            'email': 'mismatch@example.com',
            'password': 'password123',
            'confirm_password': 'differentpassword',
        }, follow=True)
        self.assertFalse(User.objects.filter(username='mismatch').exists())

        # Valid signup
        signup_data = {
            'full_name': 'Alice Wonder',
            'username': 'alicew',
            'email': 'alice@example.com',
            'password': 'SecurePassword123',
            'confirm_password': 'SecurePassword123',
        }
        response = self.client.post(reverse('website:signup'), signup_data, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(username='alicew').exists())

        # Log out before attempting duplicate signup
        self.client.logout()

        # Duplicate username
        res_dup = self.client.post(reverse('website:signup'), signup_data, follow=True)
        self.assertContains(res_dup, 'That username is already taken.')

        # Test logout
        self.client.post(reverse('website:logout'), follow=True)

        # Test login with email
        login_data = {
            'identifier': 'alice@example.com',
            'password': 'SecurePassword123',
        }
        login_res = self.client.post(reverse('website:login'), login_data, follow=True)
        self.assertEqual(login_res.status_code, 200)
        self.assertTrue(login_res.context['user'].is_authenticated)

    def test_login_redirect_next(self):
        user = User.objects.create_user(username='testuser', email='test@example.com', password='password123')
        target_url = '/stays/pinecone-ridge-a-frame-cabin/'
        login_data = {
            'identifier': 'testuser',
            'password': 'password123',
            'next': target_url,
        }
        response = self.client.post(f"{reverse('website:login')}?next={target_url}", login_data, follow=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, target_url)

        # Log out and test via POST body 'next' field
        self.client.logout()
        response_post_body = self.client.post(reverse('website:login'), login_data, follow=False)
        self.assertEqual(response_post_body.status_code, 302)
        self.assertEqual(response_post_body.url, target_url)
