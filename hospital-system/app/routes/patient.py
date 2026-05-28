from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import (User, Hospital, Appointment, MedicalRecord,
                         PassportPermission, PassportAccessLog, Notification)
from app.utils.encryption import decrypt
from datetime import datetime, date
from functools import wraps

patient_bp = Blueprint('patient', __name__)

def patient_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'patient':
            flash('Access denied.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

@patient_bp.route('/dashboard')
@login_required
@patient_required
def dashboard():
    upcoming = Appointment.query.filter_by(
        patient_id=current_user.id
    ).filter(
        Appointment.status.in_(['pending', 'confirmed']),
        Appointment.appointment_date >= date.today()
    ).order_by(Appointment.appointment_date, Appointment.appointment_time).limit(5).all()

    recent_records = MedicalRecord.query.filter_by(
        patient_id=current_user.id
    ).order_by(MedicalRecord.record_date.desc()).limit(5).all()

    notifications = Notification.query.filter_by(
        user_id=current_user.id, is_read=False
    ).order_by(Notification.created_at.desc()).limit(5).all()

    total_appointments = Appointment.query.filter_by(patient_id=current_user.id).count()
    total_records = MedicalRecord.query.filter_by(patient_id=current_user.id).count()
    active_permissions = PassportPermission.query.filter_by(
        patient_id=current_user.id, is_active=True
    ).count()

    return render_template('patient/dashboard.html',
                           upcoming=upcoming,
                           recent_records=recent_records,
                           notifications=notifications,
                           total_appointments=total_appointments,
                           total_records=total_records,
                           active_permissions=active_permissions)

@patient_bp.route('/book', methods=['GET', 'POST'])
@login_required
@patient_required
def book_appointment():
    hospitals = Hospital.query.all()
    doctors = []
    selected_hospital = None

    if request.method == 'POST':
        hospital_id = request.form.get('hospital_id')
        doctor_id = request.form.get('doctor_id')
        appt_date = request.form.get('appointment_date')
        appt_time = request.form.get('appointment_time')
        reason = request.form.get('reason', '').strip()

        if not all([hospital_id, doctor_id, appt_date, appt_time]):
            flash('Please fill in all required fields.', 'danger')
        else:
            try:
                appt_date_obj = datetime.strptime(appt_date, '%Y-%m-%d').date()
                appt_time_obj = datetime.strptime(appt_time, '%H:%M').time()

                if appt_date_obj < date.today():
                    flash('Appointment date cannot be in the past.', 'danger')
                else:
                    existing = Appointment.query.filter_by(
                        doctor_id=int(doctor_id),
                        appointment_date=appt_date_obj,
                        appointment_time=appt_time_obj,
                    ).filter(Appointment.status.in_(['pending', 'confirmed'])).first()

                    if existing:
                        flash('That time slot is already booked. Please choose another.', 'warning')
                    else:
                        appt = Appointment(
                            patient_id=current_user.id,
                            doctor_id=int(doctor_id),
                            hospital_id=int(hospital_id),
                            appointment_date=appt_date_obj,
                            appointment_time=appt_time_obj,
                            reason=reason,
                            status='pending'
                        )
                        db.session.add(appt)
                        notif = Notification(
                            user_id=current_user.id,
                            title='Appointment Booked',
                            message=f'Your appointment has been booked for {appt_date} at {appt_time}.'
                        )
                        db.session.add(notif)
                        db.session.commit()
                        flash('Appointment booked successfully!', 'success')
                        return redirect(url_for('patient.appointments'))
            except ValueError:
                flash('Invalid date or time format.', 'danger')

    if request.args.get('hospital_id'):
        selected_hospital = int(request.args.get('hospital_id'))
        doctors = User.query.filter_by(hospital_id=selected_hospital, role='doctor', is_active=True).all()

    return render_template('patient/book_appointment.html',
                           hospitals=hospitals, doctors=doctors,
                           selected_hospital=selected_hospital)

@patient_bp.route('/appointments')
@login_required
@patient_required
def appointments():
    status_filter = request.args.get('status', 'all')
    query = Appointment.query.filter_by(patient_id=current_user.id)
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)
    appts = query.order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc()).all()
    return render_template('patient/appointments.html', appointments=appts, status_filter=status_filter)

@patient_bp.route('/appointments/<int:appt_id>/cancel', methods=['POST'])
@login_required
@patient_required
def cancel_appointment(appt_id):
    appt = Appointment.query.filter_by(id=appt_id, patient_id=current_user.id).first_or_404()
    if appt.status in ('pending', 'confirmed'):
        appt.status = 'cancelled'
        db.session.commit()
        flash('Appointment cancelled.', 'info')
    else:
        flash('This appointment cannot be cancelled.', 'warning')
    return redirect(url_for('patient.appointments'))

