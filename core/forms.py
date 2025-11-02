from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordChangeForm
from django import forms
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from .models import (
    CustomUser, UserProfile, HospitalProfile, ContactMessage,
    BloodRequest, BloodCamp, Donation, BloodStock,
    PasswordResetToken, LoginActivity, DonorAnalytics, HospitalAnalytics
)

# ============================================================================ #
# 1. AUTHENTICATION & REGISTRATION FORMS
# ============================================================================ #

class UserRegistrationForm(UserCreationForm):
    """Form for Hemo User (Donor) registration."""
    gender = forms.ChoiceField(
        choices=UserProfile.Gender.choices,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    date_of_birth = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        help_text="You must be at least 18 years old"
    )
    weight = forms.IntegerField(
        label="Weight (in Kgs)",
        validators=[MinValueValidator(50), MaxValueValidator(200)],
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': '50', 'max': '200'}),
        help_text="Minimum 50 kg required for donation"
    )
    blood_group = forms.ChoiceField(
        choices=UserProfile.BloodGroup.choices,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    contact_number = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91XXXXXXXXXX'})
    )
    address = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Full address...'})
    )
    city = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your city'})
    )
    state = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your state'})
    )
    pincode = forms.CharField(
        max_length=6,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '6-digit pincode'})
    )
    profile_photo = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control'}),
        help_text="Optional: Upload your profile picture"
    )
    agree_terms = forms.BooleanField(
        required=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label="I agree to the terms and conditions"
    )

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('first_name', 'last_name', 'username', 'email', 'password1', 'password2')
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}),
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email Address'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add help text to password fields
        self.fields['password1'].widget.attrs.update({'class': 'form-control'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control'})

    def clean_date_of_birth(self):
        dob = self.cleaned_data.get('date_of_birth')
        if dob:
            age = (timezone.now().date() - dob).days // 365
            if age < 18:
                raise forms.ValidationError("You must be at least 18 years old to register.")
        return dob

    def clean_weight(self):
        weight = self.cleaned_data.get('weight')
        if weight and weight < 50:
            raise forms.ValidationError("Minimum weight requirement is 50 kg for blood donation.")
        return weight

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = CustomUser.Role.DONOR
        if commit:
            user.save()
            UserProfile.objects.create(
                user=user,
                gender=self.cleaned_data.get('gender'),
                date_of_birth=self.cleaned_data.get('date_of_birth'),
                weight=self.cleaned_data.get('weight'),
                blood_group=self.cleaned_data.get('blood_group'),
                contact_number=self.cleaned_data.get('contact_number'),
                address=self.cleaned_data.get('address'),
                city=self.cleaned_data.get('city'),
                state=self.cleaned_data.get('state'),
                pincode=self.cleaned_data.get('pincode'),
                profile_photo=self.cleaned_data.get('profile_photo')
            )
            # Create analytics record
            DonorAnalytics.objects.create(donor=user)
        return user

class HospitalRegistrationForm(UserCreationForm):
    """Form for Hemo Hospital Admin registration."""
    admin_full_name = forms.CharField(
        label="Your Full Name", 
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    admin_gender = forms.ChoiceField(
        label="Your Gender", 
        choices=UserProfile.Gender.choices,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    admin_dob = forms.DateField(
        label="Your Date of Birth", 
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    admin_designation = forms.CharField(
        label="Your Designation", 
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    hospital_name = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    hospital_reg_id = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Hospital Registration ID'})
    )
    hospital_logo = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control'})
    )
    address = forms.CharField(
        label="Hospital Address", 
        widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control'})
    )
    city = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    state = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    pincode = forms.CharField(
        max_length=6,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    contact_number = forms.CharField(
        label="Hospital Contact Number", 
        max_length=15,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    website = forms.URLField(
        required=False,
        widget=forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://...'})
    )
    agree_terms = forms.BooleanField(
        required=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label="I agree to the terms and conditions and verify that I am an authorized representative of this hospital"
    )

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('username', 'email', 'password1', 'password2')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({'class': 'form-control'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control'})

    def clean_hospital_reg_id(self):
        reg_id = self.cleaned_data.get('hospital_reg_id')
        if HospitalProfile.objects.filter(hospital_reg_id=reg_id).exists():
            raise forms.ValidationError("A hospital with this registration ID is already registered.")
        return reg_id

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = CustomUser.Role.HOSPITAL
        
        full_name_parts = self.cleaned_data.get('admin_full_name', '').split()
        user.first_name = full_name_parts[0] if full_name_parts else ''
        user.last_name = ' '.join(full_name_parts[1:]) if len(full_name_parts) > 1 else ''
        
        if commit:
            user.save()
            HospitalProfile.objects.create(
                user=user,
                admin_full_name=self.cleaned_data.get('admin_full_name'),
                admin_gender=self.cleaned_data.get('admin_gender'),
                admin_dob=self.cleaned_data.get('admin_dob'),
                admin_designation=self.cleaned_data.get('admin_designation'),
                hospital_name=self.cleaned_data.get('hospital_name'),
                hospital_reg_id=self.cleaned_data.get('hospital_reg_id'),
                address=self.cleaned_data.get('address'),
                city=self.cleaned_data.get('city'),
                state=self.cleaned_data.get('state'),
                pincode=self.cleaned_data.get('pincode'),
                contact_number=self.cleaned_data.get('contact_number'),
                website=self.cleaned_data.get('website'),
                hospital_logo=self.cleaned_data.get('hospital_logo')
            )
            # Create analytics record
            HospitalAnalytics.objects.create(hospital=user)
        return user

class CustomLoginForm(AuthenticationForm):
    remember_me = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label="Remember me for 30 days"
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-control', 
            'placeholder': 'Enter your email...',
            'autocomplete': 'email'
        })
        self.fields['password'].widget.attrs.update({
            'class': 'form-control', 
            'placeholder': 'Enter your password...',
            'autocomplete': 'current-password'
        })

# ============================================================================ #
# 2. PROFILE & SETTINGS FORMS
# ============================================================================ #

class UserProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    last_name = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    latitude = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.000001'}),
        help_text="Optional: For better location-based matching"
    )
    longitude = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.000001'}),
        help_text="Optional: For better location-based matching"
    )
    availability_radius = forms.IntegerField(
        min_value=1,
        max_value=100,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '100'}),
        help_text="Radius in KM for receiving blood requests"
    )

    class Meta:
        model = UserProfile
        exclude = ['user', 'profile_completion_score', 'total_donations']
        widgets = {
            'gender': forms.Select(attrs={'class': 'form-control'}),
            'date_of_birth': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'weight': forms.NumberInput(attrs={'class': 'form-control', 'min': '50', 'max': '200'}),
            'blood_group': forms.Select(attrs={'class': 'form-control'}),
            'contact_number': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'state': forms.TextInput(attrs={'class': 'form-control'}),
            'pincode': forms.TextInput(attrs={'class': 'form-control'}),
            'profile_photo': forms.FileInput(attrs={'class': 'form-control'}),
            'last_donation_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user:
            self.fields['first_name'].initial = self.instance.user.first_name
            self.fields['last_name'].initial = self.instance.user.last_name

    def save(self, commit=True):
        user_profile = super().save(commit=False)
        if commit:
            # Update user names
            user_profile.user.first_name = self.cleaned_data.get('first_name')
            user_profile.user.last_name = self.cleaned_data.get('last_name')
            user_profile.user.save()
            user_profile.save()
        return user_profile

class HospitalProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(
        label="Admin First Name", 
        max_length=150, 
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    last_name = forms.CharField(
        label="Admin Last Name", 
        max_length=150, 
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    latitude = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.000001'}),
        help_text="Optional: For better donor matching"
    )
    longitude = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.000001'}),
        help_text="Optional: For better donor matching"
    )

    class Meta:
        model = HospitalProfile
        exclude = ['user', 'is_verified', 'verification_date']
        widgets = {
            'admin_full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'admin_gender': forms.Select(attrs={'class': 'form-control'}),
            'admin_dob': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'admin_designation': forms.TextInput(attrs={'class': 'form-control'}),
            'hospital_name': forms.TextInput(attrs={'class': 'form-control'}),
            'hospital_reg_id': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'hospital_logo': forms.FileInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'state': forms.TextInput(attrs={'class': 'form-control'}),
            'pincode': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_number': forms.TextInput(attrs={'class': 'form-control'}),
            'website': forms.URLInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user:
            self.fields['first_name'].initial = self.instance.user.first_name
            self.fields['last_name'].initial = self.instance.user.last_name
        # Make registration ID read-only
        self.fields['hospital_reg_id'].widget.attrs['readonly'] = True

    def save(self, commit=True):
        hospital_profile = super().save(commit=False)
        if commit:
            # Update user names
            hospital_profile.user.first_name = self.cleaned_data.get('first_name')
            hospital_profile.user.last_name = self.cleaned_data.get('last_name')
            hospital_profile.user.save()
            hospital_profile.save()
        return hospital_profile

class CustomPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

class NotificationSettingsForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['email_notifications_enabled', 'sms_notifications_enabled', 'is_available', 'availability_radius']
        widgets = {
            'email_notifications_enabled': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'sms_notifications_enabled': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'availability_radius': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '100'}),
        }
        labels = {
            'is_available': 'Available for donation requests',
            'availability_radius': 'Notification radius (KM)',
        }

# ============================================================================ #
# 3. PASSWORD RESET FORMS
# ============================================================================ #

class CustomPasswordResetForm(forms.Form):
    email = forms.EmailField(
        max_length=254,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your registered email address',
            'autocomplete': 'email'
        })
    )
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if not CustomUser.objects.filter(email=email, is_active=True).exists():
            raise forms.ValidationError("No active account found with this email address.")
        return email

