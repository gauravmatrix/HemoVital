from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils.translation import gettext_lazy as _
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
import uuid

# ============================================================================ #
# 1. AUTHENTICATION & PROFILE MODELS
# ============================================================================ #

class CustomUserManager(BaseUserManager):
    def create_user(self, email, password, **extra_fields):
        if not email: raise ValueError(_('The Email must be set'))
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('role', CustomUser.Role.ADMIN)
        if not extra_fields.get('is_staff'): raise ValueError(_('Superuser must have is_staff=True.'))
        if not extra_fields.get('is_superuser'): raise ValueError(_('Superuser must have is_superuser=True.'))
        return self.create_user(email, password, **extra_fields)

class CustomUser(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"; DONOR = "DONOR", "Donor"; HOSPITAL = "HOSPITAL", "Hospital"
    
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(_('email address'), unique=True)
    role = models.CharField(max_length=50, choices=Role.choices, default=Role.DONOR)
    hemo_id = models.CharField(max_length=20, unique=True, blank=True, null=True, editable=False)
    is_email_verified = models.BooleanField(default=False)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']
    objects = CustomUserManager()

    def save(self, *args, **kwargs):
        if not self.hemo_id:
            prefix = "HV-HOS-" if self.role == self.Role.HOSPITAL else "HV-USR-"
            self.hemo_id = prefix + str(uuid.uuid4().hex)[:8].upper()
        super().save(*args, **kwargs)
    
    def get_full_name(self):
        if self.role == self.Role.HOSPITAL and hasattr(self, 'hospitalprofile'):
            return self.hospitalprofile.hospital_name
        return f"{self.first_name} {self.last_name}".strip()
    
    def __str__(self): 
        return f"{self.email} ({self.get_role_display()})"

class UserProfile(models.Model):
    class BloodGroup(models.TextChoices):
        A_POSITIVE = 'A+', 'A+'; A_NEGATIVE = 'A-', 'A-'; B_POSITIVE = 'B+', 'B+'; B_NEGATIVE = 'B-', 'B-';
        O_POSITIVE = 'O+', 'O+'; O_NEGATIVE = 'O-', 'O-'; AB_POSITIVE = 'AB+', 'AB+'; AB_NEGATIVE = 'AB-', 'AB-'
    
    class Gender(models.TextChoices):
        MALE = 'Male', 'Male'; FEMALE = 'Female', 'Female'; OTHER = 'Other', 'Other'
    
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, primary_key=True, related_name='userprofile')
    gender = models.CharField(max_length=10, choices=Gender.choices, null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    weight = models.PositiveIntegerField(null=True, blank=True, help_text="Weight in Kgs")
    blood_group = models.CharField(max_length=3, choices=BloodGroup.choices, null=True, blank=True)
    contact_number = models.CharField(max_length=15, null=True, blank=True)
    address = models.TextField(null=True, blank=True)
    city = models.CharField(max_length=100, null=True, blank=True)
    state = models.CharField(max_length=100, null=True, blank=True)
    pincode = models.CharField(max_length=6, null=True, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    profile_photo = models.ImageField(upload_to='profile_photos/', default='profile_photos/default.png')
    last_donation_date = models.DateField(null=True, blank=True)
    total_donations = models.PositiveIntegerField(default=0)
    is_available = models.BooleanField(default=True)
    availability_radius = models.PositiveIntegerField(default=10, help_text="Radius in KM")
    email_notifications_enabled = models.BooleanField(default=True)
    sms_notifications_enabled = models.BooleanField(default=False)
    profile_completion_score = models.PositiveIntegerField(default=0)
    
    def calculate_profile_score(self):
        """Calculate profile completion percentage"""
        fields = ['gender', 'date_of_birth', 'blood_group', 'contact_number', 'address', 'city', 'state']
        completed = sum(1 for field in fields if getattr(self, field))
        self.profile_completion_score = int((completed / len(fields)) * 100)
    
    def save(self, *args, **kwargs):
        self.calculate_profile_score()
        super().save(*args, **kwargs)
    
    def is_eligible_to_donate(self):
        """Check if donor is eligible to donate"""
        if not self.last_donation_date:
            return True
        gap_days = (timezone.now().date() - self.last_donation_date).days
        return gap_days >= 90
    
    def __str__(self): 
        return f"Donor: {self.user.email}"

class HospitalProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, primary_key=True, related_name='hospitalprofile')
    admin_full_name = models.CharField(max_length=255)
    admin_gender = models.CharField(max_length=10, choices=UserProfile.Gender.choices)
    admin_dob = models.DateField()
    admin_designation = models.CharField(max_length=100)
    hospital_name = models.CharField(max_length=255)
    hospital_reg_id = models.CharField(max_length=100, unique=True)
    hospital_logo = models.ImageField(upload_to='hospital_logos/', default='hospital_logos/default.png')
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=6)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    contact_number = models.CharField(max_length=15)
    website = models.URLField(blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    verification_date = models.DateTimeField(null=True, blank=True)
    
    def __str__(self): 
        return f"Hospital: {self.hospital_name}"

# ============================================================================ #
# 2. DONOR-RELATED MODELS
# ============================================================================ #

class Donation(models.Model):
    class DonationStatus(models.TextChoices):
        PENDING = 'Pending', 'Pending'
        CONFIRMED = 'Confirmed', 'Confirmed'
        REJECTED = 'Rejected', 'Rejected'
        COMPLETED = 'Completed', 'Completed'

    donor = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='donations')
    hospital = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='hospital_donations')
    blood_request = models.ForeignKey('BloodRequest', on_delete=models.SET_NULL, null=True, blank=True)
    units_donated = models.PositiveIntegerField(default=1)
    donation_date = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=10, choices=DonationStatus.choices, default=DonationStatus.PENDING)
    blood_group = models.CharField(max_length=3, choices=UserProfile.BloodGroup.choices)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.blood_group and self.donor.userprofile.blood_group:
            self.blood_group = self.donor.userprofile.blood_group
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.donor.get_full_name()} - {self.units_donated} units - {self.status}"

