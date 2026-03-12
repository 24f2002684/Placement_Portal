from flask import Flask, render_template, redirect, url_for, flash, request
from models import db, User, PlacementDrive, Application
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
import os
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'neon_dark_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///placement.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.login_message_category = "info"
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def create_admin():
    with app.app_context():
        db.create_all()
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(username='admin', role='Admin', is_approved=True, name='Super Admin')
            admin.set_password('admin')
            db.session.add(admin)
            db.session.commit()
            print("Admin user created (username: admin, password: admin)")

@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'Admin':
            return redirect(url_for('admin_dashboard'))
        elif current_user.role == 'Company':
            return redirect(url_for('company_dashboard'))
        elif current_user.role == 'Student':
            return redirect(url_for('student_dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            if user.is_blacklisted:
                flash("Your account has been blacklisted. Please contact Admin.", 'error')
                return redirect(url_for('login'))
            if user.role == 'Company' and not user.is_approved:
                flash("Your company account is pending approval from Admin.", 'warning')
                return redirect(url_for('login'))

            login_user(user)
            flash("Logged in successfully.", 'success')
            return redirect(url_for('index'))
        else:
            flash("Invalid username or password.", 'error')
    
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        role = request.form.get('role')
        name = request.form.get('name')
        username = request.form.get('username')
        email = request.form.get('email')
        contact = request.form.get('contact')
        password = request.form.get('password')
        website = request.form.get('website')
        
        if role not in ['Student', 'Company']:
            flash("Invalid role selected.", "error")
            return redirect(url_for('register'))
            
        if User.query.filter_by(username=username).first() or User.query.filter_by(email=email).first():
            flash("Username or Email already exists.", "error")
            return redirect(url_for('register'))
            
        # Students auto-approve, Companies require manual approval
        is_approved = True if role == 'Student' else False
        
        new_user = User(
            username=username, 
            role=role, 
            name=name, 
            email=email, 
            contact=contact, 
            is_approved=is_approved,
            website=website if role == 'Company' else None
        )
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        
        if role == 'Company':
            flash("Registration successful. Please wait for Admin approval to login.", "success")
        else:
            flash("Registration successful. You can now login.", "success")
            
        return redirect(url_for('login'))
        
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for('index'))

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'Admin':
        return redirect(url_for('index'))
    
    total_students = User.query.filter_by(role='Student').count()
    total_companies = User.query.filter_by(role='Company').count()
    total_drives = PlacementDrive.query.count()
    total_applications = Application.query.count()
    
    return render_template('admin/dashboard.html', 
                           students=total_students, 
                           companies=total_companies, 
                           drives=total_drives, 
                           applications=total_applications)

@app.route('/admin/companies', methods=['GET', 'POST'])
@login_required
def admin_companies():
    if current_user.role != 'Admin': return redirect(url_for('index'))
    query = request.args.get('search', '')
    if query:
        companies = User.query.filter(User.role=='Company', User.name.ilike(f'%{query}%')).all()
    else:
        companies = User.query.filter_by(role='Company').all()
    return render_template('admin/companies.html', companies=companies)

@app.route('/admin/companies/approve/<int:id>')
@login_required
def approve_company(id):
    if current_user.role != 'Admin': return redirect(url_for('index'))
    company = User.query.get_or_404(id)
    company.is_approved = True
    db.session.commit()
    flash(f'Company {company.name} approved.', 'success')
    return redirect(url_for('admin_companies'))

@app.route('/admin/companies/reject/<int:id>')
@login_required
def reject_company(id):
    if current_user.role != 'Admin': return redirect(url_for('index'))
    company = User.query.get_or_404(id)
    db.session.delete(company)
    db.session.commit()
    flash(f'Company {company.name} rejected and deleted.', 'error')
    return redirect(url_for('admin_companies'))

@app.route('/admin/companies/toggle_blacklist/<int:id>')
@login_required
def toggle_blacklist_company(id):
    if current_user.role != 'Admin': return redirect(url_for('index'))
    company = User.query.get_or_404(id)
    company.is_blacklisted = not company.is_blacklisted
    db.session.commit()
    status = "blacklisted" if company.is_blacklisted else "un-blacklisted"
    flash(f'Company {company.name} has been {status}.', 'warning')
    return redirect(url_for('admin_companies'))

@app.route('/admin/students', methods=['GET', 'POST'])
@login_required
def admin_students():
    if current_user.role != 'Admin': return redirect(url_for('index'))
    query = request.args.get('search', '')
    if query:
        students = User.query.filter(User.role=='Student', 
            (User.name.ilike(f'%{query}%')) | 
            (User.email.ilike(f'%{query}%')) | 
            (User.contact.ilike(f'%{query}%'))).all()
    else:
        students = User.query.filter_by(role='Student').all()
    return render_template('admin/students.html', students=students)

@app.route('/admin/students/toggle_blacklist/<int:id>')
@login_required
def toggle_blacklist_student(id):
    if current_user.role != 'Admin': return redirect(url_for('index'))
    student = User.query.get_or_404(id)
    student.is_blacklisted = not student.is_blacklisted
    db.session.commit()
    status = "blacklisted" if student.is_blacklisted else "un-blacklisted"
    flash(f'Student {student.name} has been {status}.', 'warning')
    return redirect(url_for('admin_students'))

@app.route('/admin/drives')
@login_required
def admin_drives():
    if current_user.role != 'Admin': return redirect(url_for('index'))
    drives = PlacementDrive.query.all()
    return render_template('admin/drives.html', drives=drives)

@app.route('/admin/drives/approve/<int:id>')
@login_required
def approve_drive(id):
    if current_user.role != 'Admin': return redirect(url_for('index'))
    drive = PlacementDrive.query.get_or_404(id)
    drive.status = 'Approved'
    db.session.commit()
    flash(f'Drive {drive.job_title} approved.', 'success')
    return redirect(url_for('admin_drives'))

@app.route('/admin/drives/reject/<int:id>')
@login_required
def reject_drive(id):
    if current_user.role != 'Admin': return redirect(url_for('index'))
    drive = PlacementDrive.query.get_or_404(id)
    db.session.delete(drive)
    db.session.commit()
    flash(f'Drive {drive.job_title} rejected and deleted.', 'error')
    return redirect(url_for('admin_drives'))

@app.route('/company/dashboard')
@login_required
def company_dashboard():
    if current_user.role != 'Company':
        return redirect(url_for('index'))
    drives = PlacementDrive.query.filter_by(company_id=current_user.id).all()
    # Pre-calculate counts instead of complex jinja logic
    for drive in drives:
        drive.applicant_count = len(drive.applications)
    return render_template('company/dashboard.html', drives=drives)

@app.route('/company/drives/create', methods=['GET', 'POST'])
@login_required
def create_drive():
    if current_user.role != 'Company': return redirect(url_for('index'))
    if request.method == 'POST':
        job_title = request.form.get('job_title')
        description = request.form.get('description')
        eligibility = request.form.get('eligibility')
        deadline_str = request.form.get('deadline')
        
        try:
            deadline = datetime.strptime(deadline_str, '%Y-%m-%dT%H:%M')
        except ValueError:
            flash("Invalid date format.", 'error')
            return redirect(url_for('create_drive'))

        new_drive = PlacementDrive(
            company_id=current_user.id,
            job_title=job_title,
            description=description,
            eligibility=eligibility,
            deadline=deadline
        )
        db.session.add(new_drive)
        db.session.commit()
        flash("Drive created successfully and is pending admin approval.", 'success')
        return redirect(url_for('company_dashboard'))
    return render_template('company/create_drive.html')

@app.route('/company/drives/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_drive(id):
    if current_user.role != 'Company': return redirect(url_for('index'))
    drive = PlacementDrive.query.get_or_404(id)
    if drive.company_id != current_user.id:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        drive.job_title = request.form.get('job_title')
        drive.description = request.form.get('description')
        drive.eligibility = request.form.get('eligibility')
        deadline_str = request.form.get('deadline')
        
        try:
            drive.deadline = datetime.strptime(deadline_str, '%Y-%m-%dT%H:%M')
            db.session.commit()
            flash("Drive updated successfully.", 'success')
            return redirect(url_for('company_dashboard'))
        except ValueError:
            flash("Invalid date format.", 'error')
            
    return render_template('company/edit_drive.html', drive=drive)

@app.route('/company/drives/<int:id>/close')
@login_required
def close_drive(id):
    if current_user.role != 'Company': return redirect(url_for('index'))
    drive = PlacementDrive.query.get_or_404(id)
    if drive.company_id != current_user.id:
        return redirect(url_for('index'))
    
    drive.status = 'Closed'
    db.session.commit()
    flash(f"Drive '{drive.job_title}' closed successfully.", 'warning')
    return redirect(url_for('company_dashboard'))

@app.route('/company/drives/<int:id>/applications')
@login_required
def drive_applications(id):
    if current_user.role != 'Company': return redirect(url_for('index'))
    drive = PlacementDrive.query.get_or_404(id)
    if drive.company_id != current_user.id:
        return redirect(url_for('index'))
        
    applications = Application.query.filter_by(drive_id=id).all()
    return render_template('company/drive_applications.html', drive=drive, applications=applications)

@app.route('/company/applications/<int:id>/update', methods=['POST'])
@login_required
def update_application(id):
    if current_user.role != 'Company': return redirect(url_for('index'))
    application = Application.query.get_or_404(id)
    if application.drive.company_id != current_user.id:
        return redirect(url_for('index'))
        
    new_status = request.form.get('status')
    if new_status in ['Shortlisted', 'Selected', 'Rejected']:
        application.status = new_status
        db.session.commit()
        flash(f"Application status updated to {new_status}.", 'success')
        
    return redirect(url_for('drive_applications', id=application.drive_id))

@app.route('/student/dashboard')
@login_required
def student_dashboard():
    if current_user.role != 'Student':
        return redirect(url_for('index'))
    
    # Get all approved drives
    approved_drives = PlacementDrive.query.filter_by(status='Approved').order_by(PlacementDrive.deadline.asc()).all()
    
    # Get user applications to check if already applied
    user_applications = Application.query.filter_by(student_id=current_user.id).all()
    applied_drive_ids = [app.drive_id for app in user_applications]
    
    return render_template('student/dashboard.html', drives=approved_drives, applied_drive_ids=applied_drive_ids)

@app.route('/student/drives/<int:id>/apply', methods=['POST'])
@login_required
def apply_drive(id):
    if current_user.role != 'Student': return redirect(url_for('index'))
    drive = PlacementDrive.query.get_or_404(id)
    
    if drive.status != 'Approved':
        flash("You cannot apply to an unapproved or closed drive.", 'error')
        return redirect(url_for('student_dashboard'))
        
    if datetime.utcnow() > drive.deadline:
        flash("The application deadline has passed.", 'error')
        return redirect(url_for('student_dashboard'))
        
    # Check if already applied
    existing_app = Application.query.filter_by(student_id=current_user.id, drive_id=id).first()
    if existing_app:
        flash("You have already applied for this drive.", 'warning')
        return redirect(url_for('student_dashboard'))
        
    new_application = Application(student_id=current_user.id, drive_id=id)
    db.session.add(new_application)
    db.session.commit()
    flash(f"Successfully applied to {drive.job_title} at {drive.company.name}.", 'success')
    return redirect(url_for('student_applications'))

@app.route('/student/applications')
@login_required
def student_applications():
    if current_user.role != 'Student': return redirect(url_for('index'))
    applications = Application.query.filter_by(student_id=current_user.id).order_by(Application.date_applied.desc()).all()
    return render_template('student/applications.html', applications=applications)

if __name__ == '__main__':
    create_admin()
    app.run(debug=True)
