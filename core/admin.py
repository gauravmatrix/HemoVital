from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import (
    CustomUser, UserProfile, HospitalProfile,
    Donation, Badge, UserBadge, Certificate,
    BloodRequest, BloodCamp, BloodStock,
    Notification, AIPredictionLog, ContactMessage, GlobalSetting,
    PasswordResetToken, LoginActivity, DonorAnalytics, HospitalAnalytics
)

# ============================================================================ #
# 1. ADMIN ACTIONS
# ============================================================================ #

@admin.action(description='✅ Mark selected hospitals as verified')
def make_verified(modeladmin, request, queryset):
    """Admin action to mark one or more hospitals as verified."""
    updated = queryset.update(is_verified=True, verification_date=timezone.now())
    modeladmin.message_user(request, f'{updated} hospital(s) successfully verified.')

@admin.action(description='📧 Mark selected messages as resolved')
def mark_resolved(modeladmin, request, queryset):
    """Mark contact messages as resolved."""
    updated = queryset.update(is_resolved=True, resolved_at=timezone.now())
    modeladmin.message_user(request, f'{updated} message(s) marked as resolved.')

@admin.action(description='🔔 Mark notifications as read')
def mark_notifications_read(modeladmin, request, queryset):
    """Mark notifications as read."""
    updated = queryset.update(is_read=True)
    modeladmin.message_user(request, f'{updated} notification(s) marked as read.')

@admin.action(description='🩸 Update low stock status')
def update_stock_status(modeladmin, request, queryset):
    """Update low stock status for selected blood stocks."""
    for stock in queryset:
        stock.check_stock_level()
    modeladmin.message_user(request, f'Stock status updated for {queryset.count()} item(s).')

@admin.action(description='📊 Recalculate analytics')
def recalculate_analytics(modeladmin, request, queryset):
    """Recalculate analytics for selected donors/hospitals."""
    for analytics in queryset:
        if hasattr(analytics, 'donor'):
            analytics.update_engagement_score()
        else:
            analytics.update_analytics()
    modeladmin.message_user(request, f'Analytics recalculated for {queryset.count()} record(s).')

# ============================================================================ #
# 2. AUTHENTICATION & PROFILE ADMINS
# ============================================================================ #

class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'User Profile'
    fields = ('gender', 'date_of_birth', 'blood_group', 'contact_number', 'city', 'state', 'profile_photo')
    readonly_fields = ('profile_completion_score',)

class HospitalProfileInline(admin.StackedInline):
    model = HospitalProfile
    can_delete = False
    verbose_name_plural = 'Hospital Profile'
    fields = ('hospital_name', 'hospital_reg_id', 'contact_number', 'city', 'state', 'is_verified')
    readonly_fields = ('verification_date',)

class CustomUserAdmin(UserAdmin):
    """Custom admin for the CustomUser model."""
    model = CustomUser
    list_display = ('email', 'username', 'role', 'hemo_id', 'is_active', 'is_staff', 'last_login')
    list_filter = ('role', 'is_staff', 'is_active', 'created_at')
    search_fields = ('email', 'username', 'hemo_id', 'first_name', 'last_name')
    ordering = ('-created_at',)
    readonly_fields = ('hemo_id', 'last_login', 'date_joined', 'created_at')
    
    fieldsets = UserAdmin.fieldsets + (
        ('HemoVital Information', {
            'fields': ('role', 'hemo_id', 'is_email_verified', 'last_login_ip', 'created_at')
        }),
    )
    
    def get_inlines(self, request, obj=None):
        if obj and obj.role == CustomUser.Role.DONOR:
            return [UserProfileInline]
        elif obj and obj.role == CustomUser.Role.HOSPITAL:
            return [HospitalProfileInline]
        return []

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user_email', 'full_name', 'blood_group', 'city', 'is_available', 'profile_completion', 'total_donations')
    list_filter = ('blood_group', 'gender', 'city', 'state', 'is_available')
    search_fields = ('user__email', 'user__username', 'contact_number', 'city', 'state')
    readonly_fields = ('profile_completion_score', 'total_donations', 'latitude', 'longitude')
    list_per_page = 50
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'Email'
    
    def full_name(self, obj):
        return obj.user.get_full_name()
    full_name.short_description = 'Full Name'
    
    def profile_completion(self, obj):
        return f"{obj.profile_completion_score}%"
    profile_completion.short_description = 'Profile Complete'

