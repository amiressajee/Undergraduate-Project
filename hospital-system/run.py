from app import create_app, db
from app.models import User, Hospital
from datetime import datetime

app = create_app()

@app.context_processor
def inject_now():
    return {'now': datetime.utcnow()}

if __name__ == '__main__':
    with app.app_context():
        db.create_all()

        # Seed hospitals if none exist
        if Hospital.query.count() == 0:
            hospitals = [
                Hospital(name='City General Hospital',
                         address='123 Main Street, London, E1 1AA',
                         phone='+44 20 1234 5678',
                         email='info@citygeneral.nhs.uk',
                         specialties='General Medicine, Surgery, Cardiology, Orthopedics'),
                Hospital(name='St. Mary Medical Centre',
                         address='456 Park Avenue, Manchester, M1 2BB',
                         phone='+44 161 234 5678',
                         email='contact@stmary.nhs.uk',
                         specialties='Neurology, Oncology, Pediatrics, Dermatology'),
                Hospital(name='Royal Victoria Hospital',
                         address='789 Queen Road, Birmingham, B1 3CC',
                         phone='+44 121 345 6789',
                         email='admin@royalvictoria.nhs.uk',
                         specialties='Emergency, Trauma, Respiratory, Endocrinology'),
            ]
            db.session.add_all(hospitals)
            db.session.commit()
            print('Seeded 3 hospitals.')

        # Seed admin user if none exists
        if not User.query.filter_by(email='admin@hospital.com').first():
            admin = User(full_name='System Administrator',
                         email='admin@hospital.com',
                         role='admin')
            admin.set_password('Admin@123')
            db.session.add(admin)
            db.session.commit()
            print('Seeded admin user: admin@hospital.com / Admin@123')

    print('\n MediConnect Hospital System')
    print(' Visit: http://127.0.0.1:5000')
    print(' Admin: admin@hospital.com / Admin@123\n')
    app.run(debug=True, port=5000)
