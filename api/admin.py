from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Room, RoomImage, Inquiry, FavoriteRoom


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ['email', 'full_name', 'role', 'is_verified', 'is_trusted_landlord', 'trust_score']
    list_filter = ['role', 'is_verified', 'is_trusted_landlord']
    search_fields = ['email', 'full_name']
    ordering = ['-date_joined']
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('full_name', 'phone', 'profile_picture')}),
        ('Role & Verification', {'fields': ('role', 'is_verified', 'is_trusted_landlord', 'trust_score')}),
        ('OTP', {'fields': ('otp', 'otp_expiry')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'full_name', 'role', 'password1', 'password2'),
        }),
    )


class RoomImageInline(admin.TabularInline):
    model = RoomImage
    extra = 1


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ['title', 'landlord', 'price', 'location', 'status', 'is_suspicious', 'created_at']
    list_filter = ['status', 'is_suspicious', 'is_available', 'room_type']
    search_fields = ['title', 'location', 'city', 'landlord__email']
    inlines = [RoomImageInline]
    actions = ['approve_rooms', 'flag_rooms']

    def approve_rooms(self, request, queryset):
        queryset.update(status='approved', is_suspicious=False)
    approve_rooms.short_description = 'Approve selected rooms'

    def flag_rooms(self, request, queryset):
        queryset.update(status='flagged', is_suspicious=True)
    flag_rooms.short_description = 'Flag selected rooms as suspicious'


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ['room', 'tenant', 'status', 'created_at']
    list_filter = ['status']
    search_fields = ['room__title', 'tenant__email']


@admin.register(FavoriteRoom)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['tenant', 'room', 'added_at']