@admin.register(HospitalProfile)
class HospitalProfileAdmin(admin.ModelAdmin):
    list_display = ('hospital_name', 'admin_name', 'city', 'contact_number', 'is_verified', 'verification_status')
    list_filter = ('is_verified', 'state', 'city')
    search_fields = ('hospital_name', 'hospital_reg_id', 'user__email', 'admin_full_name', 'city')
    readonly_fields = ('user', 'verification_date', 'latitude', 'longitude')
    actions = [make_verified]
    list_per_page = 50
    
    def admin_name(self, obj):
        return obj.admin_full_name
    admin_name.short_description = 'Admin Name'
    
    def verification_status(self, obj):
        if obj.is_verified:
            return format_html('<span style="color: green;">✅ Verified</span>')
        return format_html('<span style="color: orange;">⏳ Pending</span>')
    verification_status.short_description = 'Status'

# ============================================================================ #
# 3. DONOR-RELATED ADMINS
# ============================================================================ #

@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    list_display = ('donor_name', 'hospital_name', 'blood_group', 'units_donated', 'donation_date', 'status_badge', 'created_at')
    list_filter = ('status', 'blood_group', 'donation_date', 'created_at')
    search_fields = ('donor__email', 'donor__username', 'hospital__hospitalprofile__hospital_name')
    readonly_fields = ('created_at', 'updated_at')
    list_per_page = 50
    date_hierarchy = 'donation_date'
    
    def donor_name(self, obj):
        return obj.donor.get_full_name()
    donor_name.short_description = 'Donor'
    
    def hospital_name(self, obj):
        return obj.hospital.hospitalprofile.hospital_name
    hospital_name.short_description = 'Hospital'
    
    def status_badge(self, obj):
        colors = {
            'Pending': 'orange',
            'Confirmed': 'blue', 
            'Completed': 'green',
            'Rejected': 'red'
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="background: {}; color: white; padding: 2px 8px; border-radius: 12px; font-size: 12px;">{}</span>',
            color, obj.status
        )
    status_badge.short_description = 'Status'

@admin.register(Badge)
class BadgeAdmin(admin.ModelAdmin):
    list_display = ('name', 'level', 'required_donations', 'points_reward')
    list_filter = ('level',)
    search_fields = ('name', 'description')
    list_per_page = 20

@admin.register(UserBadge)
class UserBadgeAdmin(admin.ModelAdmin):
    list_display = ('user', 'badge', 'level', 'date_awarded')
    list_filter = ('badge__level', 'date_awarded')
    search_fields = ('user__email', 'badge__name')
    autocomplete_fields = ('user', 'badge')
    readonly_fields = ('date_awarded',)
    
    def level(self, obj):
        return obj.badge.level
    level.short_description = 'Level'

@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ('certificate_id', 'donation', 'donor_name', 'generated_on')
    search_fields = ('certificate_id', 'donation__donor__email')
    readonly_fields = ('certificate_id', 'generated_on')
    list_per_page = 30
    
    def donor_name(self, obj):
        return obj.donation.donor.get_full_name()
    donor_name.short_description = 'Donor'

# ============================================================================ #
# 4. HOSPITAL-RELATED ADMINS
# ============================================================================ #

@admin.register(BloodRequest)
class BloodRequestAdmin(admin.ModelAdmin):
    list_display = ('hospital_name', 'patient_name', 'blood_group', 'urgency_badge', 'units_required', 'fulfillment', 'is_active', 'created_at')
    list_filter = ('urgency', 'blood_group', 'is_active', 'created_at')
    search_fields = ('patient_name', 'hospital__hospitalprofile__hospital_name', 'contact_number')
    readonly_fields = ('created_at', 'updated_at', 'total_responses', 'confirmed_donations', 'fulfillment_percentage')
    list_per_page = 50
    date_hierarchy = 'created_at'
    
    def hospital_name(self, obj):
        return obj.hospital.hospitalprofile.hospital_name
    hospital_name.short_description = 'Hospital'
    
    def urgency_badge(self, obj):
        colors = {
            'Critical': 'red',
            'Urgent': 'orange', 
            'Normal': 'green'
        }
        color = colors.get(obj.urgency, 'gray')
        return format_html(
            '<span style="background: {}; color: white; padding: 2px 8px; border-radius: 12px; font-size: 12px;">{}</span>',
            color, obj.urgency
        )
    urgency_badge.short_description = 'Urgency'
    
    def fulfillment(self, obj):
        return f"{obj.fulfillment_percentage}%"
    fulfillment.short_description = 'Fulfilled'

