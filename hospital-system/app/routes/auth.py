from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models import User, Hospital, generate_patient_id
from datetime import datetime

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('auth.dashboard'))
    return render_template('auth/landing.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('auth.dashboard'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password) and user.is_active:
            login_user(user, remember=request.form.get('remember') == 'on')
            next_page = request.args.get('next')
            flash(f'Welcome back, {user.full_name}!', 'success')
            if next_page:
                return redirect(next_page)
            return redirect(url_for('auth.dashboard'))
        flash('Invalid email or password.', 'danger')
    return render_template('auth/login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('auth.dashboard'))
    hospitals = Hospital.query.all()
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        role = request.form.get('role', 'patient')
        phone = request.form.get('phone', '').strip()
        gender = request.form.get('gender', '')
        dob_str = request.form.get('date_of_birth', '')
        address = request.form.get('address', '').strip()
        hospital_id = request.form.get('hospital_id') or None
        specialty = request.form.get('specialty', '').strip()

        if not all([full_name, email, password, confirm]):
            flash('Please fill in all required fields.', 'danger')
            return render_template('auth/register.html', hospitals=hospitals)
        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register.html', hospitals=hospitals)
        if len(password) < 8:
            flash('Password must be at least 8 characters.', 'danger')
            return render_template('auth/register.html', hospitals=hospitals)
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return render_template('auth/register.html', hospitals=hospitals)

        user = User(
            full_name=full_name,
            email=email,
            role=role,
            phone=phone,
            gender=gender,
            address=address,
            specialty=specialty if role == 'doctor' else None,
            hospital_id=int(hospital_id) if hospital_id and role == 'doctor' else None
        )
        user.set_password(password)
        if role == 'patient':
            user.patient_id = generate_patient_id()
        if dob_str:
            try:
                user.date_of_birth = datetime.strptime(dob_str, '%Y-%m-%d').date()
            except ValueError:
                pass

        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/register.html', hospitals=hospitals)

@auth_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'patient':
        return redirect(url_for('patient.dashboard'))
    elif current_user.role == 'doctor':
        return redirect(url_for('hospital.dashboard'))
    elif current_user.role == 'admin':
        return redirect(url_for('admin.dashboard'))
    return redirect(url_for('auth.login'))

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.index'))