class Badge(models.Model):
    class BadgeLevel(models.TextChoices):
        BRONZE = 'Bronze', 'Bronze'
        SILVER = 'Silver', 'Silver' 
        GOLD = 'Gold', 'Gold'
        PLATINUM = 'Platinum', 'Platinum'
    
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField()
    icon_class = models.CharField(max_length=50)
    level = models.CharField(max_length=10, choices=BadgeLevel.choices, default=BadgeLevel.BRONZE)
    required_donations = models.PositiveIntegerField(default=1)
    points_reward = models.PositiveIntegerField(default=10)
    
    def __str__(self): 
        return f"{self.level} - {self.name}"

class UserBadge(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='user_badges')
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE)
    date_awarded = models.DateTimeField(auto_now_add=True)
    
    class Meta: 
        unique_together = ('user', 'badge')
        ordering = ['-date_awarded']
    
    def __str__(self): 
        return f"{self.user.username} - {self.badge.name}"

class Certificate(models.Model):
    donation = models.OneToOneField(Donation, on_delete=models.CASCADE, related_name='certificate')
    certificate_id = models.CharField(max_length=50, unique=True)
    generated_on = models.DateTimeField(auto_now_add=True)
    file_path = models.FileField(upload_to='certificates/')
    qr_code = models.ImageField(upload_to='qr_codes/', null=True, blank=True)
    
    def __str__(self): 
        return f"Certificate: {self.certificate_id}"

# ============================================================================ #
# 3. HOSPITAL-RELATED MODELS
# ============================================================================ #

