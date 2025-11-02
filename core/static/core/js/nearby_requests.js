// Add this to your template
document.addEventListener('DOMContentLoaded', function() {
    const donorForm = document.getElementById('donorForm');
    
    if (donorForm) {
        donorForm.addEventListener('submit', function(e) {
            e.preventDefault();
            
            // Get form values
            const age = document.getElementById('id_age').value;
            const weight = document.getElementById('id_weight').value;
            const hasDisease = document.getElementById('id_has_disease').checked;
            const feelingWell = document.getElementById('id_feeling_well').checked;
            const lastMeal = document.getElementById('id_last_meal').value;
            
            // Client-side validation
            let isValid = true;
            let errorMessage = '';
            
            if (!age || age < 18 || age > 65) {
                isValid = false;
                errorMessage = 'Age must be between 18 and 65 years.';
            } else if (!weight || weight < 50) {
                isValid = false;
                errorMessage = 'Weight must be at least 50 kg.';
            } else if (!hasDisease) {
                isValid = false;
                errorMessage = 'Please confirm you are free from diseases.';
            } else if (!feelingWell) {
                isValid = false;
                errorMessage = 'Please confirm you are feeling well.';
            } else if (!lastMeal) {
                isValid = false;
                errorMessage = 'Please select when you had your last meal.';
            }
            
            if (!isValid) {
                alert(errorMessage);
                return false;
            }
            
            // If validation passes, submit the form
            this.submit();
        });
    }
    
    // Modal open function
    window.openDonorModal = function(requestId) {
        document.getElementById('modal_request_id').value = requestId;
        document.getElementById('donorModal').style.display = 'block';
    }
    
    // Modal close function
    document.querySelector('.close').addEventListener('click', function() {
        document.getElementById('donorModal').style.display = 'none';
    });

// Modal functionality
document.addEventListener('DOMContentLoaded', function() {
    const modal = document.getElementById('donorModal');
    const closeBtn = document.querySelector('.close');
    const form = document.getElementById('donorForm');
    
    // Close modal when clicking outside
    window.addEventListener('click', function(e) {
        if (e.target === modal) {
            modal.style.display = 'none';
        }
    });
    
    // Close modal with escape key
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape' && modal.style.display === 'block') {
            modal.style.display = 'none';
        }
    });
    
    // Form submission
    if (form) {
        form.addEventListener('submit', function(e) {
            const submitBtn = this.querySelector('.btn-action.primary');
            submitBtn.classList.add('loading');
            submitBtn.textContent = 'Submitting...';
        });
    }
});

// Function to open modal
function openDonorModal(requestId) {
    document.getElementById('modal_request_id').value = requestId;
    document.getElementById('donorModal').style.display = 'block';
    
    // Focus on first input
    setTimeout(() => {
        const firstInput = document.querySelector('#donorForm input');
        if (firstInput) firstInput.focus();
    }, 100);
}

});