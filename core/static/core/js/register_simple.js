// register_simple.js - Enhanced with new functionality

document.addEventListener('DOMContentLoaded', function() {
    // ==========================================
    // 1. ROLE TAB SWITCHING (Existing)
    // ==========================================
    const roleTabs = document.querySelectorAll('.role-tab');
    const authForms = document.querySelectorAll('.auth-form');
    
    roleTabs.forEach(tab => {
        tab.addEventListener('click', function() {
            const targetForm = this.getAttribute('data-form');
            
            // Update active tab
            roleTabs.forEach(t => t.classList.remove('active'));
            this.classList.add('active');
            
            // Show target form, hide others
            authForms.forEach(form => {
                if (form.id === targetForm) {
                    form.style.display = 'block';
                    form.classList.add('active');
                } else {
                    form.style.display = 'none';
                    form.classList.remove('active');
                }
            });
        });
    });

    // ==========================================
    // 2. FORM SUBMISSION HANDLING (NEW)
    // ==========================================
    const userForm = document.getElementById('user-form');
    const hospitalForm = document.getElementById('hospital-form');
    
    if (userForm) {
        userForm.addEventListener('submit', function(e) {
            handleFormSubmission(e, this, 'user-submit-btn', 'user-form-feedback');
        });
    }
    
    if (hospitalForm) {
        hospitalForm.addEventListener('submit', function(e) {
            handleFormSubmission(e, this, 'hospital-submit-btn', 'hospital-form-feedback');
        });
    }

    // ==========================================
    // 3. FORM VALIDATION & FEEDBACK (NEW)
    // ==========================================
    function handleFormSubmission(event, form, submitBtnId, feedbackId) {
        event.preventDefault();
        
        const submitBtn = document.getElementById(submitBtnId);
        const feedback = document.getElementById(feedbackId);
        const btnText = submitBtn.querySelector('.btn-text');
        const btnSpinner = submitBtn.querySelector('.btn-spinner');
        
        // Show loading state
        btnText.style.display = 'none';
        btnSpinner.style.display = 'inline-block';
        submitBtn.disabled = true;
        
        // Clear previous feedback
        if (feedback) {
            feedback.style.display = 'none';
            feedback.innerHTML = '';
        }
        
        // Simple validation
        if (validateForm(form)) {
            // If validation passes, submit the form
            form.submit();
        } else {
            // If validation fails, show error and reset button
            showFeedback(feedback, 'Please fill all required fields correctly.', 'error');
            resetButtonState(submitBtn, btnText, btnSpinner);
        }
    }
    
    function validateForm(form) {
        let isValid = true;
        const requiredFields = form.querySelectorAll('[required]');
        
        requiredFields.forEach(field => {
            if (!field.value.trim()) {
                isValid = false;
                highlightFieldError(field);
            } else {
                removeFieldError(field);
            }
        });
        
        return isValid;
    }
    
    function highlightFieldError(field) {
        field.style.borderColor = '#e74c3c';
        field.parentElement.classList.add('has-error');
    }
    
    function removeFieldError(field) {
        field.style.borderColor = '';
        field.parentElement.classList.remove('has-error');
    }
    
    function showFeedback(feedbackElement, message, type) {
        if (feedbackElement) {
            feedbackElement.innerHTML = message;
            feedbackElement.className = `form-feedback ${type}-feedback`;
            feedbackElement.style.display = 'block';
        }
    }
    
    function resetButtonState(submitBtn, btnText, btnSpinner) {
        btnText.style.display = 'inline-block';
        btnSpinner.style.display = 'none';
        submitBtn.disabled = false;
    }

    // ==========================================
    // 4. REAL-TIME FORM VALIDATION (NEW)
    // ==========================================
    const allForms = document.querySelectorAll('form');
    allForms.forEach(form => {
        const inputs = form.querySelectorAll('input, select, textarea');
        
        inputs.forEach(input => {
            input.addEventListener('blur', function() {
                if (this.hasAttribute('required') && !this.value.trim()) {
                    highlightFieldError(this);
                } else {
                    removeFieldError(this);
                }
            });
            
            input.addEventListener('input', function() {
                if (this.value.trim()) {
                    removeFieldError(this);
                }
            });
        });
    });

    // ==========================================
    // 5. PASSWORD STRENGTH INDICATOR (NEW)
    // ==========================================
    const passwordFields = document.querySelectorAll('input[type="password"]');
    passwordFields.forEach(passwordField => {
        passwordField.addEventListener('input', function() {
            checkPasswordStrength(this.value, this);
        });
    });
    
    function checkPasswordStrength(password, field) {
        // Simple password strength check
        let strength = 0;
        
        if (password.length >= 8) strength++;
        if (password.match(/[a-z]/) && password.match(/[A-Z]/)) strength++;
        if (password.match(/\d/)) strength++;
        if (password.match(/[^a-zA-Z\d]/)) strength++;
        
        // Visual feedback (using existing CSS classes)
        const parent = field.parentElement;
        parent.classList.remove('password-weak', 'password-medium', 'password-strong');
        
        if (password.length > 0) {
            if (strength <= 2) {
                parent.classList.add('password-weak');
            } else if (strength === 3) {
                parent.classList.add('password-medium');
            } else if (strength >= 4) {
                parent.classList.add('password-strong');
            }
        }
    }
});