from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    # Auth
    path('auth/register/', views.RegisterView.as_view(), name='register'),
    path('auth/verify-otp/', views.VerifyOTPView.as_view(), name='verify-otp'),
    path('auth/login/', views.LoginView.as_view(), name='login'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('auth/profile/', views.ProfileView.as_view(), name='profile'),

    # Public rooms
    path('rooms/', views.RoomListView.as_view(), name='room-list'),
    path('rooms/<int:pk>/', views.RoomDetailView.as_view(), name='room-detail'),

    # Landlord room management
    path('landlord/rooms/', views.LandlordRoomListView.as_view(), name='landlord-rooms'),
    path('landlord/rooms/<int:pk>/', views.LandlordRoomDetailView.as_view(), name='landlord-room-detail'),
    path('landlord/inquiries/', views.LandlordInquiriesView.as_view(), name='landlord-inquiries'),
    path('landlord/inquiries/<int:pk>/reply/', views.ReplyInquiryView.as_view(), name='reply-inquiry'),

    # Tenant actions
    path('rooms/<int:pk>/inquire/', views.SendInquiryView.as_view(), name='send-inquiry'),
    path('rooms/<int:pk>/favorite/', views.ToggleFavoriteView.as_view(), name='toggle-favorite'),
    path('favorites/', views.FavoriteListView.as_view(), name='favorites'),

    # Admin
    path('admin-panel/rooms/', views.AdminRoomListView.as_view(), name='admin-rooms'),
    path('admin-panel/rooms/<int:pk>/approve/', views.AdminRoomApproveView.as_view(), name='admin-approve'),
    path('admin-panel/users/', views.AdminUserListView.as_view(), name='admin-users'),
    path('admin-panel/users/<int:pk>/trust/', views.AdminUserTrustView.as_view(), name='admin-trust'),
    path('admin-panel/stats/', views.AdminStatsView.as_view(), name='admin-stats'),
]
