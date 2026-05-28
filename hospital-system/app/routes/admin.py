from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import User, Hospital, Appointment, MedicalRecord, PassportPermission
from app.models import generate_patient_id
from functools import wraps
from datetime import datetime

admin_bp = Blueprint('admin', __name__)

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    stats = {
        'total_patients': User.query.filter_by(role='patient').count(),
        'total_doctors': User.query.filter_by(role='doctor').count(),
        'total_hospitals': Hospital.query.count(),
        'total_appointments': Appointment.query.count(),
        'total_records': MedicalRecord.query.count(),
        'active_permissions': PassportPermission.query.filter_by(is_active=True).count(),
    }
    recent_users = User.query.order_by(User.created_at.desc()).limit(10).all()
    recent_appointments = Appointment.query.order_by(Appointment.created_at.desc()).limit(10).all()
    return render_template('admin/dashboard.html', stats=stats,
                           recent_users=recent_users, recent_appointments=recent_appointments)

@admin_bp.route('/hospitals')
@login_required
@admin_required
def hospitals():
    hospitals = Hospital.query.order_by(Hospital.name).all()
    return render_template('admin/hospitals.html', hospitals=hospitals)

@admin_bp.route('/hospitals/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_hospital():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        address = request.form.get('address', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip().lower()
        specialties = request.form.get('specialties', '').strip()

        if not name or not address:
            flash('Name and address are required.', 'danger')
        else:
            h = Hospital(name=name, address=address, phone=phone,
                         email=email, specialties=specialties)
            db.session.add(h)
            db.session.commit()
            flash('Hospital added.', 'success')
            return redirect(url_for('admin.hospitals'))
    return render_template('admin/add_hospital.html')

@admin_bp.route('/hospitals/<int:hid>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_hospital(hid):
    h = Hospital.query.get_or_404(hid)
    if request.method == 'POST':
        h.name = request.form.get('name', h.name).strip()
        h.address = request.form.get('address', h.address).strip()
        h.phone = request.form.get('phone', '').strip()
        h.email = request.form.get('email', '').strip().lower()
        h.specialties = request.form.get('specialties', '').strip()
        db.session.commit()
        flash('Hospital updated.', 'success')
        return redirect(url_for('admin.hospitals'))
    return render_template('admin/add_hospital.html', hospital=h)

@admin_bp.route('/users')
@login_required
@admin_required
def users():
    role_filter = request.args.get('role', 'all')
    query = User.query
    if role_filter != 'all':
        query = query.filter_by(role=role_filter)
    users = query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=users, role_filter=role_filter)

@admin_bp.route('/users/<int:uid>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_user(uid):
    user = User.query.get_or_404(uid)
    if user.id == current_user.id:
        flash('You cannot deactivate your own account.', 'warning')
    else:
        user.is_active = not user.is_active
        db.session.commit()
        flash(f'User {"activated" if user.is_active else "deactivated"}.', 'info')
    return redirect(url_for('admin.users'))

@admin_bp.route('/users/add-doctor', methods=['GET', 'POST'])
@login_required
@admin_required
def add_doctor():
    hospitals = Hospital.query.all()
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        specialty = request.form.get('specialty', '').strip()
        hospital_id = request.form.get('hospital_id')
        phone = request.form.get('phone', '').strip()

        if not all([full_name, email, password, hospital_id]):
            flash('All required fields must be filled.', 'danger')
        elif User.query.filter_by(email=email).first():
            flash('Email already exists.', 'danger')
        else:
            doc = User(full_name=full_name, email=email, role='doctor',
                       specialty=specialty, hospital_id=int(hospital_id), phone=phone)
            doc.set_password(password)
            db.session.add(doc)
            db.session.commit()
            flash('Doctor account created.', 'success')
            return redirect(url_for('admin.users'))
    return render_template('admin/add_doctor.html', hospitals=hospitals)
