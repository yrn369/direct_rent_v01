from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Room, RoomImage, Inquiry, FavoriteRoom

User = get_user_model()


class UserRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['email', 'full_name', 'phone', 'role', 'password', 'password2']

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError({'password': 'Passwords do not match.'})
        if data.get('role') == 'admin':
            raise serializers.ValidationError({'role': 'Cannot register as admin.'})
        return data

    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'full_name', 'phone', 'role', 'is_verified',
                  'is_trusted_landlord', 'trust_score', 'date_joined', 'profile_picture']
        read_only_fields = ['id', 'is_verified', 'is_trusted_landlord', 'trust_score', 'date_joined']


class UserPublicSerializer(serializers.ModelSerializer):
    """Public landlord info exposed on room detail page."""
    class Meta:
        model = User
        fields = ['id', 'full_name', 'email', 'phone', 'is_trusted_landlord', 'trust_score']


class RoomImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = RoomImage
        fields = ['id', 'image', 'image_url', 'is_primary']

    def get_image_url(self, obj):
        request = self.context.get('request')
        if obj.image and request:
            return request.build_absolute_uri(obj.image.url)
        return None


class RoomListSerializer(serializers.ModelSerializer):
    landlord_name = serializers.CharField(source='landlord.full_name', read_only=True)
    is_landlord_trusted = serializers.BooleanField(source='landlord.is_trusted_landlord', read_only=True)
    primary_image = serializers.SerializerMethodField()
    inquiry_count = serializers.SerializerMethodField()

    class Meta:
        model = Room
        fields = ['id', 'title', 'price', 'location', 'city', 'room_type', 'facilities',
                  'is_available', 'status', 'is_suspicious', 'landlord_name',
                  'is_landlord_trusted', 'primary_image', 'inquiry_count', 'created_at']

    def get_primary_image(self, obj):
        request = self.context.get('request')
        img = obj.images.filter(is_primary=True).first() or obj.images.first()
        if img and request:
            return request.build_absolute_uri(img.image.url)
        return None

    def get_inquiry_count(self, obj):
        return obj.inquiries.count()


class RoomDetailSerializer(serializers.ModelSerializer):
    landlord = UserPublicSerializer(read_only=True)
    images = RoomImageSerializer(many=True, read_only=True)
    is_favorited = serializers.SerializerMethodField()
    inquiry_count = serializers.IntegerField(source='inquiries.count', read_only=True)

    class Meta:
        model = Room
        fields = '__all__'

    def get_is_favorited(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return FavoriteRoom.objects.filter(tenant=request.user, room=obj).exists()
        return False


class RoomCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = ['title', 'description', 'price', 'location', 'city', 'latitude',
                  'longitude', 'phone', 'facilities', 'room_type', 'is_available']


class InquirySerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source='tenant.full_name', read_only=True)
    tenant_email = serializers.CharField(source='tenant.email', read_only=True)
    room_title = serializers.CharField(source='room.title', read_only=True)

    class Meta:
        model = Inquiry
        fields = ['id', 'room', 'room_title', 'tenant', 'tenant_name', 'tenant_email',
                  'message', 'reply', 'status', 'created_at', 'replied_at']
        read_only_fields = ['id', 'tenant', 'status', 'reply', 'replied_at', 'created_at']


class FavoriteSerializer(serializers.ModelSerializer):
    room = RoomListSerializer(read_only=True)

    class Meta:
        model = FavoriteRoom
        fields = ['id', 'room', 'added_at']
