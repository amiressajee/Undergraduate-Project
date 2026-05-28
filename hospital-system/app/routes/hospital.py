from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import (User, Hospital, Appointment, MedicalRecord,
                         PassportPermission, PassportAccessLog, Notification)
from app.utils.encryption import encrypt, decrypt
from datetime import datetime, date
from functools import wraps

hospital_bp = Blueprint('hospital', __name__)

def doctor_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'doctor':
            flash('Access denied. Doctor login required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

@hospital_bp.route('/dashboard')
@login_required
@doctor_required
def dashboard():
    today_appts = Appointment.query.filter_by(
        doctor_id=current_user.id,
        appointment_date=date.today()
    ).filter(Appointment.status.in_(['pending', 'confirmed'])).order_by(Appointment.appointment_time).all()

    pending_appts = Appointment.query.filter_by(
        doctor_id=current_user.id, status='pending'
    ).order_by(Appointment.appointment_date, Appointment.appointment_time).limit(10).all()

    total_patients = Appointment.query.filter_by(
        doctor_id=current_user.id
    ).with_entities(Appointment.patient_id).distinct().count()

    completed_today = Appointment.query.filter_by(
        doctor_id=current_user.id,
        appointment_date=date.today(),
        status='completed'
    ).count()

    return render_template('hospital/dashboard.html',
                           today_appts=today_appts,
                           pending_appts=pending_appts,
                           total_patients=total_patients,
                           completed_today=completed_today)

@hospital_bp.route('/appointments')
@login_required
@doctor_required
def appointments():
    status_filter = request.args.get('status', 'all')
    date_filter = request.args.get('date', '')
    query = Appointment.query.filter_by(doctor_id=current_user.id)
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)
    if date_filter:
        try:
            d = datetime.strptime(date_filter, '%Y-%m-%d').date()
            query = query.filter_by(appointment_date=d)
        except ValueError:
            pass
    appts = query.order_by(Appointment.appointment_date.desc(), Appointment.appointment_time).all()
    return render_template('hospital/appointments.html', appointments=appts,
                           status_filter=status_filter, date_filter=date_filter)

@hospital_bp.route('/appointments/<int:appt_id>/update', methods=['POST'])
@login_required
@doctor_required
def update_appointment(appt_id):
    appt = Appointment.query.filter_by(id=appt_id, doctor_id=current_user.id).first_or_404()
    new_status = request.form.get('status')
    notes = request.form.get('notes', '').strip()
    if new_status in ('confirmed', 'completed', 'cancelled'):
        appt.status = new_status
    if notes:
        appt.notes = notes
    db.session.commit()

    notif = Notification(
        user_id=appt.patient_id,
        title='Appointment Update',
        message=f'Your appointment on {appt.appointment_date} has been {appt.status}.'
    )
    db.session.add(notif)
    db.session.commit()
    flash('Appointment updated.', 'success')
    return redirect(url_for('hospital.appointments'))

@hospital_bp.route('/patient/lookup', methods=['GET', 'POST'])
@login_required
@doctor_required
def patient_lookup():
    patient = None
    records = []
    permission = None

    if request.method == 'POST':
        passport_id = request.form.get('passport_id', '').strip().upper()
        patient = User.query.filter_by(patient_id=passport_id, role='patient').first()

        if not patient:
            flash('No patient found with that Passport ID.', 'warning')
        else:
            permission = PassportPermission.query.filter_by(
                patient_id=patient.id,
                hospital_id=current_user.hospital_id,
                is_active=True
            ).first()

            if permission and (not permission.expires_at or permission.expires_at > datetime.utcnow()):
                if permission.access_level == 'view_basic':
                    records = MedicalRecord.query.filter_by(
                        patient_id=patient.id, is_sensitive=False
                    ).order_by(MedicalRecord.record_date.desc()).all()
                elif permission.access_level in ('view_full', 'view_sensitive'):
                    records = MedicalRecord.query.filter_by(
                        patient_id=patient.id
                    ).order_by(MedicalRecord.record_date.desc()).all()

                log = PassportAccessLog(
                    patient_id=patient.id,
                    accessed_by=current_user.id,
                    hospital_id=current_user.hospital_id,
                    action=f'Viewed patient records (level: {permission.access_level})',
                    ip_address=request.remote_addr
                )
                db.session.add(log)
                db.session.commit()

                decrypted = []
                for r in records:
                    details = decrypt(r.encrypted_details) if r.encrypted_details else r.description
                    decrypted.append({'record': r, 'details': details})
                records = decrypted
            else:
                flash('This patient has not granted your hospital access to their records.', 'warning')

    return render_template('hospital/patient_lookup.html',
                           patient=patient, records=records, permission=permission)

@hospital_bp.route('/records/add/<int:patient_id>', methods=['GET', 'POST'])
@login_required
@doctor_required
def add_record(patient_id):
    patient = User.query.filter_by(id=patient_id, role='patient').first_or_404()
    appointment_id = request.args.get('appointment_id')

    if request.method == 'POST':
        record_type = request.form.get('record_type')
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        sensitive_details = request.form.get('sensitive_details', '').strip()
        record_date = request.form.get('record_date')
        is_sensitive = request.form.get('is_sensitive') == 'on'
        appt_id = request.form.get('appointment_id') or None

        if not all([record_type, title, description, record_date]):
            flash('Please fill in all required fields.', 'danger')
        else:
            try:
                date_obj = datetime.strptime(record_date, '%Y-%m-%d').date()
                encrypted = encrypt(sensitive_details) if sensitive_details else None

                record = MedicalRecord(
                    patient_id=patient_id,
                    doctor_id=current_user.id,
                    hospital_id=current_user.hospital_id,
                    appointment_id=int(appt_id) if appt_id else None,
                    record_type=record_type,
                    title=title,
                    description=description,
                    encrypted_details=encrypted,
                    record_date=date_obj,
                    is_sensitive=is_sensitive
                )
                db.session.add(record)

                if appt_id:
                    appt = Appointment.query.get(int(appt_id))
                    if appt:
                        appt.status = 'completed'

                notif = Notification(
                    user_id=patient_id,
                    title='New Medical Record',
                    message=f'A new {record_type} record has been added to your Patient Passport.'
                )
                db.session.add(notif)
                db.session.commit()
                flash('Medical record added to Patient Passport.', 'success')
                return redirect(url_for('hospital.appointments'))
            except ValueError:
                flash('Invalid date format.', 'danger')

    appointments = Appointment.query.filter_by(
        patient_id=patient_id, doctor_id=current_user.id, status='confirmed'
    ).all()

    return render_template('hospital/add_record.html',
                           patient=patient, appointments=appointments,
                           appointment_id=appointment_id,
                           record_types=['diagnosis', 'prescription', 'lab_result',
                                         'imaging', 'surgery', 'allergy', 'vaccination', 'note'])