@admin.register(BloodCamp)
class BloodCampAdmin(admin.ModelAdmin):
    list_display = ('title', 'hospital_name', 'venue_city', 'start_datetime', 'expected_donors', 'actual_donors', 'participation_rate', 'is_active')
    list_filter = ('is_active', 'start_datetime')
    search_fields = ('title', 'organized_by__hospitalprofile__hospital_name', 'venue')
    readonly_fields = ('created_at',)
    list_per_page = 30
    
    def hospital_name(self, obj):
        return obj.organized_by.hospitalprofile.hospital_name
    hospital_name.short_description = 'Hospital'
    
    def venue_city(self, obj):
        # Extract city from venue (simple implementation)
        return obj.venue.split(',')[-1].strip() if ',' in obj.venue else obj.venue
    venue_city.short_description = 'City'
    
    def participation_rate(self, obj):
        if obj.expected_donors > 0:
            rate = (obj.actual_donors / obj.expected_donors) * 100
            return f"{rate:.1f}%"
        return "0%"
    participation_rate.short_description = 'Participation'

@admin.register(BloodStock)
class BloodStockAdmin(admin.ModelAdmin):
    list_display = ('hospital_name', 'blood_group', 'units_available', 'minimum_threshold', 'stock_status', 'last_updated')
    list_filter = ('blood_group', 'is_low_stock', 'last_updated')
    search_fields = ('hospital__hospitalprofile__hospital_name',)
    readonly_fields = ('last_updated', 'is_low_stock')
    actions = [update_stock_status]
    list_per_page = 50
    
    def hospital_name(self, obj):
        return obj.hospital.hospitalprofile.hospital_name
    hospital_name.short_description = 'Hospital'
    
    def stock_status(self, obj):
        if obj.is_low_stock:
            return format_html('<span style="color: red;">🔴 LOW STOCK</span>')
        return format_html('<span style="color: green;">🟢 OK</span>')
    stock_status.short_description = 'Status'

# ============================================================================ #
# 5. ANALYTICS & REPORTING ADMINS
# ============================================================================ #

@admin.register(DonorAnalytics)
class DonorAnalyticsAdmin(admin.ModelAdmin):
    list_display = ('donor_email', 'total_donations', 'response_rate', 'engagement_score', 'last_activity')
    list_filter = ('total_donations',)
    search_fields = ('donor__email', 'donor__username')
    readonly_fields = ('total_donations', 'total_lives_saved', 'response_rate', 'avg_response_time', 'engagement_score', 'last_activity')
    actions = [recalculate_analytics]
    
    def donor_email(self, obj):
        return obj.donor.email
    donor_email.short_description = 'Donor'

@admin.register(HospitalAnalytics)
class HospitalAnalyticsAdmin(admin.ModelAdmin):
    list_display = ('hospital_name', 'total_requests', 'fulfilled_requests', 'fulfillment_rate', 'total_donors_engaged', 'last_updated')
    list_filter = ('fulfillment_rate',)
    search_fields = ('hospital__hospitalprofile__hospital_name',)
    readonly_fields = ('total_requests', 'fulfilled_requests', 'fulfillment_rate', 'avg_response_time', 'total_donors_engaged', 'last_updated')
    actions = [recalculate_analytics]
    
    def hospital_name(self, obj):
        return obj.hospital.hospitalprofile.hospital_name
    hospital_name.short_description = 'Hospital'
    
    def fulfillment_rate(self, obj):
        return f"{obj.fulfillment_rate:.1f}%"
    fulfillment_rate.short_description = 'Fulfillment Rate'