class CustomSetPasswordForm(forms.Form):
    new_password1 = forms.CharField(
        label="New password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter new password',
            'autocomplete': 'new-password'
        })
    )
    new_password2 = forms.CharField(
        label="Confirm new password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control', 
            'placeholder': 'Confirm new password',
            'autocomplete': 'new-password'
        })
    )
    
    def clean_new_password2(self):
        password1 = self.cleaned_data.get('new_password1')
        password2 = self.cleaned_data.get('new_password2')
        
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("The two password fields didn't match.")
        
        # Password strength validation
        if len(password1) < 8:
            raise forms.ValidationError("Password must be at least 8 characters long.")
        if not any(char.isdigit() for char in password1):
            raise forms.ValidationError("Password must contain at least one digit.")
        if not any(char.isupper() for char in password1):
            raise forms.ValidationError("Password must contain at least one uppercase letter.")
        if not any(char.islower() for char in password1):
            raise forms.ValidationError("Password must contain at least one lowercase letter.")
        
        return password2

# ============================================================================ #
# 4. DONOR-SPECIFIC FORMS
# ============================================================================ #

class DonationResponseForm(forms.ModelForm):
    age = forms.IntegerField(
        label="Current Age", 
        required=True, 
        min_value=18,
        max_value=65,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': '18', 'max': '65'})
    )
    weight = forms.IntegerField(
        label="Current Weight (in Kgs)", 
        required=True, 
        min_value=50,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': '50'})
    )
    has_disease = forms.BooleanField(
        label="I confirm I am NOT suffering from any chronic diseases, infections, or medical conditions that prevent blood donation.",
        required=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    last_meal = forms.ChoiceField(
        choices=[
            ('within_2_hours', 'Within 2 hours'),
            ('2_4_hours', '2-4 hours ago'),
            ('more_than_4_hours', 'More than 4 hours ago')
        ],
        widget=forms.Select(attrs={'class': 'form-control'}),
        help_text="When did you have your last meal?"
    )
    feeling_well = forms.BooleanField(
        label="I am feeling well and healthy today.",
        required=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    class Meta:
        model = Donation
        fields = ['units_donated', 'notes']
        widgets = {
            'units_donated': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '2'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Any additional information...'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        age = cleaned_data.get('age')
        weight = cleaned_data.get('weight')
        has_disease = cleaned_data.get('has_disease')
        feeling_well = cleaned_data.get('feeling_well')
        
        if age and age < 18:
            raise forms.ValidationError("You must be at least 18 years old to donate blood.")
        
        if weight and weight < 50:
            raise forms.ValidationError("Minimum weight requirement is 50 kg for blood donation.")
        
        if not has_disease:
            raise forms.ValidationError("You must confirm that you are free from diseases to donate blood.")
        
        if not feeling_well:
            raise forms.ValidationError("You must be feeling well and healthy to donate blood.")
        
        return cleaned_data

# ============================================================================ #
# 5. HOSPITAL-SPECIFIC FORMS
# ============================================================================ #

class DateTimeInput(forms.DateTimeInput):
    input_type = 'datetime-local'

class BloodRequestForm(forms.ModelForm):
    class Meta:
        model = BloodRequest
        exclude = ['hospital', 'is_active', 'created_at', 'updated_at', 'total_responses', 'confirmed_donations', 'fulfillment_percentage']
        widgets = {
            'patient_name': forms.TextInput(attrs={'class': 'form-control'}),
            'patient_age': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'blood_group': forms.Select(attrs={'class': 'form-control'}),
            'units_required': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '10'}),
            'urgency': forms.Select(attrs={'class': 'form-control'}),
            'family_member_name': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_number': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Additional notes about the patient...'}),
            'expires_on': DateTimeInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set minimum datetime for expires_on
        self.fields['expires_on'].widget.attrs['min'] = timezone.now().strftime('%Y-%m-%dT%H:%M')

    def clean_expires_on(self):
        expires_on = self.cleaned_data.get('expires_on')
        if expires_on and expires_on <= timezone.now():
            raise forms.ValidationError("Expiry time must be in the future.")
        return expires_on

