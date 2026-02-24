import json
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db.models import Avg, Q
from django.utils import timezone
from rest_framework import generics, status, permissions, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework_simplejwt.tokens import RefreshToken
from django_filters.rest_framework import DjangoFilterBackend
import django_filters

from .models import Room, RoomImage, Inquiry, FavoriteRoom
from .serializers import (
    UserRegisterSerializer, UserSerializer,
    RoomListSerializer, RoomDetailSerializer, RoomCreateUpdateSerializer,
    InquirySerializer, FavoriteSerializer,
)

User = get_user_model()


# ─────────────────────────── AUTH ─────────────────────────────

class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = UserRegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            otp = user.generate_otp()
            send_mail(
                'RentDirect — Verify Your Email',
                f'Hi {user.full_name},\n\nYour OTP is: {otp}\n\nValid for 10 minutes.',
                'noreply@rentdirect.com',
                [user.email],
                fail_silently=False,
            )
            return Response({
                'message': 'Registration successful. OTP sent to your email (check console).',
                'email': user.email,
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class VerifyOTPView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = request.data.get('email')
        otp = request.data.get('otp')
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({'error': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
        if user.verify_otp(otp):
            refresh = RefreshToken.for_user(user)
            return Response({
                'message': 'Email verified successfully!',
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': UserSerializer(user).data,
            })
        return Response({'error': 'Invalid or expired OTP.'}, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = request.data.get('email')
        password = request.data.get('password')
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({'error': 'Invalid credentials.'}, status=status.HTTP_401_UNAUTHORIZED)
        if not user.check_password(password):
            return Response({'error': 'Invalid credentials.'}, status=status.HTTP_401_UNAUTHORIZED)
        if not user.is_verified:
            return Response({'error': 'Please verify your email first.'}, status=status.HTTP_403_FORBIDDEN)
        refresh = RefreshToken.for_user(user)
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': UserSerializer(user).data,
        })


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


# ─────────────────────────── FAKE LISTING DETECTION ─────────────────────────

def detect_fake_listing(room):
    reasons = []

    # 1. Duplicate: same landlord phone + same city + same price
    duplicates = Room.objects.filter(
        landlord__phone=room.landlord.phone,
        city__iexact=room.city,
        price=room.price,
    ).exclude(pk=room.pk)
    if duplicates.exists():
        reasons.append('Duplicate listing detected (same phone, city, price).')

    # 2. Price anomaly: price < 50% of average for same city
    city_avg = Room.objects.filter(
        city__iexact=room.city,
        status='approved',
    ).exclude(pk=room.pk).aggregate(avg=Avg('price'))['avg']
    if city_avg and room.price < Decimal(str(city_avg)) * Decimal('0.5'):
        reasons.append(f'Suspiciously low price (city avg: Rs.{city_avg:.0f}).')

    if reasons:
        room.is_suspicious = True
        room.suspicious_reason = ' | '.join(reasons)
        room.save()

    return reasons


# ─────────────────────────── ROOMS ─────────────────────────────

class RoomFilter(django_filters.FilterSet):
    min_price = django_filters.NumberFilter(field_name='price', lookup_expr='gte')
    max_price = django_filters.NumberFilter(field_name='price', lookup_expr='lte')
    city = django_filters.CharFilter(field_name='city', lookup_expr='icontains')
    location = django_filters.CharFilter(field_name='location', lookup_expr='icontains')
    room_type = django_filters.CharFilter(field_name='room_type', lookup_expr='iexact')
    is_available = django_filters.BooleanFilter(field_name='is_available')
    facilities = django_filters.CharFilter(method='filter_facilities')

    def filter_facilities(self, queryset, name, value):
        items = [v.strip() for v in value.split(',')]
        for item in items:
            queryset = queryset.filter(facilities__icontains=item)
        return queryset

    class Meta:
        model = Room
        fields = ['min_price', 'max_price', 'city', 'location', 'room_type', 'is_available']


class RoomListView(generics.ListAPIView):
    serializer_class = RoomListSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = RoomFilter
    search_fields = ['title', 'location', 'city', 'description']
    ordering_fields = ['price', 'created_at']
    ordering = ['-created_at']

    def get_queryset(self):
        return Room.objects.filter(status='approved', is_available=True).select_related('landlord').prefetch_related('images')


class RoomDetailView(generics.RetrieveAPIView):
    serializer_class = RoomDetailSerializer
    permission_classes = [permissions.AllowAny]
    queryset = Room.objects.all()

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['request'] = self.request
        return ctx


class LandlordRoomListView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_serializer_class(self):
        if self.request.method == 'GET':
            return RoomListSerializer
        return RoomCreateUpdateSerializer

    def get_queryset(self):
        return Room.objects.filter(landlord=self.request.user).prefetch_related('images')

    def perform_create(self, serializer):
        if self.request.user.role != 'landlord':
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('Only landlords can create listings.')
        room = serializer.save(landlord=self.request.user)
        detect_fake_listing(room)

        # Handle image uploads
        images = self.request.FILES.getlist('images')
        for i, img in enumerate(images):
            RoomImage.objects.create(room=room, image=img, is_primary=(i == 0))


class LandlordRoomDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_serializer_class(self):
        if self.request.method == 'GET':
            return RoomDetailSerializer
        return RoomCreateUpdateSerializer

    def get_queryset(self):
        return Room.objects.filter(landlord=self.request.user)

    def perform_update(self, serializer):
        room = serializer.save()
        detect_fake_listing(room)
        images = self.request.FILES.getlist('images')
        for i, img in enumerate(images):
            RoomImage.objects.create(room=room, image=img, is_primary=False)


# ─────────────────────────── INQUIRIES ─────────────────────────

class SendInquiryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            room = Room.objects.get(pk=pk, status='approved')
        except Room.DoesNotExist:
            return Response({'error': 'Room not found.'}, status=status.HTTP_404_NOT_FOUND)
        if request.user.role != 'tenant':
            return Response({'error': 'Only tenants can send inquiries.'}, status=status.HTTP_403_FORBIDDEN)
        serializer = InquirySerializer(data={'room': pk, 'message': request.data.get('message', '')})
        if serializer.is_valid():
            inquiry = serializer.save(room=room, tenant=request.user)
            # Notify landlord by email
            send_mail(
                f'New Inquiry for: {room.title}',
                f'From: {request.user.full_name} ({request.user.email})\n\n{inquiry.message}',
                'noreply@rentdirect.com',
                [room.landlord.email],
                fail_silently=True,
            )
            return Response(InquirySerializer(inquiry).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LandlordInquiriesView(generics.ListAPIView):
    serializer_class = InquirySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Inquiry.objects.filter(room__landlord=self.request.user).select_related('tenant', 'room')


class ReplyInquiryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            inquiry = Inquiry.objects.get(pk=pk, room__landlord=request.user)
        except Inquiry.DoesNotExist:
            return Response({'error': 'Inquiry not found.'}, status=status.HTTP_404_NOT_FOUND)
        inquiry.reply = request.data.get('reply', '')
        inquiry.status = 'replied'
        inquiry.replied_at = timezone.now()
        inquiry.save()
        return Response(InquirySerializer(inquiry).data)


# ─────────────────────────── FAVORITES ─────────────────────────

class ToggleFavoriteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            room = Room.objects.get(pk=pk)
        except Room.DoesNotExist:
            return Response({'error': 'Room not found.'}, status=status.HTTP_404_NOT_FOUND)
        fav, created = FavoriteRoom.objects.get_or_create(tenant=request.user, room=room)
        if not created:
            fav.delete()
            return Response({'favorited': False})
        return Response({'favorited': True})


class FavoriteListView(generics.ListAPIView):
    serializer_class = FavoriteSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return FavoriteRoom.objects.filter(tenant=self.request.user).select_related('room')


# ─────────────────────────── ADMIN ─────────────────────────────

class IsAdminRole(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'admin'


class AdminRoomListView(generics.ListAPIView):
    serializer_class = RoomListSerializer
    permission_classes = [IsAdminRole]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    search_fields = ['title', 'location', 'city', 'landlord__email']
    queryset = Room.objects.all().select_related('landlord').prefetch_related('images')


class AdminRoomApproveView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        try:
            room = Room.objects.get(pk=pk)
        except Room.DoesNotExist:
            return Response({'error': 'Room not found.'}, status=status.HTTP_404_NOT_FOUND)
        action = request.data.get('action')  # 'approve' or 'flag'
        if action == 'approve':
            room.status = 'approved'
            room.is_suspicious = False
            room.suspicious_reason = ''
        elif action == 'flag':
            room.status = 'flagged'
            room.is_suspicious = True
            room.suspicious_reason = request.data.get('reason', 'Manually flagged by admin.')
        else:
            return Response({'error': 'Invalid action. Use "approve" or "flag".'}, status=status.HTTP_400_BAD_REQUEST)
        room.save()
        return Response({'message': f'Room {action}d successfully.', 'status': room.status})


class AdminUserListView(generics.ListAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAdminRole]
    filter_backends = [filters.SearchFilter]
    search_fields = ['email', 'full_name', 'role']
    queryset = User.objects.all().order_by('-date_joined')


class AdminUserTrustView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        try:
            user = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response({'error': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
        action = request.data.get('action')
        if action == 'verify':
            user.is_trusted_landlord = True
            user.trust_score = 100.0
        elif action == 'revoke':
            user.is_trusted_landlord = False
            user.trust_score = 50.0
        user.save()
        return Response(UserSerializer(user).data)


class AdminStatsView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        return Response({
            'total_users': User.objects.count(),
            'total_landlords': User.objects.filter(role='landlord').count(),
            'total_tenants': User.objects.filter(role='tenant').count(),
            'total_rooms': Room.objects.count(),
            'pending_rooms': Room.objects.filter(status='pending').count(),
            'approved_rooms': Room.objects.filter(status='approved').count(),
            'flagged_rooms': Room.objects.filter(status='flagged').count(),
            'suspicious_rooms': Room.objects.filter(is_suspicious=True).count(),
            'total_inquiries': Inquiry.objects.count(),
        })
