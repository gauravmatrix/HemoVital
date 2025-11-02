// login.js - Enhanced with new functionality

document.addEventListener('DOMContentLoaded', function() {
    // ==========================================
    // 1. PASSWORD VISIBILITY TOGGLE (Existing)
    // ==========================================
    const passwordToggle = document.getElementById('password-toggle');
    const passwordField = document.querySelector('input[type="password"]');
    
    if (passwordToggle && passwordField) {
        passwordToggle.addEventListener('click', function() {
            const type = passwordField.getAttribute('type') === 'password' ? 'text' : 'password';
            passwordField.setAttribute('type', type);
            
            // Toggle eye icon
            const icon = this.querySelector('i');
            if (type === 'text') {
                icon.classList.remove('fa-eye');
                icon.classList.add('fa-eye-slash');
            } else {
                icon.classList.remove('fa-eye-slash');
                icon.classList.add('fa-eye');
            }
        });
    }

    // ==========================================
    // 2. LOGIN FORM ENHANCEMENTS (NEW)
    // ==========================================
    const loginForm = document.getElementById('login-form');
    const loginSubmitBtn = document.getElementById('login-submit-btn');
    
    if (loginForm && loginSubmitBtn) {
        loginForm.addEventListener('submit', function(e) {
            handleLoginSubmission(e, this, loginSubmitBtn);
        });
    }

    function handleLoginSubmission(event, form, submitBtn) {
        event.preventDefault();
        
        const btnText = submitBtn.querySelector('.btn-text');
        const btnSpinner = submitBtn.querySelector('.btn-spinner');
        const feedback = document.getElementById('login-feedback');
        
        // Show loading state
        btnText.style.display = 'none';
        btnSpinner.style.display = 'inline-block';
        submitBtn.disabled = true;
        
        // Clear previous feedback
        if (feedback) {
            feedback.style.display = 'none';
            feedback.innerHTML = '';
        }
        
        // Basic validation
        const email = form.querySelector('input[type="text"]');
        const password = form.querySelector('input[type="password"]');
        
        if (!email.value.trim() || !password.value.trim()) {
            showLoginFeedback(feedback, 'Please enter both email and password.', 'error');
            resetLoginButton(submitBtn, btnText, btnSpinner);
            return;
        }
        
        // Email format validation
        if (!isValidEmail(email.value)) {
            showLoginFeedback(feedback, 'Please enter a valid email address.', 'error');
            resetLoginButton(submitBtn, btnText, btnSpinner);
            return;
        }
        
        // If all validations pass, submit the form
        form.submit();
    }
    
    function isValidEmail(email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    }
    
    function showLoginFeedback(feedbackElement, message, type) {
        if (feedbackElement) {
            feedbackElement.innerHTML = message;
            feedbackElement.className = `form-feedback ${type}-feedback`;
            feedbackElement.style.display = 'block';
            
            // Auto-hide after 5 seconds
            setTimeout(() => {
                feedbackElement.style.display = 'none';
            }, 5000);
        }
    }
    
    function resetLoginButton(submitBtn, btnText, btnSpinner) {
        setTimeout(() => {
            btnText.style.display = 'inline-block';
            btnSpinner.style.display = 'none';
            submitBtn.disabled = false;
        }, 1000);
    }

    // ==========================================
    // 3. REMEMBER ME FUNCTIONALITY (NEW)
    // ==========================================
    const rememberMe = document.getElementById('remember_me');
    
    // Check if remember me was previously set
    if (localStorage.getItem('hemovital_remember_email')) {
        const emailField = document.querySelector('input[type="text"]');
        if (emailField) {
            emailField.value = localStorage.getItem('hemovital_remember_email');
            if (rememberMe) rememberMe.checked = true;
        }
    }
    
    // Save email if remember me is checked
    if (rememberMe) {
        rememberMe.addEventListener('change', function() {
            const emailField = document.querySelector('input[type="text"]');
            if (this.checked && emailField.value) {
                localStorage.setItem('hemovital_remember_email', emailField.value);
            } else {
                localStorage.removeItem('hemovital_remember_email');
            }
        });
    }

    // ==========================================
    // 4. ENTER KEY SUBMISSION (NEW)
    // ==========================================
    document.addEventListener('keypress', function(e) {
        if (e.key === 'Enter' && loginForm) {
            const activeElement = document.activeElement;
            if (activeElement.tagName === 'INPUT' && !activeElement.type === 'submit') {
                loginForm.dispatchEvent(new Event('submit'));
            }
        }
    });

    // ==========================================
    // 5. AUTO-FOCUS ON EMAIL FIELD (NEW)
    // ==========================================
    const emailField = document.querySelector('input[type="text"]');
    if (emailField && !emailField.value) {
        emailField.focus();
    }

    // Add this to login.js
    const forgotPasswordLink = document.querySelector('.forgot-password-link');
    if (forgotPasswordLink) {
    forgotPasswordLink.addEventListener('click', function(e) {
        e.preventDefault();
        window.location.href = "{% url 'core:password_reset' %}";
    });
    }
});