class BloodCampForm(forms.ModelForm):
    class Meta:
        model = BloodCamp
        exclude = ['organized_by', 'is_active', 'created_at', 'actual_donors']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'venue': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'start_datetime': DateTimeInput(attrs={'class': 'form-control'}),
            'end_datetime': DateTimeInput(attrs={'class': 'form-control'}),
            'expected_donors': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set minimum datetime for camp dates
        self.fields['start_datetime'].widget.attrs['min'] = timezone.now().strftime('%Y-%m-%dT%H:%M')
        self.fields['end_datetime'].widget.attrs['min'] = timezone.now().strftime('%Y-%m-%dT%H:%M')

    def clean(self):
        cleaned_data = super().clean()
        start_datetime = cleaned_data.get('start_datetime')
        end_datetime = cleaned_data.get('end_datetime')
        
        if start_datetime and end_datetime:
            if start_datetime >= end_datetime:
                raise forms.ValidationError("End datetime must be after start datetime.")
            if start_datetime <= timezone.now():
                raise forms.ValidationError("Camp must start in the future.")
        
        return cleaned_data

class BloodStockForm(forms.ModelForm):
    class Meta:
        model = BloodStock
        fields = ['units_available', 'minimum_threshold']
        widgets = {
            'units_available': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'minimum_threshold': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        units_available = cleaned_data.get('units_available')
        minimum_threshold = cleaned_data.get('minimum_threshold')
        
        if units_available is not None and minimum_threshold is not None:
            if units_available < 0:
                raise forms.ValidationError("Units available cannot be negative.")
            if minimum_threshold < 1:
                raise forms.ValidationError("Minimum threshold must be at least 1.")
        
        return cleaned_data

# ============================================================================ #
# 6. CORE PUBLIC FORMS
# ============================================================================ #

class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'subject', 'message']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your full name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Your email address'}),
            'subject': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Subject of your message'}),
            'message': forms.Textarea(attrs={'rows': 5, 'class': 'form-control', 'placeholder': 'Your message...'}),
        }

class DonationStatusUpdateForm(forms.ModelForm):
    class Meta:
        model = Donation
        fields = ['status', 'notes']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
        }

# ============================================================================ #
# 7. ANALYTICS & REPORTING FORMS
# ============================================================================ #

class DateRangeForm(forms.Form):
    start_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        required=False
    )
    end_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        required=False
    )
    report_type = forms.ChoiceField(
        choices=[
            ('donations', 'Donations Report'),
            ('requests', 'Blood Requests Report'),
            ('stock', 'Blood Stock Report'),
            ('performance', 'Performance Analytics')
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        if start_date and end_date and start_date > end_date:
            raise forms.ValidationError("Start date cannot be after end date.")
        
        return cleaned_data