class BloodRequest(models.Model):
    class UrgencyLevel(models.TextChoices):
        CRITICAL = 'Critical', 'Critical (Within 2 hours)'
        URGENT = 'Urgent', 'Urgent (Within 6 hours)'
        NORMAL = 'Normal', 'Normal (24 hours)'
    
    hospital = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='blood_requests')
    patient_name = models.CharField(max_length=150)
    patient_age = models.PositiveIntegerField()
    blood_group = models.CharField(max_length=3, choices=UserProfile.BloodGroup.choices)
    units_required = models.PositiveIntegerField(default=1)
    urgency = models.CharField(max_length=20, choices=UrgencyLevel.choices, default=UrgencyLevel.NORMAL)
    family_member_name = models.CharField(max_length=150)
    contact_number = models.CharField(max_length=15)
    address = models.TextField()
    notes = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    expires_on = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Response tracking
    total_responses = models.PositiveIntegerField(default=0)
    confirmed_donations = models.PositiveIntegerField(default=0)
    fulfillment_percentage = models.PositiveIntegerField(default=0)

    def update_fulfillment(self):
        """Update fulfillment percentage"""
        confirmed_units = Donation.objects.filter(
            blood_request=self, 
            status=Donation.DonationStatus.CONFIRMED
        ).aggregate(total=models.Sum('units_donated'))['total'] or 0
        
        if self.units_required > 0:
            self.fulfillment_percentage = min(100, int((confirmed_units / self.units_required) * 100))
        
        if confirmed_units >= self.units_required:
            self.is_active = False
        
        self.save()
    
    def __str__(self):
        return f"{self.blood_group} Request - {self.hospital.hospitalprofile.hospital_name}"

class BloodCamp(models.Model):
    organized_by = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='camps')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    venue = models.TextField()
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    expected_donors = models.PositiveIntegerField(default=0)
    actual_donors = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self): 
        return f"Camp: {self.title}"

class BloodStock(models.Model):
    hospital = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='blood_stock')
    blood_group = models.CharField(max_length=3, choices=UserProfile.BloodGroup.choices)
    units_available = models.PositiveIntegerField(default=0)
    units_used = models.PositiveIntegerField(default=0)
    minimum_threshold = models.PositiveIntegerField(default=5)
    last_updated = models.DateTimeField(auto_now=True)
    is_low_stock = models.BooleanField(default=False)

    class Meta:
        unique_together = ('hospital', 'blood_group')

    def check_stock_level(self):
        """Check if stock is below threshold"""
        self.is_low_stock = self.units_available < self.minimum_threshold
        self.save()
    
    def __str__(self):
        status = "LOW" if self.is_low_stock else "OK"
        return f"{self.hospital.hospitalprofile.hospital_name} - {self.blood_group}: {self.units_available} ({status})"

# ============================================================================ #
# 4. NOTIFICATION & AI MODELS
# ============================================================================ #

class Notification(models.Model):
    class NotificationType(models.TextChoices):
        BLOOD_REQUEST = 'BLOOD_REQUEST', 'New Blood Request'
        REQUEST_UPDATE = 'REQUEST_UPDATE', 'Request Status Update'
        DONATION_CONFIRMED = 'DONATION_CONFIRMED', 'Donation Confirmed'
        BADGE_UNLOCKED = 'BADGE_UNLOCKED', 'Badge Unlocked'
        CAMP_ALERT = 'CAMP_ALERT', 'New Blood Camp'
        LOW_STOCK_ALERT = 'LOW_STOCK_ALERT', 'Low Stock Alert'
        SYSTEM_ALERT = 'SYSTEM_ALERT', 'System Alert'
    
    recipient = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField()
    notification_type = models.CharField(max_length=50, choices=NotificationType.choices)
    is_read = models.BooleanField(default=False)
    related_object_id = models.PositiveIntegerField(null=True, blank=True)
    related_content_type = models.CharField(max_length=50, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta: 
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read', 'created_at']),
        ]
    
    def __str__(self): 
        return f"{self.notification_type} - {self.recipient.email}"

class AIPredictionLog(models.Model):
    class PredictionType(models.TextChoices):
        DONOR_MATCH = 'DONOR_MATCH', 'Donor Matching'
        ELIGIBILITY_PREDICTION = 'ELIGIBILITY_PREDICTION', 'Eligibility Prediction'
        DEMAND_FORECAST = 'DEMAND_FORECAST', 'Blood Demand Forecast'
        DONOR_RETENTION = 'DONOR_RETENTION', 'Donor Retention Prediction'
    
    prediction_type = models.CharField(max_length=50, choices=PredictionType.choices)
    target_user = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True)
    input_data = models.JSONField(null=True)
    output_data = models.JSONField(null=True)
    confidence_score = models.FloatField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    def __str__(self): 
        return f"{self.get_prediction_type_display()} - {self.timestamp}"

