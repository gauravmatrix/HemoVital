from django.urls import path
from django.conf import settings
from . import views
from django.conf.urls.static import static
from .views import (
    # 1. Public & Core Views
    IndexView,
    AboutView,
    ContactView,

    # 2. Authentication & Registration Views
    CustomLoginView,
    CustomLogoutView,
    RegistrationView,
    UserRegisterView,
    HospitalRegisterView,

    # 3. Password Reset Views
    CustomPasswordResetView,
    CustomPasswordResetDoneView,
    CustomPasswordResetConfirmView,
    CustomPasswordResetCompleteView,

    # 4. Central Dashboard Redirector
    DashboardRedirectView,

    # 5. Donor-Specific Views
    DonorDashboardView,
    DonorProfileView,
    SettingsView,
    DonationHistoryView,
    LeaderboardView,
    NearbyRequestsView,
    RespondToRequestView,
    DonorAnalyticsView,

    # 6. Hospital-Specific Views
    HospitalDashboardView,
    BloodRequestCreateView,
    BloodCampCreateView,
    ManageRequestsView,
    BloodStockView,
    HospitalProfileView,
    UpdateDonationStatusView,
    HospitalAnalyticsView,

    # 7. Utility Views
    ChatbotPageView,  
    ChatbotAPIView,
    MarkNotificationReadView,
    ClearNotificationsView,
    AIDonorMatchingView,
    BloodDemandPredictionView,
    DonorRetentionAnalyticsView,
    AIAnalyticsDashboardView,

)

app_name = 'core'

urlpatterns = [
    # ==========================================
    # 1. Public & Core URLs
    # ==========================================
    path('', IndexView.as_view(), name='home'),
    path('about/', AboutView.as_view(), name='about'),
    path('contact/', ContactView.as_view(), name='contact'),

    # ==========================================
    # 2. Authentication & Registration URLs
    # ==========================================
    path('login/', CustomLoginView.as_view(), name='login'),
    path('logout/', CustomLogoutView.as_view(), name='logout'),
    path('register/', RegistrationView.as_view(), name='register'),
    path('register/user/', UserRegisterView.as_view(), name='user_register'),
    path('register/hospital/', HospitalRegisterView.as_view(), name='hospital_register'),
    
    # ==========================================
    # 3. Password Reset URLs
    # ==========================================
    path('password-reset/', CustomPasswordResetView.as_view(), name='password_reset'),
    path('password-reset/done/', CustomPasswordResetDoneView.as_view(), name='password_reset_done'),
    path('password-reset/confirm/<uidb64>/<token>/', CustomPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('password-reset/complete/', CustomPasswordResetCompleteView.as_view(), name='password_reset_complete'),
    
    # ==========================================
    # 4. Central Dashboard Redirector
    # ==========================================
    path('dashboard/', DashboardRedirectView.as_view(), name='dashboard_redirect'),
    
    # ==========================================
    # 5. Donor-Specific URLs
    # ==========================================
    path('donor/dashboard/', DonorDashboardView.as_view(), name='donor_dashboard'),
    path('donor/profile/', DonorProfileView.as_view(), name='donor_profile'),
    path('donor/settings/', SettingsView.as_view(), name='donor_settings'),
    path('donor/history/', DonationHistoryView.as_view(), name='donation_history'),
    path('donor/leaderboard/', LeaderboardView.as_view(), name='leaderboard'),
    path('donor/requests/', NearbyRequestsView.as_view(), name='nearby_requests'),
    path('donor/analytics/', DonorAnalyticsView.as_view(), name='donor_analytics'),
    path('respond/', RespondToRequestView.as_view(), name='respond_to_request'),

    # ==========================================
    # 6. Hospital-Specific URLs
    # ==========================================
    path('hospital/dashboard/', HospitalDashboardView.as_view(), name='hospital_dashboard'),
    path('hospital/request/create/', BloodRequestCreateView.as_view(), name='create_request'),
    path('hospital/camp/create/', BloodCampCreateView.as_view(), name='create_camp'),
    path('hospital/request/manage/', ManageRequestsView.as_view(), name='manage_request'),
    path('hospital/stock/', BloodStockView.as_view(), name='blood_stock'),
    path('hospital/profile/', HospitalProfileView.as_view(), name='hospital_profile'),
    path('hospital/analytics/', HospitalAnalyticsView.as_view(), name='hospital_analytics'),
    path('hospital/donation/<int:donation_id>/update/', UpdateDonationStatusView.as_view(), name='update_donation_status'),
    # AI Analytics URLs
    path('hospital/ai/analytics/', AIAnalyticsDashboardView.as_view(), name='ai_analytics_dashboard'),
    path('hospital/ai/matching/<int:request_id>/', AIDonorMatchingView.as_view(), name='ai_donor_matching'),
    path('hospital/ai/demand-prediction/', BloodDemandPredictionView.as_view(), name='blood_demand_prediction'),
    path('hospital/ai/donor-retention/', DonorRetentionAnalyticsView.as_view(), name='donor_retention_analytics'),

    # ==========================================
    # 7. Notification & Utility URLs
    # ==========================================
    path('notifications/<int:notification_id>/mark-read/', MarkNotificationReadView.as_view(), name='mark_notification_read'),
    path('notifications/clear/', ClearNotificationsView.as_view(), name='clear_notifications'),
    
    # ==========================================
    # 8. Chatbot URL
    # ==========================================
# Add chatbot URL
    path('chatbot/', views.ChatbotPageView.as_view(), name='chatbot'),
    path('chatbot/api/', views.ChatbotAPIView.as_view(), name='chatbot_api'),  # ✅ This is the API endpoint


] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Add static files in development
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)