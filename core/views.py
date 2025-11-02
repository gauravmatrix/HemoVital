from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import TemplateView, ListView, CreateView, FormView, UpdateView
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.views import LoginView, LogoutView, PasswordResetView, PasswordResetDoneView, PasswordResetConfirmView, PasswordResetCompleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.messages.views import SuccessMessageMixin 
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Sum, Q, F
from django.db import transaction
from datetime import timedelta
from django.http import JsonResponse, HttpResponse
from .services import log_login_activity, create_password_reset_token, validate_password_reset_token
import json
import openai
from core.services import predict_next_eligible_date
from django.conf import settings
from django.core.paginator import Paginator
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from core import services


# Import all models and forms from THIS app
from .models import (
    CustomUser, UserProfile, HospitalProfile,
    Donation, Badge, UserBadge, Certificate,
    BloodRequest, BloodCamp, BloodStock, ContactMessage, Notification,
    AIPredictionLog, GlobalSetting, PasswordResetToken, LoginActivity,
    DonorAnalytics, HospitalAnalytics
)
from .forms import (
    UserRegistrationForm, HospitalRegistrationForm, CustomLoginForm,
    UserProfileUpdateForm, HospitalProfileUpdateForm, CustomPasswordChangeForm, 
    NotificationSettingsForm, ContactForm, BloodRequestForm, BloodCampForm, 
    DonationResponseForm, CustomPasswordResetForm, CustomSetPasswordForm,
    BloodStockForm, DonationStatusUpdateForm, DateRangeForm
)
# Import the services file
from . import services
from .services import log_login_activity, create_password_reset_token, validate_password_reset_token

# ============================================================================ #
# 1. PERMISSION MIXINS
# ============================================================================ #

class DonorRequiredMixin(UserPassesTestMixin):
    """Verifies that the logged-in user has the 'DONOR' role."""
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.role == CustomUser.Role.DONOR

    def handle_no_permission(self):
        messages.error(self.request, "Access Denied: This page is for donors only.")
        return redirect('core:dashboard_redirect')

class HospitalRequiredMixin(UserPassesTestMixin):
    """Verifies that the logged-in user is a verified hospital admin."""
    def test_func(self):
        return (self.request.user.is_authenticated and 
                self.request.user.role == CustomUser.Role.HOSPITAL and
                hasattr(self.request.user, 'hospitalprofile') and
                self.request.user.hospitalprofile.is_verified)

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return redirect('core:login')
        if (self.request.user.role == CustomUser.Role.HOSPITAL and 
            hasattr(self.request.user, 'hospitalprofile') and
            not self.request.user.hospitalprofile.is_verified):
            messages.warning(self.request, "Your account is pending verification by an administrator.")
        else:
            messages.error(self.request, "You do not have permission to access this page.")
        return redirect('core:home')

class ProfileCompleteMixin(UserPassesTestMixin):
    """Check if user profile is complete"""
    def test_func(self):
        user = self.request.user
        if user.role == CustomUser.Role.DONOR:
            return hasattr(user, 'userprofile') and user.userprofile.profile_completion_score >= 80
        elif user.role == CustomUser.Role.HOSPITAL:
            return hasattr(user, 'hospitalprofile')
        return True

    def handle_no_permission(self):
        messages.warning(self.request, "Please complete your profile to access this page.")
        return redirect('core:donor_profile' if self.request.user.role == CustomUser.Role.DONOR else 'core:hospital_profile')

# ============================================================================ #
# 2. PUBLIC & CORE VIEWS
# ============================================================================ #

class IndexView(TemplateView):
    template_name = 'core/home.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Basic stats for homepage
        context.update({
            'total_donors': CustomUser.objects.filter(role=CustomUser.Role.DONOR).count(),
            'total_hospitals': CustomUser.objects.filter(role=CustomUser.Role.HOSPITAL).count(),
            'total_donations': Donation.objects.filter(status=Donation.DonationStatus.COMPLETED).count(),
            'active_requests': BloodRequest.objects.filter(is_active=True).count(),
        })
        return context

class AboutView(TemplateView):
    template_name = 'core/about.html'

class ContactView(FormView):
    template_name = 'core/contact.html'
    form_class = ContactForm
    success_url = reverse_lazy('core:contact')
    
    def form_valid(self, form):
        form.save()
        messages.success(self.request, "Thank you for your message! We will get back to you shortly.")
        return super().form_valid(form)

# ============================================================================ #
# 3. AUTHENTICATION & REGISTRATION VIEWS
# ============================================================================ #

class CustomLoginView(LoginView):
    template_name = 'core/login.html'
    form_class = CustomLoginForm
    success_url = reverse_lazy('core:dashboard_redirect')
    
    def form_valid(self, form):
        response = super().form_valid(form)
        # Log successful login activity
        log_login_activity(self.request.user, self.request, success=True)
        
        # Set session expiry based on remember me
        remember_me = form.cleaned_data.get('remember_me', False)
        if remember_me:
            self.request.session.set_expiry(30 * 24 * 60 * 60)  # 30 days
        else:
            self.request.session.set_expiry(0)  # Browser session
        
        messages.success(self.request, f"Welcome back, {self.request.user.get_full_name()}!")
        return response
    
    def form_invalid(self, form):
        # Log failed login attempt
        username = form.cleaned_data.get('username')
        if username:
            try:
                user = CustomUser.objects.get(email=username)
                log_login_activity(user, self.request, success=False)
            except CustomUser.DoesNotExist:
                pass
        return super().form_invalid(form)