# ============================================================================ #
# 5. SECURITY & PASSWORD RESET MODELS
# ============================================================================ #

class PasswordResetToken(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    token = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    
    def is_valid(self):
        return not self.is_used and timezone.now() < self.expires_at
    
    def __str__(self):
        return f"Reset token for {self.user.email}"

class LoginActivity(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    login_time = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    success = models.BooleanField(default=True)
    
    class Meta:
        verbose_name_plural = "Login Activities"
        ordering = ['-login_time']
    
    def __str__(self):
        status = "Success" if self.success else "Failed"
        return f"{self.user.email} - {status} - {self.login_time}"

# ============================================================================ #
# 6. ANALYTICS & REPORTING MODELS
# ============================================================================ #

class DonorAnalytics(models.Model):
    donor = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='analytics')
    total_donations = models.PositiveIntegerField(default=0)
    total_lives_saved = models.PositiveIntegerField(default=0)
    response_rate = models.FloatField(default=0.0)
    avg_response_time = models.FloatField(default=0.0)  # in hours
    last_activity = models.DateTimeField(null=True, blank=True)
    engagement_score = models.FloatField(default=0.0)
    
    def update_engagement_score(self):
        """Calculate donor engagement score"""
        # Based on donations, response rate, activity
        score = (self.total_donations * 10) + (self.response_rate * 100)
        self.engagement_score = min(100.0, score)
        self.save()
    
    def __str__(self):
        return f"Analytics - {self.donor.email}"

class HospitalAnalytics(models.Model):
    hospital = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='hospital_analytics')
    total_requests = models.PositiveIntegerField(default=0)
    fulfilled_requests = models.PositiveIntegerField(default=0)
    fulfillment_rate = models.FloatField(default=0.0)
    avg_response_time = models.FloatField(default=0.0)  # in hours
    total_donors_engaged = models.PositiveIntegerField(default=0)
    last_updated = models.DateTimeField(auto_now=True)
    
    def update_analytics(self):
        """Update hospital performance metrics"""
        if self.total_requests > 0:
            self.fulfillment_rate = (self.fulfilled_requests / self.total_requests) * 100
        self.save()
    
    def __str__(self):
        return f"Hospital Analytics - {self.hospital.hospitalprofile.hospital_name}"

# ============================================================================ #
# 7. OTHER CORE MODELS
# ============================================================================ #

class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    submitted_at = models.DateTimeField(auto_now_add=True)
    is_resolved = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self): 
        return f"Message from {self.name} - {self.subject}"

class GlobalSetting(models.Model):
    donation_gap_days = models.PositiveIntegerField(default=90)
    default_search_radius_km = models.PositiveIntegerField(default=10)
    max_requests_per_day = models.PositiveIntegerField(default=5)
    site_contact_email = models.EmailField(default="support@hemovital.com")
    emergency_contact = models.CharField(max_length=15, default="+911234567890")
    system_maintenance = models.BooleanField(default=False)
    
    def save(self, *args, **kwargs): 
        self.pk = 1
        super(GlobalSetting, self).save(*args, **kwargs)
    
    @classmethod
    def load(cls): 
        return cls.objects.get_or_create(pk=1)[0]
    
    def __str__(self): 
        return "HemoVital Global Settings"

# ============================================================================ #
# SIGNALS (Optional - for automatic profile creation)
# ============================================================================ #

# @receiver(post_save, sender=CustomUser)
# def create_user_profile(sender, instance, created, **kwargs):
#     if created:
#         if instance.role == CustomUser.Role.DONOR:
#             UserProfile.objects.create(user=instance)
#             DonorAnalytics.objects.create(donor=instance)
#         elif instance.role == CustomUser.Role.HOSPITAL:
#             HospitalAnalytics.objects.create(hospital=instance)

# @receiver(post_save, sender=CustomUser)
# def save_user_profile(sender, instance, **kwargs):
#     if instance.role == CustomUser.Role.DONOR and hasattr(instance, 'userprofile'):
#         instance.userprofile.save()
#     elif instance.role == CustomUser.Role.HOSPITAL and hasattr(instance, 'hospitalprofile'):
#         instance.hospitalprofile.save()