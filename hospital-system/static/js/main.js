// MediConnect - Main JavaScript

// ---- DARK MODE ----
function toggleDark() {
    const html = document.getElementById('html-root');
    const isDark = html.getAttribute('data-theme') === 'dark';
    html.setAttribute('data-theme', isDark ? 'light' : 'dark');
    localStorage.setItem('theme', isDark ? 'light' : 'dark');
    updateToggleIcon();
}

function updateToggleIcon() {
    const btn = document.getElementById('darkToggle');
    if (!btn) return;
    const isDark = document.getElementById('html-root').getAttribute('data-theme') === 'dark';
    btn.textContent = isDark ? '☀️' : '🌙';
    btn.title = isDark ? 'Switch to light mode' : 'Switch to dark mode';
}

document.addEventListener('DOMContentLoaded', updateToggleIcon);

// Auto-dismiss flash messages after 5s
document.addEventListener('DOMContentLoaded', function () {
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(function (alert) {
        setTimeout(function () {
            alert.style.opacity = '0';
            alert.style.transition = 'opacity .4s';
            setTimeout(function () { alert.remove(); }, 400);
        }, 5000);
    });
});

// Password visibility toggle
function togglePassword(fieldId) {
    const field = document.getElementById(fieldId);
    if (!field) return;
    field.type = field.type === 'password' ? 'text' : 'password';
}

// Copy to clipboard
function copyToClipboard(text) {
    if (navigator.clipboard) {
        navigator.clipboard.writeText(text);
    } else {
        const el = document.createElement('textarea');
        el.value = text;
        document.body.appendChild(el);
        el.select();
        document.execCommand('copy');
        document.body.removeChild(el);
    }
}

// Dynamic doctor loading for booking page
const hospitalSelect = document.getElementById('hospital_id');
if (hospitalSelect) {
    hospitalSelect.addEventListener('change', function () {
        const hospitalId = this.value;
        const doctorSelect = document.getElementById('doctor_id');
        if (!doctorSelect || !hospitalId) return;

        doctorSelect.innerHTML = '<option value="">Loading...</option>';
        fetch(`/patient/api/doctors?hospital_id=${hospitalId}`)
            .then(r => r.json())
            .then(doctors => {
                doctorSelect.innerHTML = '<option value="">-- Choose a doctor --</option>';
                doctors.forEach(d => {
                    const opt = document.createElement('option');
                    opt.value = d.id;
                    opt.textContent = `Dr. ${d.name}${d.specialty ? ' (' + d.specialty + ')' : ''}`;
                    doctorSelect.appendChild(opt);
                });
            })
            .catch(() => {
                doctorSelect.innerHTML = '<option value="">Error loading doctors</option>';
            });
    });
}

// Confirm destructive actions
document.querySelectorAll('[data-confirm]').forEach(function (el) {
    el.addEventListener('click', function (e) {
        if (!confirm(this.dataset.confirm)) {
            e.preventDefault();
        }
    });
});

// Passport ID uppercase enforcement
const passportInput = document.querySelector('input[name="passport_id"]');
if (passportInput) {
    passportInput.addEventListener('input', function () {
        this.value = this.value.toUpperCase();
    });
}