from django.contrib.auth import logout

class CustomLogoutView(View):
    def get(self, request, *args, **kwargs):
        logout(request)
        messages.info(request, "You have been successfully logged out.")
        return redirect('core:home')

class RegistrationView(View):
    template_name = 'core/register_simple.html'
    
    def get(self, request, *args, **kwargs):
        return render(request, self.template_name, {
            'user_form': UserRegistrationForm(),
            'hospital_form': HospitalRegistrationForm()
        })

class UserRegisterView(CreateView):
    model = CustomUser
    form_class = UserRegistrationForm
    template_name = 'core/register_simple.html'
    success_url = reverse_lazy('core:dashboard_redirect')
    
    def form_valid(self, form):
        with transaction.atomic():
            user = form.save()
            login(self.request, user)
            # Log registration activity
            log_login_activity(user, self.request, success=True)
            
        messages.success(self.request, f"Welcome to HemoVital, {user.get_full_name()}! Your donor account has been created.")
        return redirect(self.get_success_url())

    def form_invalid(self, form):
        messages.error(self.request, "Please correct the errors below to register as a Hemo User.")
        return render(self.request, self.template_name, {
            'user_form': form,
            'hospital_form': HospitalRegistrationForm()
        })

class HospitalRegisterView(CreateView):
    model = CustomUser
    form_class = HospitalRegistrationForm
    template_name = 'core/register_simple.html'
    success_url = reverse_lazy('core:login')

    def form_valid(self, form):
        user = form.save()
        hospital_name = form.cleaned_data.get('hospital_name')
        
        # Create initial blood stock entries
        blood_groups = UserProfile.BloodGroup.choices
        for blood_group, _ in blood_groups:
            BloodStock.objects.create(
                hospital=user,
                blood_group=blood_group,
                units_available=0,
                minimum_threshold=5
            )
        
        messages.success(self.request, 
            f"Thank you for registering {hospital_name}! Your application is under review and you'll be notified once verified.")
        return redirect(self.get_success_url())

    def form_invalid(self, form):
        messages.error(self.request, "Please correct the errors below to register as a Hospital.")
        return render(self.request, self.template_name, {
            'user_form': UserRegistrationForm(),
            'hospital_form': form
        })

# ============================================================================ #
# 4. PASSWORD RESET VIEWS
# ============================================================================ #

class CustomPasswordResetView(SuccessMessageMixin, PasswordResetView):
    template_name = 'core/password_reset.html'
    email_template_name = 'core/emails/password_reset_email.html'
    subject_template_name = 'core/emails/password_reset_subject.txt'
    success_url = reverse_lazy('core:password_reset_done')
    form_class = CustomPasswordResetForm
    
    def form_valid(self, form):
        response = super().form_valid(form)
        messages.info(self.request, "Password reset instructions have been sent to your email.")
        return response

class CustomPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'core/password_reset_done.html'

class CustomPasswordResetConfirmView(SuccessMessageMixin, PasswordResetConfirmView):
    template_name = 'core/password_reset_confirm.html'
    success_url = reverse_lazy('core:password_reset_complete')
    form_class = CustomSetPasswordForm
    
    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Your password has been reset successfully. You can now login with your new password.")
        return response

class CustomPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'core/password_reset_complete.html'

# ============================================================================ #
# 5. CENTRAL DASHBOARD REDIRECTOR
# ============================================================================ #

