"""
Seed command: python manage.py seed_data
Creates demo users, rooms, and inquiries for development.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from api.models import Room, Inquiry, FavoriteRoom

User = get_user_model()

SAMPLE_ROOMS = [
    {
        'title': 'Cozy Single Room in Thamel',
        'description': 'A comfortable single room near Thamel Chowk. Close to restaurants, shops, and public transport. Ideal for students and young professionals.',
        'price': 6500,
        'location': 'Thamel Marg, Kathmandu',
        'city': 'Kathmandu',
        'latitude': 27.7152,
        'longitude': 85.3123,
        'phone': '9841000001',
        'facilities': ['WiFi', 'Attached Bathroom', 'Electricity', 'Drinking Water'],
        'room_type': 'Single',
        'status': 'approved',
    },
    {
        'title': 'Spacious Double Room — Baneshwor',
        'description': 'Modern double room with attached bathroom, great light, and fast internet. 5 mins from Baneshwor bus stop.',
        'price': 10000,
        'location': 'Old Baneshwor, Kathmandu',
        'city': 'Kathmandu',
        'latitude': 27.6948,
        'longitude': 85.3434,
        'phone': '9841000001',
        'facilities': ['WiFi', 'Attached Bathroom', 'Balcony', 'Kitchen Access', 'Parking'],
        'room_type': 'Double',
        'status': 'approved',
    },
    {
        'title': 'Studio Apartment — Lazimpat',
        'description': 'Self-contained studio with private kitchen, bathroom, and furnished living space. Perfect for working professionals.',
        'price': 16000,
        'location': 'Lazimpat, Kathmandu',
        'city': 'Kathmandu',
        'latitude': 27.7233,
        'longitude': 85.3186,
        'phone': '9841000001',
        'facilities': ['WiFi', 'Private Kitchen', 'Attached Bathroom', 'Furnished', 'Cable TV'],
        'room_type': 'Studio',
        'status': 'approved',
    },
    {
        'title': 'Budget Room Near IOE Pulchowk',
        'description': 'Affordable room for engineering students near IOE Pulchowk. Mess facility available nearby.',
        'price': 4500,
        'location': 'Pulchowk, Lalitpur',
        'city': 'Lalitpur',
        'latitude': 27.6772,
        'longitude': 85.3180,
        'phone': '9841000002',
        'facilities': ['WiFi', 'Common Bathroom', 'Study Table'],
        'room_type': 'Single',
        'status': 'approved',
    },
    {
        'title': 'Modern 2-BHK Flat — Kalanki',
        'description': 'Spacious 2-bedroom flat with modern interiors, parking, and rooftop access. Ideal for family or shared living.',
        'price': 22000,
        'location': 'Kalanki Chowk, Kathmandu',
        'city': 'Kathmandu',
        'latitude': 27.6965,
        'longitude': 85.2855,
        'phone': '9841000002',
        'facilities': ['WiFi', 'Parking', 'Rooftop', 'Kitchen', '2 Bathrooms', 'Furnished'],
        'room_type': 'Apartment',
        'status': 'approved',
    },
    {
        'title': 'Student Room — Butwal',
        'description': 'Clean and affordable room near Butwal Technical Institute. Quiet neighborhood.',
        'price': 3500,
        'location': 'Traffic Chowk, Butwal',
        'city': 'Butwal',
        'latitude': 27.6996,
        'longitude': 83.4517,
        'phone': '9841000002',
        'facilities': ['Electricity', 'Common Bathroom', 'Water Supply'],
        'room_type': 'Single',
        'status': 'approved',
    },
    {
        'title': 'Pending Review Room — Bhaktapur',
        'description': 'Traditional-style room in Bhaktapur heritage area. Under admin review.',
        'price': 8000,
        'location': 'Durbar Square Area, Bhaktapur',
        'city': 'Bhaktapur',
        'latitude': 27.6720,
        'longitude': 85.4298,
        'phone': '9841000002',
        'facilities': ['WiFi', 'Attached Bathroom', 'Heritage View'],
        'room_type': 'Single',
        'status': 'pending',
    },
    {
        'title': '⚠ Suspicious Low Price — Kathmandu',
        'description': 'Very cheap room in Kathmandu city center. Auto-flagged by system.',
        'price': 1200,
        'location': 'New Road, Kathmandu',
        'city': 'Kathmandu',
        'latitude': 27.7054,
        'longitude': 85.3144,
        'phone': '9841000001',
        'facilities': ['WiFi'],
        'room_type': 'Single',
        'status': 'flagged',
        'is_suspicious': True,
        'suspicious_reason': 'Suspiciously low price (city avg: Rs.13,000).',
    },
]


class Command(BaseCommand):
    help = 'Seeds the database with demo users, rooms, and inquiries'

    def handle(self, *args, **kwargs):
        self.stdout.write('🌱 Seeding RentDirect database...')

        # ── Admin ──────────────────────────────────────────────────
        admin, _ = User.objects.get_or_create(
            email='admin@rentdirect.com',
            defaults={
                'full_name': 'Super Admin',
                'role': 'admin',
                'is_verified': True,
                'is_staff': True,
                'is_superuser': True,
            }
        )
        admin.set_password('Admin@1234')
        admin.save()
        self.stdout.write(f'  ✓ Admin: admin@rentdirect.com / Admin@1234')

        # ── Landlords ──────────────────────────────────────────────
        landlord1, _ = User.objects.get_or_create(
            email='ram.landlord@rentdirect.com',
            defaults={
                'full_name': 'Ram Bahadur Thapa',
                'phone': '9841000001',
                'role': 'landlord',
                'is_verified': True,
                'is_trusted_landlord': True,
                'trust_score': 98.5,
            }
        )
        landlord1.set_password('Land@1234')
        landlord1.save()
        self.stdout.write(f'  ✓ Landlord 1: ram.landlord@rentdirect.com / Land@1234 [✓ Verified]')

        landlord2, _ = User.objects.get_or_create(
            email='sita.landlord@rentdirect.com',
            defaults={
                'full_name': 'Sita Sharma',
                'phone': '9841000002',
                'role': 'landlord',
                'is_verified': True,
                'is_trusted_landlord': False,
                'trust_score': 72.0,
            }
        )
        landlord2.set_password('Land@1234')
        landlord2.save()
        self.stdout.write(f'  ✓ Landlord 2: sita.landlord@rentdirect.com / Land@1234')

        # ── Tenants ────────────────────────────────────────────────
        tenant_data = [
            ('bikash.tenant@rentdirect.com', 'Bikash Gurung', '9851000001'),
            ('priya.tenant@rentdirect.com', 'Priya Shrestha', '9851000002'),
            ('hari.tenant@rentdirect.com', 'Hari Adhikari', '9851000003'),
        ]
        tenants = []
        for email, name, phone in tenant_data:
            t, _ = User.objects.get_or_create(
                email=email,
                defaults={'full_name': name, 'phone': phone, 'role': 'tenant', 'is_verified': True}
            )
            t.set_password('Tenant@1234')
            t.save()
            tenants.append(t)
            self.stdout.write(f'  ✓ Tenant: {email} / Tenant@1234')

        # ── Rooms ──────────────────────────────────────────────────
        landlords = [landlord1, landlord1, landlord1, landlord2, landlord2, landlord2, landlord2, landlord1]
        created_rooms = []
        for i, room_data in enumerate(SAMPLE_ROOMS):
            existing = Room.objects.filter(title=room_data['title']).first()
            if existing:
                created_rooms.append(existing)
                continue
            r = Room.objects.create(landlord=landlords[i], **room_data)
            created_rooms.append(r)
            self.stdout.write(f'  ✓ Room: {r.title} (Rs.{r.price}) [{r.status}]')

        # ── Inquiries ──────────────────────────────────────────────
        approved_rooms = [r for r in created_rooms if r.status == 'approved']
        if tenants and approved_rooms:
            inq1, _ = Inquiry.objects.get_or_create(
                room=approved_rooms[0], tenant=tenants[0],
                defaults={'message': 'Hi, is this room still available? Can I visit this weekend?'}
            )
            inq2, _ = Inquiry.objects.get_or_create(
                room=approved_rooms[1], tenant=tenants[1],
                defaults={'message': 'Is parking included in the price? Also, are pets allowed?'}
            )
            inq3, _ = Inquiry.objects.get_or_create(
                room=approved_rooms[2], tenant=tenants[2],
                defaults={'message': 'I am a student. Can I get a small discount for 6 months?'}
            )
            self.stdout.write(f'  ✓ Created 3 sample inquiries')

        # ── Favorites ──────────────────────────────────────────────
        if tenants and len(approved_rooms) >= 3:
            FavoriteRoom.objects.get_or_create(tenant=tenants[0], room=approved_rooms[0])
            FavoriteRoom.objects.get_or_create(tenant=tenants[0], room=approved_rooms[2])
            FavoriteRoom.objects.get_or_create(tenant=tenants[1], room=approved_rooms[1])
            self.stdout.write(f'  ✓ Created sample favorites')

        self.stdout.write(self.style.SUCCESS('\n✅ Seeding complete! Demo credentials:'))
        self.stdout.write('   Admin:     admin@rentdirect.com / Admin@1234')
        self.stdout.write('   Landlord:  ram.landlord@rentdirect.com / Land@1234')
        self.stdout.write('   Landlord:  sita.landlord@rentdirect.com / Land@1234')
        self.stdout.write('   Tenant:    bikash.tenant@rentdirect.com / Tenant@1234')