# ============================================================================ #
# 6. NOTIFICATION & AI ADMINS
# ============================================================================ #

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('recipient_email', 'notification_type', 'message_preview', 'is_read_badge', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('recipient__email', 'message')
    readonly_fields = ('created_at',)
    actions = [mark_notifications_read]
    list_per_page = 50
    
    def recipient_email(self, obj):
        return obj.recipient.email
    recipient_email.short_description = 'Recipient'
    
    def message_preview(self, obj):
        return obj.message[:50] + '...' if len(obj.message) > 50 else obj.message
    message_preview.short_description = 'Message'
    
    def is_read_badge(self, obj):
        if obj.is_read:
            return format_html('<span style="color: green;">✅ Read</span>')
        return format_html('<span style="color: orange;">📨 Unread</span>')
    is_read_badge.short_description = 'Status'

@admin.register(AIPredictionLog)
class AIPredictionLogAdmin(admin.ModelAdmin):
    list_display = ('prediction_type', 'target_user_email', 'confidence_score', 'timestamp')
    list_filter = ('prediction_type', 'timestamp')
    search_fields = ('target_user__email', 'prediction_type')
    readonly_fields = ('prediction_type', 'target_user', 'input_data', 'output_data', 'confidence_score', 'timestamp')
    
    def target_user_email(self, obj):
        return obj.target_user.email if obj.target_user else 'System'
    target_user_email.short_description = 'Target User'

# ============================================================================ #
# 7. SECURITY & PASSWORD RESET ADMINS
# ============================================================================ #

@admin.register(PasswordResetToken)
class PasswordResetTokenAdmin(admin.ModelAdmin):
    list_display = ('user_email', 'token_preview', 'created_at', 'expires_at', 'is_used', 'is_valid')
    list_filter = ('is_used', 'created_at')
    search_fields = ('user__email', 'token')
    readonly_fields = ('token', 'created_at', 'expires_at')
    list_per_page = 30
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User'
    
    def token_preview(self, obj):
        return obj.token[:20] + '...' if len(obj.token) > 20 else obj.token
    token_preview.short_description = 'Token'
    
    def is_valid(self, obj):
        return obj.is_valid()
    is_valid.boolean = True
    is_valid.short_description = 'Is Valid'

@admin.register(LoginActivity)
class LoginActivityAdmin(admin.ModelAdmin):
    list_display = ('user_email', 'login_time', 'ip_address', 'success_badge', 'user_agent_preview')
    list_filter = ('success', 'login_time')
    search_fields = ('user__email', 'ip_address')
    readonly_fields = ('user', 'login_time', 'ip_address', 'user_agent', 'success')
    list_per_page = 50
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User'
    
    def success_badge(self, obj):
        if obj.success:
            return format_html('<span style="color: green;">✅ Success</span>')
        return format_html('<span style="color: red;">❌ Failed</span>')
    success_badge.short_description = 'Status'
    
    def user_agent_preview(self, obj):
        return obj.user_agent[:50] + '...' if obj.user_agent and len(obj.user_agent) > 50 else obj.user_agent
    user_agent_preview.short_description = 'User Agent'

# ============================================================================ #
# 8. OTHER CORE & GLOBAL ADMINS
# ============================================================================ #

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'subject_preview', 'submitted_at', 'is_resolved_badge', 'resolved_at')
    list_filter = ('is_resolved', 'submitted_at')
    search_fields = ('name', 'email', 'subject', 'message')
    readonly_fields = ('name', 'email', 'subject', 'message', 'submitted_at')
    actions = [mark_resolved]
    list_per_page = 30
    
    def subject_preview(self, obj):
        return obj.subject[:50] + '...' if len(obj.subject) > 50 else obj.subject
    subject_preview.short_description = 'Subject'
    
    def is_resolved_badge(self, obj):
        if obj.is_resolved:
            return format_html('<span style="color: green;">✅ Resolved</span>')
        return format_html('<span style="color: orange;">📨 Pending</span>')
    is_resolved_badge.short_description = 'Status'

@admin.register(GlobalSetting)
class GlobalSettingAdmin(admin.ModelAdmin):
    list_display = ('donation_gap_days', 'default_search_radius_km', 'max_requests_per_day', 'system_maintenance')
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False

# ============================================================================ #
# REGISTRATION
# ============================================================================ #

# Register the CustomUser model with its custom admin class
admin.site.register(CustomUser, CustomUserAdmin)

# ============================================================================ #
# ADMIN SITE CONFIGURATION
# ============================================================================ #

admin.site.site_header = "HemoVital Administration"
admin.site.site_title = "HemoVital Admin Portal"
admin.site.index_title = "Welcome to HemoVital Administration"

# Custom admin ordering
def get_app_list(self, request):
    app_dict = self._build_app_dict(request)
    
    # Custom ordering of apps
    app_ordering = {
        'core': 1,
        'auth': 2, 
    }
    
    app_list = sorted(app_dict.values(), key=lambda x: app_ordering.get(x['app_label'], 999))
    
    # Custom ordering of models within core app
    for app in app_list:
        if app['app_label'] == 'core':
            model_ordering = {
                'CustomUser': 1,
                'UserProfile': 2,
                'HospitalProfile': 3,
                'Donation': 4,
                'BloodRequest': 5,
                'BloodStock': 6,
                'BloodCamp': 7,
                'Notification': 8,
                'ContactMessage': 9,
                'DonorAnalytics': 10,
                'HospitalAnalytics': 11,
                'Badge': 12,
                'UserBadge': 13,
                'Certificate': 14,
                'AIPredictionLog': 15,
                'PasswordResetToken': 16,
                'LoginActivity': 17,
                'GlobalSetting': 18,
            }
            app['models'].sort(key=lambda x: model_ordering.get(x['object_name'], 999))
    
    return app_list

admin.AdminSite.get_app_list = get_app_list