// Delhi High Court Scraper - Client-side JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Auto-dismiss alerts after 5 seconds
    setTimeout(function() {
        var alerts = document.querySelectorAll('.alert-dismissible');
        alerts.forEach(function(alert) {
            var bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        });
    }, 5000);

    // Form validation and enhancements
    const searchForm = document.getElementById('searchForm');
    if (searchForm) {
        searchForm.addEventListener('submit', function(e) {
            const submitBtn = document.getElementById('searchBtn');
            const caseNumber = document.getElementById('case_number').value;
            
            // Validate case number format
            if (!/^\d+$/.test(caseNumber)) {
                e.preventDefault();
                showAlert('Please enter only numbers in the case number field', 'warning');
                return false;
            }
            
            // Show loading state
            if (submitBtn) {
                submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status"></span>Searching...';
                submitBtn.disabled = true;
            }
        });
        
        // Case number input formatting
        const caseNumberInput = document.getElementById('case_number');
        if (caseNumberInput) {
            caseNumberInput.addEventListener('input', function(e) {
                // Remove non-numeric characters
                let value = e.target.value.replace(/[^0-9]/g, '');
                // Limit to reasonable length
                if (value.length > 10) {
                    value = value.substring(0, 10);
                }
                e.target.value = value;
            });
            
            caseNumberInput.addEventListener('paste', function(e) {
                setTimeout(() => {
                    let value = e.target.value.replace(/[^0-9]/g, '');
                    if (value.length > 10) {
                        value = value.substring(0, 10);
                    }
                    e.target.value = value;
                }, 1);
            });
        }
    }

    // PDF download handling
    const pdfLinks = document.querySelectorAll('a[href*="download_pdf"]');
    pdfLinks.forEach(function(link) {
        link.addEventListener('click', function(e) {
            const btn = this;
            const originalContent = btn.innerHTML;
            
            // Show loading state
            btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1" role="status"></span>Downloading...';
            btn.classList.add('disabled');
            
            // Reset after download starts (5 seconds timeout)
            setTimeout(function() {
                btn.innerHTML = originalContent;
                btn.classList.remove('disabled');
            }, 5000);
            
            // Track download
            if (typeof gtag !== 'undefined') {
                gtag('event', 'pdf_download', {
                    'event_category': 'engagement',
                    'event_label': btn.getAttribute('href')
                });
            }
        });
    });

    // Copy case information functionality
    const copyButtons = document.querySelectorAll('.copy-case-info');
    copyButtons.forEach(function(button) {
        button.addEventListener('click', function() {
            const caseInfo = this.dataset.caseInfo;
            navigator.clipboard.writeText(caseInfo).then(function() {
                showAlert('Case information copied to clipboard!', 'success');
            }).catch(function() {
                showAlert('Failed to copy to clipboard', 'error');
            });
        });
    });

    // Search suggestions (case type)
    const caseTypeSelect = document.getElementById('case_type');
    if (caseTypeSelect) {
        caseTypeSelect.addEventListener('change', function() {
            const selectedType = this.value;
            updateCaseTypeInfo(selectedType);
        });
    }

    // Real-time search validation
    const formInputs = document.querySelectorAll('#searchForm input, #searchForm select');
    formInputs.forEach(function(input) {
        input.addEventListener('change', validateSearchForm);
        input.addEventListener('input', validateSearchForm);
    });

    // CAPTCHA refresh functionality
    const captchaRefreshBtn = document.getElementById('refreshCaptcha');
    if (captchaRefreshBtn) {
        captchaRefreshBtn.addEventListener('click', function() {
            location.reload(); // Simple refresh for now
        });
    }

    // Keyboard shortcuts
    document.addEventListener('keydown', function(e) {
        // Ctrl/Cmd + Enter to submit form
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
            const searchForm = document.getElementById('searchForm');
            if (searchForm) {
                searchForm.submit();
            }
        }
        
        // Escape to clear form
        if (e.key === 'Escape') {
            const searchForm = document.getElementById('searchForm');
            if (searchForm) {
                searchForm.reset();
            }
        }
    });
});

// Utility functions
function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type === 'error' ? 'danger' : type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    // Insert at top of main content
    const mainContent = document.querySelector('main');
    if (mainContent) {
        mainContent.insertBefore(alertDiv, mainContent.firstChild);
        
        // Auto-dismiss after 5 seconds
        setTimeout(function() {
            const bsAlert = new bootstrap.Alert(alertDiv);
            bsAlert.close();
        }, 5000);
    }
}

function updateCaseTypeInfo(caseType) {
    const infoMap = {
        'W.P.(C)': 'Writ Petition (Civil) - Constitutional remedy for violation of fundamental rights',
        'CRL.A.': 'Criminal Appeal - Appeal against conviction/acquittal in criminal cases',
        'BAIL APPLN.': 'Bail Application - Application for release on bail in criminal matters',
        'CRL.M.C.': 'Criminal Miscellaneous Case - Various criminal matters and applications',
        'FAO': 'First Appeal from Order - Appeal from orders of lower courts',
        'RFA': 'Regular First Appeal - Appeal in civil matters',
        'CS(OS)': 'Civil Suit (Original Side) - Civil disputes on original side',
        'ARB.P.': 'Arbitration Petition - Matters related to arbitration proceedings'
    };
    
    const infoText = infoMap[caseType];
    if (infoText) {
        // Show tooltip or info box with case type description
        console.log(`Selected case type: ${caseType} - ${infoText}`);
    }
}

function validateSearchForm() {
    const caseType = document.getElementById('case_type')?.value;
    const caseNumber = document.getElementById('case_number')?.value;
    const caseYear = document.getElementById('case_year')?.value;
    const submitBtn = document.getElementById('searchBtn');
    
    if (submitBtn) {
        const isValid = caseType && caseNumber && caseYear && /^\d+$/.test(caseNumber);
        submitBtn.disabled = !isValid;
        
        if (isValid) {
            submitBtn.classList.remove('btn-outline-primary');
            submitBtn.classList.add('btn-primary');
        } else {
            submitBtn.classList.remove('btn-primary');
            submitBtn.classList.add('btn-outline-primary');
        }
    }
}

// Enhanced error handling
window.addEventListener('error', function(e) {
    console.error('JavaScript error:', e.error);
    // Could send error reports to server here
});

// Performance monitoring
window.addEventListener('load', function() {
    if ('performance' in window) {
        const loadTime = performance.now();
        console.log(`Page loaded in ${loadTime.toFixed(2)}ms`);
    }
});

// Service worker registration (if needed for offline functionality)
if ('serviceWorker' in navigator) {
    window.addEventListener('load', function() {
        // Uncomment if you want to implement service worker
        // navigator.serviceWorker.register('/sw.js');
    });
}

// Theme handling
function toggleTheme() {
    const html = document.documentElement;
    const currentTheme = html.getAttribute('data-bs-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    html.setAttribute('data-bs-theme', newTheme);
    localStorage.setItem('theme', newTheme);
}

// Load saved theme
const savedTheme = localStorage.getItem('theme') || 'dark';
document.documentElement.setAttribute('data-bs-theme', savedTheme);