@patient_bp.route('/passport')
@login_required
@patient_required
def passport():
    record_type_filter = request.args.get('type', 'all')
    query = MedicalRecord.query.filter_by(patient_id=current_user.id)
    if record_type_filter != 'all':
        query = query.filter_by(record_type=record_type_filter)
    records = query.order_by(MedicalRecord.record_date.desc()).all()

    permissions = PassportPermission.query.filter_by(
        patient_id=current_user.id
    ).order_by(PassportPermission.created_at.desc()).all()

    access_log = PassportAccessLog.query.filter_by(
        patient_id=current_user.id
    ).order_by(PassportAccessLog.accessed_at.desc()).limit(20).all()

    hospitals = Hospital.query.all()
    record_types = ['diagnosis', 'prescription', 'lab_result', 'imaging',
                    'surgery', 'allergy', 'vaccination', 'note']

    decrypted_records = []
    for r in records:
        details = decrypt(r.encrypted_details) if r.encrypted_details else r.description
        decrypted_records.append({'record': r, 'details': details})

    return render_template('patient/passport.html',
                           records=decrypted_records,
                           permissions=permissions,
                           access_log=access_log,
                           hospitals=hospitals,
                           record_types=record_types,
                           active_filter=record_type_filter)

@patient_bp.route('/passport/grant', methods=['POST'])
@login_required
@patient_required
def grant_access():
    hospital_id = request.form.get('hospital_id')
    access_level = request.form.get('access_level', 'view_basic')
    expires = request.form.get('expires_at')

    if not hospital_id:
        flash('Please select a hospital.', 'danger')
        return redirect(url_for('patient.passport'))

    existing = PassportPermission.query.filter_by(
        patient_id=current_user.id,
        hospital_id=int(hospital_id),
        is_active=True
    ).first()

    if existing:
        existing.access_level = access_level
        if expires:
            try:
                existing.expires_at = datetime.strptime(expires, '%Y-%m-%dT%H:%M')
            except ValueError:
                pass
        db.session.commit()
        flash('Access permission updated.', 'success')
    else:
        perm = PassportPermission(
            patient_id=current_user.id,
            hospital_id=int(hospital_id),
            granted_by=current_user.id,
            access_level=access_level
        )
        if expires:
            try:
                perm.expires_at = datetime.strptime(expires, '%Y-%m-%dT%H:%M')
            except ValueError:
                pass
        db.session.add(perm)
        db.session.commit()
        flash('Access granted to hospital.', 'success')

    return redirect(url_for('patient.passport'))

@patient_bp.route('/passport/revoke/<int:perm_id>', methods=['POST'])
@login_required
@patient_required
def revoke_access(perm_id):
    perm = PassportPermission.query.filter_by(id=perm_id, patient_id=current_user.id).first_or_404()
    perm.is_active = False
    db.session.commit()
    flash('Access revoked.', 'info')
    return redirect(url_for('patient.passport'))

@patient_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@patient_required
def profile():
    if request.method == 'POST':
        current_user.full_name = request.form.get('full_name', current_user.full_name).strip()
        current_user.phone = request.form.get('phone', '').strip()
        current_user.gender = request.form.get('gender', current_user.gender)
        current_user.address = request.form.get('address', '').strip()
        dob_str = request.form.get('date_of_birth', '')
        if dob_str:
            try:
                current_user.date_of_birth = datetime.strptime(dob_str, '%Y-%m-%d').date()
            except ValueError:
                pass

        new_password = request.form.get('new_password', '')
        if new_password:
            if len(new_password) < 8:
                flash('Password must be at least 8 characters.', 'danger')
                return render_template('patient/profile.html')
            current_user.set_password(new_password)

        db.session.commit()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('patient.profile'))

    return render_template('patient/profile.html')

@patient_bp.route('/api/doctors')
@login_required
def get_doctors_by_hospital():
    hospital_id = request.args.get('hospital_id')
    if not hospital_id:
        return jsonify([])
    doctors = User.query.filter_by(hospital_id=int(hospital_id), role='doctor', is_active=True).all()
    return jsonify([{'id': d.id, 'name': d.full_name, 'specialty': d.specialty} for d in doctors])

@patient_bp.route('/notifications/read/<int:notif_id>', methods=['POST'])
@login_required
def mark_notification_read(notif_id):
    notif = Notification.query.filter_by(id=notif_id, user_id=current_user.id).first_or_404()
    notif.is_read = True
    db.session.commit()
    return jsonify({'status': 'ok'})