class DashboardRedirectView(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        user = request.user
        
        # Redirect based on role and profile completion
        if user.role == CustomUser.Role.DONOR:
            if not hasattr(user, 'userprofile') or user.userprofile.profile_completion_score < 50:
                messages.info(request, "Please complete your profile to get the best experience.")
                return redirect('core:donor_profile')
            return redirect('core:donor_dashboard')
        
        elif user.role == CustomUser.Role.HOSPITAL:
            if not hasattr(user, 'hospitalprofile'):
                return redirect('core:hospital_profile')
            elif not user.hospitalprofile.is_verified:
                messages.info(request, "Your hospital account is pending verification.")
            return redirect('core:hospital_dashboard')
        
        elif user.is_staff:
            return redirect('/admin/')
        
        return redirect('core:home')

# ============================================================================ #
# 6. DONOR-SPECIFIC VIEWS
# ============================================================================ #

class DonorDashboardView(DonorRequiredMixin, ProfileCompleteMixin, TemplateView):
    template_name = 'core/donor_dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        user_profile = user.userprofile
        
        # Donation statistics
        donations = Donation.objects.filter(donor=user).order_by('-donation_date')
        completed_donations = donations.filter(status=Donation.DonationStatus.COMPLETED)
        
        # Active blood requests matching donor's blood group
        active_requests = BloodRequest.objects.filter(
            blood_group=user_profile.blood_group, 
            is_active=True, 
            expires_on__gt=timezone.now()
        ).order_by('urgency', '-created_at')[:5]
        
        # Analytics data
        analytics = getattr(user, 'analytics', None)
        
        # Next eligible date
        next_eligible_date = predict_next_eligible_date(user_profile.last_donation_date)
        
        # Recent notifications
        recent_notifications = Notification.objects.filter(
            recipient=user
        ).order_by('-created_at')[:5]
        
        context.update({
            'total_donations': completed_donations.count(),
            'last_donation': completed_donations.first(),
            'next_eligible_date': next_eligible_date,
            'active_requests': active_requests,
            'recent_notifications': recent_notifications,
            'analytics': analytics,
            'response_form': DonationResponseForm(),
            'profile_completion': user_profile.profile_completion_score,
        })
        return context

class DonorProfileView(DonorRequiredMixin, View):
    template_name = 'core/donor_profile.html'
    
    def get(self, request, *args, **kwargs):
        form = UserProfileUpdateForm(
            instance=request.user.userprofile, 
            initial={
                'first_name': request.user.first_name, 
                'last_name': request.user.last_name
            }
        )
        return render(request, self.template_name, {'form': form})
    
    def post(self, request, *args, **kwargs):
        form = UserProfileUpdateForm(
            request.POST, 
            request.FILES, 
            instance=request.user.userprofile
        )
        if form.is_valid():
            form.save()
            # Update user names
            user = request.user
            user.first_name = form.cleaned_data.get('first_name')
            user.last_name = form.cleaned_data.get('last_name')
            user.save()
            
            messages.success(request, 'Profile updated successfully!')
            return redirect('core:donor_profile')
        
        messages.error(request, 'Please correct the errors below.')
        return render(request, self.template_name, {'form': form})

class SettingsView(DonorRequiredMixin, View):
    template_name = 'core/settings.html'
    
    def get(self, request, *args, **kwargs):
        return render(request, self.template_name, {
            'password_form': CustomPasswordChangeForm(request.user),
            'notification_form': NotificationSettingsForm(instance=request.user.userprofile)
        })
    
    def post(self, request, *args, **kwargs):
        if 'change_password' in request.POST:
            form = CustomPasswordChangeForm(request.user, request.POST)
            if form.is_valid():
                user = form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Password updated successfully!')
                return redirect('core:donor_settings')
            else:
                messages.error(request, 'Please correct the password errors.')
        
        elif 'update_notifications' in request.POST:
            form = NotificationSettingsForm(request.POST, instance=request.user.userprofile)
            if form.is_valid():
                form.save()
                messages.success(request, 'Notification settings updated!')
                return redirect('core:donor_settings')
            else:
                messages.error(request, 'Please correct the notification settings errors.')
        
        # Return forms with errors
        context = {
            'password_form': CustomPasswordChangeForm(request.user),
            'notification_form': NotificationSettingsForm(instance=request.user.userprofile)
        }
        return render(request, self.template_name, context)

class DonationHistoryView(DonorRequiredMixin, ListView):
    model = Donation
    template_name = 'core/donation_history.html'
    context_object_name = 'donations'
    paginate_by = 10
    
    def get_queryset(self):
        return Donation.objects.filter(donor=self.request.user).order_by('-donation_date')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_donations'] = self.get_queryset().count()
        context['completed_donations'] = self.get_queryset().filter(
            status=Donation.DonationStatus.COMPLETED
        ).count()
        return context

class LeaderboardView(DonorRequiredMixin, ListView):
    model = CustomUser
    template_name = 'core/leaderboard.html'
    context_object_name = 'top_donors'
    paginate_by = 20
    
    def get_queryset(self):
        return CustomUser.objects.filter(
            role=CustomUser.Role.DONOR
        ).annotate(
            donation_count=Count('donations', filter=Q(donations__status=Donation.DonationStatus.COMPLETED))
        ).filter(
            donation_count__gt=0
        ).order_by('-donation_count', '?')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Calculate user's rank
        user_rank = "N/A"
        try:
            ranked_donors = list(self.get_queryset().values_list('id', flat=True))
            user_rank = ranked_donors.index(self.request.user.id) + 1
        except (ValueError, AttributeError):
            pass
        
        context['user_rank'] = user_rank
        context['user_donations'] = Donation.objects.filter(
            donor=self.request.user, 
            status=Donation.DonationStatus.COMPLETED
        ).count()
        
        return context

class NearbyRequestsView(DonorRequiredMixin, ListView):
    model = BloodRequest
    template_name = 'core/nearby_requests.html'
    context_object_name = 'requests'
    paginate_by = 10
    
    def get_queryset(self):
        user_profile = self.request.user.userprofile
        return BloodRequest.objects.filter(
            is_active=True,
            blood_group=user_profile.blood_group,
            expires_on__gt=timezone.now()
        ).order_by('urgency', '-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['blood_group'] = self.request.user.userprofile.blood_group
        return context

class RespondToRequestView(DonorRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        try:
            form = DonationResponseForm(request.POST)
            request_id = request.POST.get('request_id')
            
            if not request_id:
                return JsonResponse({
                    'status': 'error', 
                    'message': 'Invalid request ID.'
                }, status=400)
            
            blood_request = get_object_or_404(BloodRequest, id=request_id)
            donor = request.user
            
            # Check if donor is eligible
            if not donor.userprofile.is_eligible_to_donate():
                return JsonResponse({
                    'status': 'error', 
                    'message': 'You are not eligible to donate at this time. Please check your eligibility criteria.'
                }, status=400)
            
            if not form.is_valid():
                return JsonResponse({
                    'status': 'error',
                    'errors': form.errors.get_json_data(),
                    'message': 'Please correct the errors below.'
                }, status=400)
            
            # Check for duplicate responses
            existing = Donation.objects.filter(
                donor=donor,
                blood_request=blood_request,
                status__in=[Donation.DonationStatus.PENDING, Donation.DonationStatus.CONFIRMED]
            ).exists()
            
            if existing:
                return JsonResponse({
                    'status': 'error', 
                    'message': 'You have already responded to this request.'
                }, status=400)
            
            # Start transaction for database operations
            with transaction.atomic():
                # Create donation record with all form data
                donation = Donation.objects.create(
                    donor=donor,
                    hospital=blood_request.hospital,
                    blood_request=blood_request,
                    units_donated=form.cleaned_data.get('units_donated', 1),
                    blood_group=donor.userprofile.blood_group,
                    status=Donation.DonationStatus.PENDING,
                    notes=form.cleaned_data.get('notes', ''),
                    # Add the new fields from your form
                    age=form.cleaned_data.get('age'),
                    weight=form.cleaned_data.get('weight'),
                    has_disease=form.cleaned_data.get('has_disease', False),
                    last_meal=form.cleaned_data.get('last_meal'),
                    feeling_well=form.cleaned_data.get('feeling_well', False)
                )
                
                # Update request statistics
                blood_request.total_responses = F('total_responses') + 1
                blood_request.save()
            
            # Create notification for hospital (outside transaction)
            Notification.objects.create(
                recipient=blood_request.hospital,
                message=f"Donor {donor.get_full_name()} has responded to your {blood_request.blood_group} blood request.",
                notification_type=Notification.NotificationType.REQUEST_UPDATE,
                related_object_id=blood_request.id,
                related_content_type='blood_request'
            )
            
            # Log AI prediction for donor matching
            AIPredictionLog.objects.create(
                prediction_type=AIPredictionLog.PredictionType.DONOR_MATCH,
                target_user=donor,
                input_data={
                    'blood_request_id': blood_request.id, 
                    'donor_id': donor.id,
                    'age': form.cleaned_data.get('age'),
                    'weight': form.cleaned_data.get('weight')
                },
                output_data={'matched': True, 'response_created': True},
                confidence_score=0.85
            )
            
            # Send email notification (optional)
            self.send_donation_response_email(donor, blood_request, donation)
            
            return JsonResponse({
                'status': 'success', 
                'message': 'Your response has been sent to the hospital! They will contact you soon.',
                'donation_id': donation.id
            })
            
        except Exception as e:
            print(f"🔥 Error in RespondToRequestView: {e}")
            return JsonResponse({
                'status': 'error', 
                'message': 'Something went wrong. Please try again.'
            }, status=500)
    
    def send_donation_response_email(self, donor, blood_request, donation):
        """Send email notification about donation response"""
        try:
            # Your email sending logic here
            pass
        except Exception as e:
            print(f"Email sending failed: {e}")

# ============================================================================ #
# 7. HOSPITAL-SPECIFIC VIEWS
# ============================================================================ #

class HospitalDashboardView(HospitalRequiredMixin, TemplateView):
    template_name = 'core/hospital_dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        hospital = self.request.user
        
        # Recent active blood requests
        recent_requests = BloodRequest.objects.filter(
            hospital=hospital,
            is_active=True
        ).order_by('-created_at')[:5]
        
        # Statistics
        total_requests = BloodRequest.objects.filter(hospital=hospital).count()
        active_requests = BloodRequest.objects.filter(hospital=hospital, is_active=True).count()
        completed_requests = BloodRequest.objects.filter(
            hospital=hospital, 
            fulfillment_percentage=100
        ).count()
        
        # Pending donations
        pending_donations = Donation.objects.filter(
            hospital=hospital,
            status=Donation.DonationStatus.PENDING
        ).select_related('donor', 'donor__userprofile')[:10]
        
        # Low stock alerts
        low_stock = BloodStock.objects.filter(
            hospital=hospital,
            is_low_stock=True
        )
        
        # Analytics
        analytics = getattr(hospital, 'hospital_analytics', None)
        
        context.update({
            'recent_requests': recent_requests,
            'total_requests': total_requests,
            'active_requests': active_requests,
            'completed_requests': completed_requests,
            'pending_donations': pending_donations,
            'low_stock_alerts': low_stock,
            'analytics': analytics,
        })
        return context

class BloodRequestCreateView(HospitalRequiredMixin, CreateView):
    model = BloodRequest
    form_class = BloodRequestForm
    template_name = 'core/create_request.html'
    success_url = reverse_lazy('core:hospital_dashboard')
    
    def form_valid(self, form):
        with transaction.atomic():
            form.instance.hospital = self.request.user
            blood_request = form.save()
            
            matching_donors = services.find_ai_matching_donors(blood_request)
            
            notification_message = (
                f"New {blood_request.urgency} blood request for {blood_request.blood_group} "
                f"at {blood_request.hospital.hospitalprofile.hospital_name}. "
                f"Patient: {blood_request.patient_name}, {blood_request.units_required} unit(s) required."
            )
            
            notifications = [
                Notification(
                    recipient=donor,
                    message=notification_message,
                    notification_type=Notification.NotificationType.BLOOD_REQUEST,
                    related_object_id=blood_request.id,
                    related_content_type='blood_request'
                ) for donor in matching_donors
            ]
            
            if notifications:
                Notification.objects.bulk_create(notifications)
                messages.info(self.request, f"Notified {len(notifications)} potential donors in your area.")
            else:
                messages.warning(self.request, "No matching donors found in your area. The request has been created anyway.")
            
            # Log AI prediction
            AIPredictionLog.objects.create(
                prediction_type=AIPredictionLog.PredictionType.DONOR_MATCH,
                target_user=self.request.user,
                input_data={'blood_request_id': blood_request.id, 'criteria': {
                    'blood_group': blood_request.blood_group,
                    'location': blood_request.hospital.hospitalprofile.city,
                    'urgency': blood_request.urgency
                }},
                output_data={'matching_donors_count': len(matching_donors)},
                confidence_score=0.75
            )
        
        messages.success(self.request, "Blood request created successfully!")
        return redirect(self.get_success_url())

class BloodCampCreateView(HospitalRequiredMixin, CreateView):
    model = BloodCamp
    form_class = BloodCampForm
    template_name = 'core/create_camp.html'
    success_url = reverse_lazy('core:hospital_dashboard')
    
    def form_valid(self, form):
        form.instance.organized_by = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, "Blood camp scheduled successfully!")
        return response

class HospitalProfileView(HospitalRequiredMixin, View):
    template_name = 'core/hospital_profile.html'
    
    def get(self, request, *args, **kwargs):
        initial_data = {
            'first_name': request.user.first_name,
            'last_name': request.user.last_name
        }
        profile_form = HospitalProfileUpdateForm(
            instance=request.user.hospitalprofile, 
            initial=initial_data
        )
        context = {
            'page_title': "Hospital Profile",
            'form': profile_form
        }
        return render(request, self.template_name, context)
    
    def post(self, request, *args, **kwargs):
        form = HospitalProfileUpdateForm(
            request.POST, 
            request.FILES, 
            instance=request.user.hospitalprofile
        )
        if form.is_valid():
            form.save()
            # Update user names
            user = request.user
            user.first_name = form.cleaned_data.get('first_name')
            user.last_name = form.cleaned_data.get('last_name')
            user.save()
            
            messages.success(request, 'Hospital profile updated successfully!')
            return redirect('core:hospital_profile')
        else:
            messages.error(request, 'Please correct the errors below.')
            context = {
                'page_title': "Hospital Profile",
                'form': form
            }
            return render(request, self.template_name, context)

class ManageRequestsView(HospitalRequiredMixin, ListView):
    model = BloodRequest
    template_name = 'core/hospital_manage_request.html'
    context_object_name = 'requests'
    paginate_by = 10
    
    def get_queryset(self):
        return BloodRequest.objects.filter(hospital=self.request.user).order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = "Manage Blood Requests"
        return context

class BloodStockView(HospitalRequiredMixin, View):
    template_name = 'core/blood_stock.html'
    
    def get(self, request, *args, **kwargs):
        hospital = request.user
        blood_stocks = BloodStock.objects.filter(hospital=hospital).order_by('blood_group')
        
        # Get blood stock form for each blood group
        stock_forms = {}
        for stock in blood_stocks:
            stock_forms[stock.blood_group] = BloodStockForm(instance=stock)
        
        context = {
            'page_title': "Manage Blood Stock",
            'blood_stocks': blood_stocks,
            'stock_forms': stock_forms,
        }
        return render(request, self.template_name, context)
    
    def post(self, request, *args, **kwargs):
        hospital = request.user
        blood_groups = UserProfile.BloodGroup.choices
        
        try:
            with transaction.atomic():
                for blood_group_id, _ in blood_groups:
                    units_available = request.POST.get(f'{blood_group_id}_units')
                    minimum_threshold = request.POST.get(f'{blood_group_id}_threshold')
                    
                    if units_available is not None and units_available.isdigit():
                        stock, created = BloodStock.objects.get_or_create(
                            hospital=hospital,
                            blood_group=blood_group_id,
                            defaults={
                                'units_available': int(units_available),
                                'minimum_threshold': int(minimum_threshold) if minimum_threshold and minimum_threshold.isdigit() else 5
                            }
                        )
                        if not created:
                            stock.units_available = int(units_available)
                            if minimum_threshold and minimum_threshold.isdigit():
                                stock.minimum_threshold = int(minimum_threshold)
                            stock.check_stock_level()
                            stock.save()
                
                messages.success(request, "Blood stock updated successfully!")
        except Exception as e:
            messages.error(request, f"An error occurred while updating stock: {str(e)}")
        
        return redirect('core:blood_stock')

class UpdateDonationStatusView(HospitalRequiredMixin, View):
    def post(self, request, donation_id, *args, **kwargs):
        donation = get_object_or_404(Donation, id=donation_id, hospital=request.user)
        action = request.POST.get('action')
        
        with transaction.atomic():
            if action == 'confirm':
                donation.status = Donation.DonationStatus.CONFIRMED
                donation.save()
                
                # Update blood request fulfillment
                if donation.blood_request:
                    donation.blood_request.update_fulfillment()
                
                # Create notification for donor
                Notification.objects.create(
                    recipient=donation.donor,
                    message=f"Your donation at {donation.hospital.hospitalprofile.hospital_name} has been confirmed! Thank you for saving lives.",
                    notification_type=Notification.NotificationType.DONATION_CONFIRMED,
                    related_object_id=donation.id,
                    related_content_type='donation'
                )
                
                message = f"Donation by {donation.donor.get_full_name()} confirmed successfully."
                
            elif action == 'reject':
                donation.status = Donation.DonationStatus.REJECTED
                donation.save()
                
                message = f"Donation by {donation.donor.get_full_name()} rejected."
                
            elif action == 'complete':
                donation.status = Donation.DonationStatus.COMPLETED
                donation.save()
                
                # Update donor's last donation date and total donations
                donor_profile = donation.donor.userprofile
                donor_profile.last_donation_date = timezone.now().date()
                donor_profile.total_donations += 1
                donor_profile.save()
                
                # Update donor analytics
                analytics = donation.donor.analytics
                analytics.total_donations += 1
                analytics.total_lives_saved += donation.units_donated
                analytics.update_engagement_score()
                analytics.save()
                
                # Update blood stock
                blood_stock, created = BloodStock.objects.get_or_create(
                    hospital=donation.hospital,
                    blood_group=donation.blood_group,
                    defaults={'units_available': donation.units_donated}
                )
                if not created:
                    blood_stock.units_available += donation.units_donated
                    blood_stock.check_stock_level()
                    blood_stock.save()
                
                message = f"Donation by {donation.donor.get_full_name()} marked as completed."
                
            else:
                return JsonResponse({'status': 'error', 'message': 'Invalid action'}, status=400)
        
        return JsonResponse({'status': 'success', 'message': message})

# ============================================================================ #
# 8. ANALYTICS & REPORTING VIEWS
# ============================================================================ #

class DonorAnalyticsView(DonorRequiredMixin, TemplateView):
    template_name = 'core/donor_analytics.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get analytics data
        analytics = getattr(user, 'analytics', None)
        
        # Donation history for charts
        donations = Donation.objects.filter(
            donor=user,
            status=Donation.DonationStatus.COMPLETED
        ).order_by('donation_date')
        
        # Prepare data for charts
        donation_timeline = [
            {'date': donation.donation_date.strftime('%Y-%m-%d'), 'units': donation.units_donated}
            for donation in donations
        ]
        
        context.update({
            'analytics': analytics,
            'donation_timeline': donation_timeline,
            'total_lives_saved': donations.aggregate(total=Sum('units_donated'))['total'] or 0,
        })
        return context

class HospitalAnalyticsView(HospitalRequiredMixin, TemplateView):
    template_name = 'core/hospital_analytics.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        hospital = self.request.user
        
        # Get analytics data
        analytics = getattr(hospital, 'hospital_analytics', None)
        
        # Blood request statistics
        blood_requests = BloodRequest.objects.filter(hospital=hospital)
        
        # Stock levels
        stock_levels = BloodStock.objects.filter(hospital=hospital)
        
        context.update({
            'analytics': analytics,
            'blood_requests': blood_requests,
            'stock_levels': stock_levels,
            'total_fulfilled_requests': blood_requests.filter(fulfillment_percentage=100).count(),
        })
        return context


# ============================================================================ #
# CHATBOT VIEWS
# ============================================================================ #

import json
import google.generativeai as genai
from django.http import JsonResponse
from django.shortcuts import render
from django.views import View
from django.views.generic import TemplateView
from django.conf import settings
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt


# ✅ 1. Chatbot Page View (renders chatbot.html)
class ChatbotPageView(TemplateView):
    """Render chatbot page"""
    template_name = 'core/chatbot.html'


# ✅ 2. Chatbot API View (handles chatbot messages)
@method_decorator(csrf_exempt, name='dispatch')
class ChatbotAPIView(View):
    """Handle chatbot API requests with Gemini"""
    
    def post(self, request, *args, **kwargs):
        """Handle POST requests from frontend chatbot"""
        try:
            data = json.loads(request.body)
            user_message = data.get("message", "").strip()
            chat_history = data.get("history", [])
            
            if not user_message:
                return JsonResponse({"error": "Empty message"}, status=400)
            
            print(f"📨 Received message: {user_message}")
            print(f"📊 History length: {len(chat_history)}")
            
            # ✅ Get AI response using Gemini
            response = self.get_chatbot_response(user_message, chat_history, request.user)
            return JsonResponse(response)
        
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)
        except Exception as e:
            print("🔥 API Error:", e)
            return JsonResponse({"error": f"Chatbot service error: {str(e)}"}, status=500)

    def get_chatbot_response(self, user_message, chat_history, user):
        """Generate AI response using Google Gemini"""
        try:
            # First try Gemini
            return self.get_gemini_response(user_message, chat_history)
        except Exception as e:
            print(f"🔥 Gemini failed, using mock: {e}")
            # Fallback to smart mock responses
            return self.get_smart_mock_response(user_message)

    def get_gemini_response(self, user_message, chat_history):
        """Generate response using Google Gemini"""
        try:
            print("🔄 Initializing Gemini...")
            
            # Check if API key exists
            if not hasattr(settings, 'GEMINI_API_KEY') or not settings.GEMINI_API_KEY:
                print("❌ Gemini API key not found")
                raise Exception("Gemini API key not configured")
            
            # Configure Gemini
            genai.configure(api_key=settings.GEMINI_API_KEY)
            
            # Create model with correct name
            model = genai.GenerativeModel('gemini-1.0-pro')
            
            # Build conversation context
            system_prompt = """You are HemoBot - a friendly and knowledgeable AI assistant for the HemoVital Blood Donation Platform. 

Your role is to help users with:
- Blood donation eligibility criteria and requirements
- Donation process, safety, and what to expect  
- Blood group compatibility and matching
- Pre-donation preparation and post-donation care
- Donation frequency and guidelines
- Addressing common concerns and myths about blood donation

Always be:
- Empathetic, encouraging, and supportive
- Accurate and medically appropriate  
- Clear and easy to understand
- Focused on blood donation topics

Keep responses conversational and helpful."""

            # Build the conversation
            conversation = []
            conversation.append({"role": "user", "parts": f"{system_prompt}\n\nUser question: {user_message}"})
            
            print("🔄 Sending request to Gemini...")
            response = model.generate_content(conversation)
            
            ai_response = response.text.strip()
            print(f"✅ Gemini response received: {ai_response[:100]}...")

            # Return response with suggested questions
            return {
                "answer": ai_response,
                "suggested_questions": [
                    "What are the eligibility criteria?",
                    "How often can I donate blood?",
                    "Is blood donation safe?",
                    "What should I do before donation?"
                ]
            }

        except Exception as e:
            print(f"🔥 Gemini error: {str(e)}")
            raise Exception(f"Gemini API error: {str(e)}")

    def get_smart_mock_response(self, user_message):
        """Clean, simple responses without markdown formatting"""
        user_msg = user_message.lower()
    
    # Simple clean responses
        if any(word in user_msg for word in ['eligibility', 'criteria', 'qualify', 'eligible', 'requirements']):
            answer = """
To donate blood, you need to meet these basic requirements:

You Can Donate If:
- Age between 18-65 years
- Weight at least 50 kg (110 lbs) 
- In good general health with no infections
- Hemoglobin levels: Women 12.5g/dL+, Men 13.0g/dL+
- At least 56 days since last donation

Please Wait If:
- Pregnant or breastfeeding
- Recent surgery or illness
- Certain medications
- Tattoos/piercings in last 3 months
- Cold or fever in last 2 weeks

Visit us for a complete health screening to confirm your eligibility.
"""
    
        elif any(word in user_msg for word in ['how often', 'frequency', 'when again', 'next donation']):
            answer = """
You can donate blood at different frequencies:

Whole Blood: Every 56 days (8 weeks)
Platelets: Every 7 days 
Plasma: Every 28 days
Double Red Cells: Every 112 days

Your body replaces plasma within 24-48 hours. Red blood cells take 4-6 weeks to regenerate fully.
"""
    
        elif any(word in user_msg for word in ['safe', 'safety', 'risk', 'pain']):
            answer = """
Yes, blood donation is very safe!

We use sterile, single-use equipment for every donor. Trained medical staff monitor the entire process. 

The donation takes only 10-15 minutes. Most people feel completely normal afterward. We provide refreshments and rest time after donation.

Your safety and the safety of blood recipients are our top priorities.
"""
    
        elif any(word in user_msg for word in ['before', 'prepare', 'preparation']):
            answer = """
Before donating blood:

Do:
- Eat a healthy meal
- Drink plenty of water
- Get good sleep
- Bring ID

Avoid:
- Fatty foods
- Alcohol for 24 hours
- Strenuous exercise

Wear comfortable clothing. The entire process takes about 30-45 minutes.
"""
    
        elif any(word in user_msg for word in ['blood group', 'blood type', 'compatibility']):
            answer = """
Blood Group Compatibility:

A+ can donate to: A+, AB+
B+ can donate to: B+, AB+
AB+ can donate to: AB+ (Universal recipient)
O+ can donate to: A+, B+, AB+, O+

A- can donate to: A+, A-, AB+, AB-
B- can donate to: B+, B-, AB+, AB-
AB- can donate to: AB+, AB-
O- can donate to: All types (Universal donor)

O negative blood is always in high demand for emergencies.
"""
    
        elif any(word in user_msg for word in ['benefit', 'advantage', 'why donate']):
            answer = """
Benefits of Blood Donation:

For You:
- Free health checkup
- Burns 650 calories
- May reduce heart disease risk
- Helps produce new blood cells

For Others:
- Saves up to 3 lives
- Helps cancer patients
- Supports surgery patients
- Aids accident victims

Your donation makes a real difference in people's lives.
"""
    
        elif any(word in user_msg for word in ['hello', 'hi', 'hey', 'namaste']):
            answer = """
Hello! I'm HemoBot, your blood donation assistant.

I can help you with:
- Eligibility requirements
- Donation process
- Safety information  
- Blood groups
- Preparation tips

What would you like to know about blood donation?
"""
    
        else:
            answer = """
I can help with blood donation questions!

Ask me about:
- Eligibility criteria
- Donation process and safety
- Blood group information
- Preparation and recovery
- Donation frequency

What specific information are you looking for?
"""

        return {
        "answer": answer.strip(),
        "suggested_questions": [
            "What are the eligibility criteria?",
            "How often can I donate blood?",
            "Is blood donation safe?",
            "What should I do before donation?"
        ]
    }


# ============================================================================ #
# 10. UTILITY VIEWS
# ============================================================================ #

class MarkNotificationReadView(LoginRequiredMixin, View):
    def post(self, request, notification_id, *args, **kwargs):
        notification = get_object_or_404(
            Notification, 
            id=notification_id, 
            recipient=request.user
        )
        notification.is_read = True
        notification.save()
        return JsonResponse({'status': 'success'})

class ClearNotificationsView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
        messages.success(request, "All notifications marked as read.")
        return redirect(request.META.get('HTTP_REFERER', 'core:dashboard_redirect'))

# ============================================================================ #
# 11. ERROR HANDLING
# ============================================================================ #

def handler404(request, exception):
    return render(request, 'core/404.html', status=404)

def handler500(request):
    return render(request, 'core/500.html', status=500)

# ============================================================================ #
# AI ANALYTICS VIEWS
# ============================================================================ #

class AIDonorMatchingView(HospitalRequiredMixin, View):
    """AI-Powered Donor Matching Results"""
    template_name = 'core/ai_donor_matching.html'
    
    def get(self, request, request_id, *args, **kwargs):
        blood_request = get_object_or_404(BloodRequest, id=request_id, hospital=request.user)
        matching_results = services.advanced_donor_matching(blood_request)
        
        context = {
            'blood_request': blood_request,
            'matching_results': matching_results,
            'total_matches': len(matching_results),
            'top_matches': matching_results[:10]  # Show top 10 matches
        }
        
        return render(request, self.template_name, context)

class BloodDemandPredictionView(HospitalRequiredMixin, TemplateView):
    """Blood Demand Prediction Dashboard"""
    template_name = 'core/blood_demand_prediction.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        predictions = services.predict_blood_demand_advanced(self.request.user)
        
        context.update({
            'predictions': predictions,
            'prediction_days': 7,
            'last_updated': timezone.now()
        })
        
        return context

class DonorRetentionAnalyticsView(HospitalRequiredMixin, TemplateView):
    """Donor Retention Analytics Dashboard"""
    template_name = 'core/donor_retention_analytics.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        retention_data = services.analyze_donor_retention_risk(self.request.user)
        
        context.update({
            'retention_data': retention_data,
            'high_risk_donors': retention_data['high_risk'][:10],  # Top 10 high-risk
            'summary_stats': retention_data['summary_stats']
        })
        
        return context
# ============================================================================ #
# AI ANALYTICS DASHBOARD VIEWS
# ============================================================================ #

class AIAnalyticsDashboardView(HospitalRequiredMixin, TemplateView):
    """Comprehensive AI Analytics Dashboard"""
    template_name = 'core/ai_analytics_dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        hospital = self.request.user
        
        # Get all AI insights
        context.update({
            'demand_predictions': services.predict_blood_demand_advanced(hospital),
            'donor_retention': services.analyze_donor_retention_risk(hospital),
            'matching_effectiveness': self.get_matching_effectiveness(hospital),
            'ai_insights': self.get_ai_insights(hospital),
            'performance_metrics': self.get_performance_metrics(hospital)
        })
        
        return context
    
    def get_matching_effectiveness(self, hospital):
        """Calculate matching effectiveness metrics"""
        recent_requests = BloodRequest.objects.filter(
            hospital=hospital,
            created_at__gte=timezone.now() - timedelta(days=30)
        )
        
        total_requests = recent_requests.count()
        fulfilled_requests = recent_requests.filter(fulfillment_percentage=100).count()
        
        return {
            'total_requests': total_requests,
            'fulfilled_requests': fulfilled_requests,
            'success_rate': (fulfilled_requests / total_requests * 100) if total_requests > 0 else 0,
            'avg_response_time': self.calculate_avg_response_time(hospital)
        }
    
    def calculate_avg_response_time(self, hospital):
        """Calculate average response time for blood requests"""
        recent_fulfilled_requests = BloodRequest.objects.filter(
            hospital=hospital,
            fulfillment_percentage=100,
            created_at__gte=timezone.now() - timedelta(days=30)
        )
        
        total_hours = 0
        count = 0
        
        for request in recent_fulfilled_requests:
            first_response = Donation.objects.filter(
                blood_request=request
            ).order_by('created_at').first()
            
            if first_response:
                response_time = first_response.created_at - request.created_at
                total_hours += response_time.total_seconds() / 3600
                count += 1
        
        return round(total_hours / count, 1) if count > 0 else 0
    
    def get_ai_insights(self, hospital):
        """Get AI-generated insights and recommendations"""
        insights = []
        
        # Demand insights
        demand_predictions = services.predict_blood_demand_advanced(hospital)
        for blood_group, prediction in demand_predictions.items():
            if prediction['confidence_score'] > 0.7:
                insights.append({
                    'type': 'demand',
                    'title': f"High demand predicted for {blood_group}",
                    'message': f"Expected {prediction['predicted_demand']} units in next 7 days",
                    'priority': 'high' if prediction['predicted_demand'] > 5 else 'medium'
                })
        
        # Retention insights
        retention_data = services.analyze_donor_retention_risk(hospital)
        if retention_data['summary_stats']['high_risk_count'] > 0:
            insights.append({
                'type': 'retention',
                'title': "Donor retention risk detected",
                'message': f"{retention_data['summary_stats']['high_risk_count']} donors at high risk of churning",
                'priority': 'high'
            })
        
        return insights[:5]  # Top 5 insights
    
    def get_performance_metrics(self, hospital):
        """Get overall performance metrics"""
        return {
            'total_donors_engaged': Donation.objects.filter(hospital=hospital).values('donor').distinct().count(),
            'total_blood_units': Donation.objects.filter(
                hospital=hospital, 
                status=Donation.DonationStatus.COMPLETED
            ).aggregate(total=Sum('units_donated'))['total'] or 0,
            'avg_fulfillment_time': self.calculate_avg_fulfillment_time(hospital),
            'donor_satisfaction': self.estimate_donor_satisfaction(hospital)
        }
    
    def calculate_avg_fulfillment_time(self, hospital):
        """Calculate average time to fulfill blood requests"""
        # Implementation for fulfillment time calculation
        return "24h"  # Placeholder
    
    def estimate_donor_satisfaction(self, hospital):
        """Estimate donor satisfaction score"""
        # Implementation for satisfaction estimation
        return "4.2/5"  # Placeholder