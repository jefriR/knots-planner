from flask import Flask, request, jsonify, send_file, Blueprint
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv
from sqlalchemy import or_
import os
import logging
from pathlib import Path
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
from jose import jwt, JWTError
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import secrets
import string
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.enums import TA_CENTER
from functools import wraps
import pytz

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Jakarta timezone
JAKARTA_TZ = pytz.timezone('Asia/Jakarta')

# ==================== APP SETUP ====================
app = Flask(__name__)

# Database Configuration
DATABASE_URL = os.environ.get('DATABASE_URL', 'mysql+pymysql://root:password@localhost/knots_wedding_crm')
app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_recycle': 3600,
    'pool_pre_ping': True
}

db = SQLAlchemy(app)

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET_KEY', 'default_secret')
JWT_ALGORITHM = os.environ.get('JWT_ALGORITHM', 'HS256')
JWT_EXPIRE_MINUTES = int(os.environ.get('JWT_EXPIRE_MINUTES', 1440))

# SMTP Configuration
SMTP_HOST = os.environ.get('SMTP_HOST', '')
SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))
SMTP_USER = os.environ.get('SMTP_USER', '')
SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')
SMTP_FROM_EMAIL = os.environ.get('SMTP_FROM_EMAIL', '')
SMTP_FROM_NAME = os.environ.get('SMTP_FROM_NAME', 'Knots Wedding Organizer')

# Cron Key
CRON_KEY = os.environ.get('CRON_KEY', '')

# Upload directory
UPLOAD_DIR = Path(os.environ.get('UPLOAD_DIR', '/app/backend/uploads'))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
(UPLOAD_DIR / 'payment_proofs').mkdir(parents=True, exist_ok=True)

# Blueprint with /api prefix
api = Blueprint('api', __name__, url_prefix='/api')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== MODELS ====================

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.String(36), primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    full_name = db.Column(db.String(255), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='client')
    created_at = db.Column(db.String(50), nullable=False)

    def to_dict(self, include_hash=False):
        d = {
            'id': self.id,
            'email': self.email,
            'full_name': self.full_name,
            'role': self.role,
            'created_at': self.created_at
        }
        if include_hash:
            d['password_hash'] = self.password_hash
        return d


class Category(db.Model):
    __tablename__ = 'categories'
    id = db.Column(db.String(36), primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, default='')
    created_at = db.Column(db.String(50), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description or '',
            'created_at': self.created_at
        }


class Subcategory(db.Model):
    __tablename__ = 'subcategories'
    id = db.Column(db.String(36), primary_key=True)
    category_id = db.Column(db.String(36), db.ForeignKey('categories.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, default='')
    created_at = db.Column(db.String(50), nullable=False)

    def to_dict(self, category_name=''):
        return {
            'id': self.id,
            'category_id': self.category_id,
            'category_name': category_name,
            'name': self.name,
            'description': self.description or '',
            'created_at': self.created_at
        }


class Project(db.Model):
    __tablename__ = 'projects'
    id = db.Column(db.String(36), primary_key=True)
    bride_name = db.Column(db.String(255), nullable=False)
    groom_name = db.Column(db.String(255), nullable=False)
    bride_email = db.Column(db.String(255), nullable=False)
    groom_email = db.Column(db.String(255), nullable=False)
    wedding_date = db.Column(db.String(50), nullable=False)
    location = db.Column(db.String(500), nullable=False)
    target_budget = db.Column(db.Float, nullable=False, default=0)
    event_category = db.Column(db.String(100), nullable=False, default='Wedding Planner')
    notes = db.Column(db.Text, default='')
    status = db.Column(db.Integer, nullable=False, default=0)  # 0=Active, 1=Finish, 2=Pending
    created_at = db.Column(db.String(50), nullable=False)

    def to_dict(self, total_estimated=0, total_realized=0):
        return {
            'id': self.id,
            'bride_name': self.bride_name,
            'groom_name': self.groom_name,
            'bride_email': self.bride_email,
            'groom_email': self.groom_email,
            'wedding_date': self.wedding_date,
            'location': self.location,
            'target_budget': self.target_budget,
            'event_category': self.event_category or 'Wedding Planner',
            'notes': self.notes or '',
            'status': self.status,
            'created_at': self.created_at,
            'total_estimated': total_estimated,
            'total_realized': total_realized
        }


class BudgetItem(db.Model):
    __tablename__ = 'budget_items'
    id = db.Column(db.String(36), primary_key=True)
    project_id = db.Column(db.String(36), db.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False)
    category_id = db.Column(db.String(36), nullable=False)
    subcategory_id = db.Column(db.String(36), default='')
    item_name = db.Column(db.String(255), nullable=False)
    vendor_name = db.Column(db.String(255), default='')
    estimated_budget = db.Column(db.Float, nullable=False, default=0)
    realization = db.Column(db.Float, nullable=False, default=0)
    status = db.Column(db.String(50), nullable=False, default='Screening')
    timeline_start = db.Column(db.String(50), default='')
    timeline_end = db.Column(db.String(50), default='')
    notes = db.Column(db.Text, default='')
    created_at = db.Column(db.String(50), nullable=False)

    def to_dict(self, category_name='', subcategory_name='', total_paid=0):
        return {
            'id': self.id,
            'project_id': self.project_id,
            'category_id': self.category_id,
            'category_name': category_name,
            'subcategory_id': self.subcategory_id or '',
            'subcategory_name': subcategory_name,
            'item_name': self.item_name,
            'vendor_name': self.vendor_name or '',
            'estimated_budget': self.estimated_budget,
            'realization': self.realization,
            'status': self.status,
            'timeline_start': self.timeline_start or '',
            'timeline_end': self.timeline_end or '',
            'notes': self.notes or '',
            'total_paid': total_paid,
            'contract_price': self.realization,
            'created_at': self.created_at
        }


class Installment(db.Model):
    __tablename__ = 'installments'
    id = db.Column(db.String(36), primary_key=True)
    budget_item_id = db.Column(db.String(36), db.ForeignKey('budget_items.id', ondelete='CASCADE'), nullable=False)
    amount = db.Column(db.Float, nullable=False, default=0)
    due_date = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='Unpaid')
    description = db.Column(db.Text, default='')
    payment_proof = db.Column(db.String(500), default='')
    paid_at = db.Column(db.String(50), default='')
    created_at = db.Column(db.String(50), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'budget_item_id': self.budget_item_id,
            'amount': self.amount,
            'due_date': self.due_date,
            'status': self.status,
            'description': self.description or '',
            'payment_proof': self.payment_proof or '',
            'paid_at': self.paid_at or '',
            'created_at': self.created_at
        }


class InvitationProject(db.Model):
    __tablename__ = 'invitation_projects'
    id = db.Column(db.String(36), primary_key=True)
    bride_groom_name = db.Column(db.String(255), nullable=False)
    client_email = db.Column(db.String(255), nullable=False)
    sangjit_date = db.Column(db.String(50), nullable=False)
    sangjit_place = db.Column(db.String(500), nullable=False)
    target_pax = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.Integer, nullable=False, default=0)  # 0=Active, 1=Finish, 2=Pending
    created_at = db.Column(db.String(50), nullable=False)

    def to_dict(self, total_rsvp=0, total_attending=0):
        return {
            'id': self.id,
            'bride_groom_name': self.bride_groom_name,
            'client_email': self.client_email,
            'sangjit_date': self.sangjit_date,
            'sangjit_place': self.sangjit_place,
            'target_pax': self.target_pax,
            'status': self.status,
            'created_at': self.created_at,
            'total_rsvp': total_rsvp,
            'total_attending': total_attending
        }


class SangjitRsvp(db.Model):
    __tablename__ = 'sangjit_rsvps'
    id = db.Column(db.String(36), primary_key=True)
    invitation_id = db.Column(db.String(36), db.ForeignKey('invitation_projects.id', ondelete='CASCADE'), nullable=False)
    guest_name = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(50), nullable=False, default='No Attendance')
    no_table = db.Column(db.Integer, nullable=False, default=0)
    description = db.Column(db.Text, default='')
    submitted_at = db.Column(db.String(50), nullable=False)
    modify_by = db.Column(db.String(255), default='')
    modify_date = db.Column(db.String(50), default='')

    def to_dict(self):
        return {
            'id': self.id,
            'invitation_id': self.invitation_id,
            'guest_name': self.guest_name,
            'status': self.status,
            'no_table': self.no_table,
            'description': self.description or '',
            'submitted_at': self.submitted_at,
            'modify_by': self.modify_by or '',
            'modify_date': self.modify_date or ''
        }


class LoginLog(db.Model):
    __tablename__ = 'login_logs'
    id = db.Column(db.String(36), primary_key=True)
    user_email = db.Column(db.String(255), nullable=False)
    timestamp = db.Column(db.String(50), nullable=False)
    ip_address = db.Column(db.String(100), default='unknown')
    device_type = db.Column(db.String(500), default='unknown')

    def to_dict(self):
        return {
            'id': self.id,
            'user_email': self.user_email,
            'timestamp': self.timestamp,
            'ip_address': self.ip_address or 'unknown',
            'device_type': self.device_type or 'unknown'
        }


class SystemLog(db.Model):
    __tablename__ = 'system_logs'
    id = db.Column(db.String(36), primary_key=True)
    log_type = db.Column(db.String(100), nullable=False)
    message = db.Column(db.Text, nullable=False)
    details = db.Column(db.Text, default='')
    timestamp = db.Column(db.String(50), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'log_type': self.log_type,
            'message': self.message,
            'details': self.details or '',
            'timestamp': self.timestamp
        }


# ==================== HELPER FUNCTIONS ====================

def get_jakarta_now():
    return datetime.now(JAKARTA_TZ)


def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(password, hashed):
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))


def create_token(data):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)


def generate_random_password(length=12):
    chars = string.ascii_letters + string.digits
    return ''.join(secrets.choice(chars) for _ in range(length))


def get_current_user():
    """Extract and validate JWT token from Authorization header"""
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        return None, jsonify({"detail": "Missing or invalid authorization header"}), 401

    token = auth_header.split(' ', 1)[1]
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            return None, jsonify({"detail": "Invalid token"}), 401
        user = User.query.get(user_id)
        if not user:
            return None, jsonify({"detail": "User not found"}), 401
        return user, None, None
    except JWTError:
        return None, jsonify({"detail": "Invalid token"}), 401


def require_auth(f):
    """Decorator to require authentication"""
    @wraps(f)
    def decorated(*args, **kwargs):
        user, error_response, status_code = get_current_user()
        if error_response:
            return error_response, status_code
        return f(user, *args, **kwargs)
    return decorated


def require_leader_role(f):
    """Decorator to require leader role"""
    @wraps(f)
    def decorated(*args, **kwargs):
        user, error_response, status_code = get_current_user()
        if error_response:
            return error_response, status_code
        if user.role != 'leader':
            return jsonify({"detail": "Leader access required"}), 403
        return f(user, *args, **kwargs)
    return decorated


def send_email(to_email, subject, html_body):
    """Send email via SMTP"""
    if not SMTP_HOST or not SMTP_USER or not SMTP_PASSWORD:
        logger.warning(f"SMTP not configured. Email to {to_email} not sent.")
        return False

    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = f"{SMTP_FROM_NAME} <{SMTP_FROM_EMAIL}>"
        msg['To'] = to_email

        html_part = MIMEText(html_body, 'html')
        msg.attach(html_part)

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_FROM_EMAIL, to_email, msg.as_string())

        logger.info(f"Email sent to {to_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {str(e)}")
        return False


def log_system_event(log_type, message, details=""):
    """Log system events"""
    log_entry = SystemLog(
        id=str(uuid.uuid4()),
        log_type=log_type,
        message=message,
        details=details,
        timestamp=get_jakarta_now().isoformat()
    )
    db.session.add(log_entry)
    db.session.commit()


def calc_invitation_stats(invitation_id):
    """Calculate RSVP stats for an invitation project"""
    rsvps = SangjitRsvp.query.filter_by(invitation_id=invitation_id).all()
    total_rsvp = len(rsvps)
    attending = 0
    for r in rsvps:
        if r.status == "Yes - 1 Person":
            attending += 1
        elif r.status == "Yes - 2 People":
            attending += 2
    return total_rsvp, attending


def calc_project_totals(project_id):
    """Calculate budget totals for a project"""
    items = BudgetItem.query.filter_by(project_id=project_id).all()
    total_estimated = sum(i.estimated_budget for i in items)
    total_realized = sum(i.realization for i in items)
    return total_estimated, total_realized


# ==================== AUTH ROUTES ====================

@api.route('/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({"detail": "Email and password required"}), 400

    user = User.query.filter_by(email=data['email']).first()
    if not user or not verify_password(data['password'], user.password_hash):
        return jsonify({"detail": "Invalid credentials"}), 401

    # Client login restriction: only allow if at least one active project/invitation
    if user.role == 'client':
        email = user.email
        active_project = Project.query.filter(
            or_(Project.bride_email == email, Project.groom_email == email),
            Project.status == 0
        ).first()
        active_invitation = InvitationProject.query.filter_by(
            client_email=email, status=0
        ).first()
        if not active_project and not active_invitation:
            return jsonify({"detail": "Your project access is currently inactive. Please contact your wedding planner."}), 403

    # Log login
    log_entry = LoginLog(
        id=str(uuid.uuid4()),
        user_email=user.email,
        timestamp=get_jakarta_now().isoformat(),
        ip_address=request.remote_addr or 'unknown',
        device_type=(request.headers.get('User-Agent', 'unknown'))[:200]
    )
    db.session.add(log_entry)
    db.session.commit()

    token = create_token({"sub": user.id, "email": user.email, "role": user.role})
    return jsonify({
        "token": token,
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role
        }
    })


@api.route('/auth/me', methods=['GET'])
@require_auth
def get_me(user):
    return jsonify(user.to_dict())


@api.route('/auth/client-access', methods=['GET'])
@require_auth
def get_client_access(user):
    """Get what menus a client has access to based on their email registration (only active status=0)"""
    if user.role == 'leader':
        return jsonify({
            "has_projects": True,
            "has_invitations": True,
            "projects": [],
            "invitations": []
        })

    email = user.email

    # Check active projects where client email is bride or groom
    projects = Project.query.filter(
        or_(Project.bride_email == email, Project.groom_email == email),
        Project.status == 0
    ).all()
    projects_list = [{"id": p.id, "bride_name": p.bride_name, "groom_name": p.groom_name} for p in projects]

    # Check active invitations where client email is registered
    invitations = InvitationProject.query.filter_by(client_email=email, status=0).all()
    invitations_list = [{"id": i.id, "bride_groom_name": i.bride_groom_name} for i in invitations]

    return jsonify({
        "has_projects": len(projects_list) > 0,
        "has_invitations": len(invitations_list) > 0,
        "projects": projects_list,
        "invitations": invitations_list
    })


@api.route('/auth/change-password', methods=['POST'])
@require_auth
def change_password(user):
    data = request.get_json()
    if not verify_password(data.get('current_password', ''), user.password_hash):
        return jsonify({"detail": "Current password is incorrect"}), 400

    user.password_hash = hash_password(data['new_password'])
    db.session.commit()
    return jsonify({"message": "Password updated successfully"})


# ==================== USER MANAGEMENT (LEADER ONLY) ====================

@api.route('/users', methods=['GET'])
@require_leader_role
def get_users(user):
    users = User.query.all()
    return jsonify([u.to_dict() for u in users])


@api.route('/users', methods=['POST'])
@require_leader_role
def create_user(user):
    data = request.get_json()
    existing = User.query.filter_by(email=data['email']).first()
    if existing:
        return jsonify({"detail": "Email already registered"}), 400

    new_user = User(
        id=str(uuid.uuid4()),
        email=data['email'],
        full_name=data['full_name'],
        password_hash=hash_password(data['password']),
        role=data.get('role', 'client'),
        created_at=get_jakarta_now().isoformat()
    )
    db.session.add(new_user)
    db.session.commit()
    return jsonify(new_user.to_dict())


@api.route('/users/<user_id>/reset-password', methods=['POST'])
@require_leader_role
def reset_user_password(user, user_id):
    target_user = User.query.get(user_id)
    if not target_user:
        return jsonify({"detail": "User not found"}), 404

    new_password = generate_random_password()
    target_user.password_hash = hash_password(new_password)
    db.session.commit()

    # Send email with new password
    html_body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; padding: 20px;">
        <h2 style="color: #8B0000;">Password Reset - Knots Wedding Organizer</h2>
        <p>Dear {target_user.full_name},</p>
        <p>Your password has been reset. Here are your new credentials:</p>
        <p><strong>Email:</strong> {target_user.email}</p>
        <p><strong>New Password:</strong> {new_password}</p>
        <p>Please change your password after logging in.</p>
        <br>
        <p>Best regards,<br>Knots Wedding Organizer Team</p>
    </body>
    </html>
    """
    send_email(target_user.email, "Password Reset - Knots Wedding Organizer", html_body)
    return jsonify({"message": "Password reset successfully. New password sent to user's email."})


@api.route('/users/<user_id>', methods=['DELETE'])
@require_leader_role
def delete_user(user, user_id):
    target_user = User.query.get(user_id)
    if not target_user or target_user.role == 'leader':
        return jsonify({"detail": "User not found or cannot delete leader"}), 404

    db.session.delete(target_user)
    db.session.commit()
    return jsonify({"message": "User deleted successfully"})


# ==================== CATEGORIES ====================

@api.route('/categories', methods=['GET'])
@require_auth
def get_categories(user):
    categories = Category.query.all()
    return jsonify([c.to_dict() for c in categories])


@api.route('/categories', methods=['POST'])
@require_leader_role
def create_category(user):
    data = request.get_json()
    category = Category(
        id=str(uuid.uuid4()),
        name=data['name'],
        description=data.get('description', ''),
        created_at=get_jakarta_now().isoformat()
    )
    db.session.add(category)
    db.session.commit()
    return jsonify(category.to_dict())


@api.route('/categories/<category_id>', methods=['PUT'])
@require_leader_role
def update_category(user, category_id):
    data = request.get_json()
    category = Category.query.get(category_id)
    if not category:
        return jsonify({"detail": "Category not found"}), 404

    category.name = data['name']
    category.description = data.get('description', '')
    db.session.commit()
    return jsonify(category.to_dict())


@api.route('/categories/<category_id>', methods=['DELETE'])
@require_leader_role
def delete_category(user, category_id):
    category = Category.query.get(category_id)
    if not category:
        return jsonify({"detail": "Category not found"}), 404

    # Delete subcategories first
    Subcategory.query.filter_by(category_id=category_id).delete()
    db.session.delete(category)
    db.session.commit()
    return jsonify({"message": "Category deleted successfully"})


# ==================== SUBCATEGORIES ====================

@api.route('/subcategories', methods=['GET'])
@require_auth
def get_subcategories(user):
    category_id = request.args.get('category_id')
    query = Subcategory.query
    if category_id:
        query = query.filter_by(category_id=category_id)
    subcategories = query.all()

    result = []
    for sub in subcategories:
        category = Category.query.get(sub.category_id)
        cat_name = category.name if category else ''
        result.append(sub.to_dict(category_name=cat_name))

    return jsonify(result)


@api.route('/subcategories', methods=['POST'])
@require_leader_role
def create_subcategory(user):
    data = request.get_json()
    category = Category.query.get(data['category_id'])
    if not category:
        return jsonify({"detail": "Category not found"}), 404

    subcategory = Subcategory(
        id=str(uuid.uuid4()),
        category_id=data['category_id'],
        name=data['name'],
        description=data.get('description', ''),
        created_at=get_jakarta_now().isoformat()
    )
    db.session.add(subcategory)
    db.session.commit()
    return jsonify(subcategory.to_dict(category_name=category.name))


@api.route('/subcategories/<subcategory_id>', methods=['PUT'])
@require_leader_role
def update_subcategory(user, subcategory_id):
    data = request.get_json()
    subcategory = Subcategory.query.get(subcategory_id)
    if not subcategory:
        return jsonify({"detail": "Subcategory not found"}), 404

    subcategory.name = data['name']
    subcategory.description = data.get('description', '')
    subcategory.category_id = data['category_id']
    db.session.commit()

    category = Category.query.get(subcategory.category_id)
    cat_name = category.name if category else ''
    return jsonify(subcategory.to_dict(category_name=cat_name))


@api.route('/subcategories/<subcategory_id>', methods=['DELETE'])
@require_leader_role
def delete_subcategory(user, subcategory_id):
    subcategory = Subcategory.query.get(subcategory_id)
    if not subcategory:
        return jsonify({"detail": "Subcategory not found"}), 404

    db.session.delete(subcategory)
    db.session.commit()
    return jsonify({"message": "Subcategory deleted successfully"})


# ==================== PROJECTS ====================

@api.route('/projects', methods=['GET'])
@require_auth
def get_projects(user):
    if user.role == 'leader':
        projects = Project.query.all()
    else:
        projects = Project.query.filter(
            or_(Project.bride_email == user.email, Project.groom_email == user.email)
        ).all()

    result = []
    for p in projects:
        total_est, total_real = calc_project_totals(p.id)
        result.append(p.to_dict(total_estimated=total_est, total_realized=total_real))

    return jsonify(result)


@api.route('/projects/<project_id>', methods=['GET'])
@require_auth
def get_project(user, project_id):
    project = Project.query.get(project_id)
    if not project:
        return jsonify({"detail": "Project not found"}), 404

    if user.role != 'leader':
        if project.bride_email != user.email and project.groom_email != user.email:
            return jsonify({"detail": "Access denied"}), 403

    total_est, total_real = calc_project_totals(project.id)
    return jsonify(project.to_dict(total_estimated=total_est, total_realized=total_real))


@api.route('/projects', methods=['POST'])
@require_leader_role
def create_project(user):
    data = request.get_json()
    project = Project(
        id=str(uuid.uuid4()),
        bride_name=data['bride_name'],
        groom_name=data['groom_name'],
        bride_email=data['bride_email'],
        groom_email=data['groom_email'],
        wedding_date=data['wedding_date'],
        location=data['location'],
        target_budget=data['target_budget'],
        event_category=data.get('event_category', 'Wedding Planner'),
        notes=data.get('notes', ''),
        status=data.get('status', 0),
        created_at=get_jakarta_now().isoformat()
    )
    db.session.add(project)
    db.session.commit()

    # Create client accounts and send welcome emails
    dashboard_url = os.environ.get('REACT_APP_BACKEND_URL', '').replace('/api', '')

    for email, name in [(data['bride_email'], data['bride_name']), (data['groom_email'], data['groom_name'])]:
        existing = User.query.filter_by(email=email).first()
        if not existing:
            password = generate_random_password()
            new_user = User(
                id=str(uuid.uuid4()),
                email=email,
                full_name=name,
                password_hash=hash_password(password),
                role='client',
                created_at=get_jakarta_now().isoformat()
            )
            db.session.add(new_user)
            db.session.commit()

            html_body = f"""
            <html>
            <body style="font-family: Arial, sans-serif; padding: 20px; background-color: #FDFBF6;">
                <div style="max-width: 600px; margin: 0 auto; background: white; padding: 40px; border-radius: 8px;">
                    <h1 style="color: #8B0000; text-align: center;">Welcome to Knots</h1>
                    <h2 style="color: #D4AF37; text-align: center;">Wedding Organizer & Planner</h2>
                    <p>Dear {name},</p>
                    <p>Congratulations on your upcoming wedding!</p>
                    <p>Your account has been created. Here are your login credentials:</p>
                    <div style="background: #FDFBF6; padding: 20px; border-radius: 8px; margin: 20px 0;">
                        <p><strong>Email:</strong> {email}</p>
                        <p><strong>Password:</strong> {password}</p>
                        <p><strong>Dashboard:</strong> <a href="{dashboard_url}" style="color: #8B0000;">{dashboard_url}</a></p>
                    </div>
                    <p>Please change your password after your first login.</p>
                    <br>
                    <p style="color: #666;">With love,<br><strong style="color: #8B0000;">Knots Wedding Organizer Team</strong></p>
                </div>
            </body>
            </html>
            """
            send_email(email, "Welcome to Knots Wedding Organizer!", html_body)

    # Auto-generate budget items from all categories and subcategories
    all_categories = Category.query.all()
    for cat in all_categories:
        all_subs = Subcategory.query.filter_by(category_id=cat.id).all()
        for sub in all_subs:
            budget_item = BudgetItem(
                id=str(uuid.uuid4()),
                project_id=project.id,
                category_id=cat.id,
                subcategory_id=sub.id,
                item_name='',
                vendor_name='',
                estimated_budget=0,
                realization=0,
                status='Screening',
                timeline_start='',
                timeline_end='',
                notes='',
                created_at=get_jakarta_now().isoformat()
            )
            db.session.add(budget_item)
    db.session.commit()

    return jsonify(project.to_dict(total_estimated=0, total_realized=0))


@api.route('/projects/<project_id>', methods=['PUT'])
@require_leader_role
def update_project(user, project_id):
    data = request.get_json()
    project = Project.query.get(project_id)
    if not project:
        return jsonify({"detail": "Project not found"}), 404

    project.bride_name = data['bride_name']
    project.groom_name = data['groom_name']
    project.bride_email = data['bride_email']
    project.groom_email = data['groom_email']
    project.wedding_date = data['wedding_date']
    project.location = data['location']
    project.target_budget = data['target_budget']
    project.event_category = data.get('event_category', 'Wedding Planner')
    project.notes = data.get('notes', '')
    project.status = data.get('status', 0)
    db.session.commit()

    total_est, total_real = calc_project_totals(project.id)
    return jsonify(project.to_dict(total_estimated=total_est, total_realized=total_real))


@api.route('/projects/<project_id>', methods=['DELETE'])
@require_leader_role
def delete_project(user, project_id):
    project = Project.query.get(project_id)
    if not project:
        return jsonify({"detail": "Project not found"}), 404

    # Delete related budget items (cascade will handle installments)
    BudgetItem.query.filter_by(project_id=project_id).delete()
    db.session.delete(project)
    db.session.commit()
    return jsonify({"message": "Project deleted successfully"})


# ==================== BUDGET ITEMS ====================

@api.route('/budget-items', methods=['GET'])
@require_auth
def get_budget_items(user):
    project_id = request.args.get('project_id')
    if not project_id:
        return jsonify({"detail": "project_id required"}), 400

    project = Project.query.get(project_id)
    if not project:
        return jsonify({"detail": "Project not found"}), 404

    if user.role != 'leader':
        if project.bride_email != user.email and project.groom_email != user.email:
            return jsonify({"detail": "Access denied"}), 403

    items = BudgetItem.query.filter_by(project_id=project_id).all()

    result = []
    for item in items:
        category = Category.query.get(item.category_id)
        cat_name = category.name if category else ''

        sub_name = ''
        if item.subcategory_id:
            subcategory = Subcategory.query.get(item.subcategory_id)
            sub_name = subcategory.name if subcategory else ''

        paid_installments = Installment.query.filter_by(budget_item_id=item.id, status='Paid').all()
        total_paid = sum(inst.amount for inst in paid_installments)

        result.append(item.to_dict(category_name=cat_name, subcategory_name=sub_name, total_paid=total_paid))

    return jsonify(result)


@api.route('/budget-items', methods=['POST'])
@require_auth
def create_budget_item(user):
    data = request.get_json()
    project = Project.query.get(data['project_id'])
    if not project:
        return jsonify({"detail": "Project not found"}), 404

    if user.role != 'leader':
        if project.bride_email != user.email and project.groom_email != user.email:
            return jsonify({"detail": "Access denied"}), 403
        if project.event_category == 'Wedding Planner':
            return jsonify({"detail": "Wedding Planner projects are managed by Leader only"}), 403

    item = BudgetItem(
        id=str(uuid.uuid4()),
        project_id=data['project_id'],
        category_id=data['category_id'],
        subcategory_id=data.get('subcategory_id', ''),
        item_name=data['item_name'],
        vendor_name=data.get('vendor_name', ''),
        estimated_budget=data['estimated_budget'],
        realization=data.get('realization', 0),
        status=data.get('status', 'Screening'),
        timeline_start=data.get('timeline_start', ''),
        timeline_end=data.get('timeline_end', ''),
        notes=data.get('notes', ''),
        created_at=get_jakarta_now().isoformat()
    )
    db.session.add(item)
    db.session.commit()

    category = Category.query.get(data['category_id'])
    cat_name = category.name if category else ''
    sub_name = ''
    if data.get('subcategory_id'):
        subcategory = Subcategory.query.get(data['subcategory_id'])
        sub_name = subcategory.name if subcategory else ''

    return jsonify(item.to_dict(category_name=cat_name, subcategory_name=sub_name, total_paid=0))


@api.route('/budget-items/<item_id>', methods=['PUT'])
@require_auth
def update_budget_item(user, item_id):
    data = request.get_json()
    item = BudgetItem.query.get(item_id)
    if not item:
        return jsonify({"detail": "Budget item not found"}), 404

    project = Project.query.get(item.project_id)
    if not project:
        return jsonify({"detail": "Project not found"}), 404

    if user.role != 'leader':
        if project.bride_email != user.email and project.groom_email != user.email:
            return jsonify({"detail": "Access denied"}), 403
        if project.event_category == 'Wedding Planner':
            return jsonify({"detail": "Wedding Planner projects are managed by Leader only"}), 403

    item.category_id = data['category_id']
    item.subcategory_id = data.get('subcategory_id', '')
    item.item_name = data['item_name']
    item.vendor_name = data.get('vendor_name', '')
    item.estimated_budget = data['estimated_budget']
    item.realization = data.get('realization', 0)
    item.status = data.get('status', 'Screening')
    item.timeline_start = data.get('timeline_start', '')
    item.timeline_end = data.get('timeline_end', '')
    item.notes = data.get('notes', '')
    db.session.commit()

    category = Category.query.get(item.category_id)
    cat_name = category.name if category else ''
    sub_name = ''
    if item.subcategory_id:
        subcategory = Subcategory.query.get(item.subcategory_id)
        sub_name = subcategory.name if subcategory else ''

    paid_installments = Installment.query.filter_by(budget_item_id=item.id, status='Paid').all()
    total_paid = sum(inst.amount for inst in paid_installments)

    return jsonify(item.to_dict(category_name=cat_name, subcategory_name=sub_name, total_paid=total_paid))


@api.route('/budget-items/<item_id>', methods=['DELETE'])
@require_leader_role
def delete_budget_item(user, item_id):
    item = BudgetItem.query.get(item_id)
    if not item:
        return jsonify({"detail": "Budget item not found"}), 404

    Installment.query.filter_by(budget_item_id=item_id).delete()
    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": "Budget item deleted successfully"})


# ==================== INSTALLMENTS ====================

@api.route('/installments', methods=['GET'])
@require_auth
def get_installments(user):
    budget_item_id = request.args.get('budget_item_id')
    installments = Installment.query.filter_by(budget_item_id=budget_item_id).all()
    return jsonify([i.to_dict() for i in installments])


def check_installment_permission(budget_item_id, user):
    """Check if user has permission for installment operations"""
    budget_item = BudgetItem.query.get(budget_item_id)
    if not budget_item:
        return None, (jsonify({"detail": "Budget item not found"}), 404)

    project = Project.query.get(budget_item.project_id)
    if not project:
        return None, (jsonify({"detail": "Project not found"}), 404)

    if user.role == 'leader':
        return project, None

    if project.bride_email != user.email and project.groom_email != user.email:
        return None, (jsonify({"detail": "Access denied"}), 403)

    if project.event_category == 'Wedding Planner':
        return None, (jsonify({"detail": "Wedding Planner projects are managed by Leader only"}), 403)

    return project, None


@api.route('/installments', methods=['POST'])
@require_auth
def create_installment(user):
    data = request.get_json()
    project, error = check_installment_permission(data['budget_item_id'], user)
    if error:
        return error

    installment = Installment(
        id=str(uuid.uuid4()),
        budget_item_id=data['budget_item_id'],
        amount=data['amount'],
        due_date=data['due_date'],
        status='Unpaid',
        description=data.get('description', ''),
        payment_proof='',
        paid_at='',
        created_at=get_jakarta_now().isoformat()
    )
    db.session.add(installment)
    db.session.commit()
    return jsonify(installment.to_dict())


@api.route('/installments/<installment_id>', methods=['PUT'])
@require_auth
def update_installment(user, installment_id):
    data = request.get_json()
    installment = Installment.query.get(installment_id)
    if not installment:
        return jsonify({"detail": "Installment not found"}), 404

    project, error = check_installment_permission(installment.budget_item_id, user)
    if error:
        return error

    installment.amount = data['amount']
    installment.due_date = data['due_date']
    installment.description = data.get('description', '')
    db.session.commit()
    return jsonify(installment.to_dict())


@api.route('/installments/<installment_id>/pay', methods=['POST'])
@require_auth
def mark_installment_paid(user, installment_id):
    installment = Installment.query.get(installment_id)
    if not installment:
        return jsonify({"detail": "Installment not found"}), 404

    project, error = check_installment_permission(installment.budget_item_id, user)
    if error:
        return error

    installment.status = 'Paid'
    installment.paid_at = get_jakarta_now().isoformat()
    db.session.commit()
    return jsonify(installment.to_dict())


@api.route('/installments/<installment_id>/upload-proof', methods=['POST'])
@require_auth
def upload_payment_proof(user, installment_id):
    installment = Installment.query.get(installment_id)
    if not installment:
        return jsonify({"detail": "Installment not found"}), 404

    project, error = check_installment_permission(installment.budget_item_id, user)
    if error:
        return error

    if 'file' not in request.files:
        return jsonify({"detail": "No file uploaded"}), 400

    file = request.files['file']
    file_ext = Path(file.filename).suffix
    file_name = f"{installment_id}_{uuid.uuid4().hex[:8]}{file_ext}"
    file_path = UPLOAD_DIR / 'payment_proofs' / file_name
    file.save(str(file_path))

    installment.payment_proof = file_name
    installment.status = 'Paid'
    installment.paid_at = get_jakarta_now().isoformat()
    db.session.commit()
    return jsonify(installment.to_dict())


@api.route('/payment-proof/<filename>', methods=['GET'])
@require_auth
def get_payment_proof(user, filename):
    file_path = UPLOAD_DIR / 'payment_proofs' / filename
    if not file_path.exists():
        return jsonify({"detail": "File not found"}), 404
    return send_file(str(file_path))


@api.route('/installments/<installment_id>', methods=['DELETE'])
@require_leader_role
def delete_installment(user, installment_id):
    installment = Installment.query.get(installment_id)
    if not installment:
        return jsonify({"detail": "Installment not found"}), 404

    db.session.delete(installment)
    db.session.commit()
    return jsonify({"message": "Installment deleted successfully"})


# ==================== CRON - PAYMENT REMINDERS ====================

@api.route('/cron/reminders', methods=['GET'])
def run_payment_reminders():
    x_cron_key = request.headers.get('X-Cron-Key', '')
    if x_cron_key != CRON_KEY:
        return jsonify({"detail": "Invalid cron key"}), 401

    today = get_jakarta_now().date()
    results = {"h_minus_3": 0, "due_today": 0, "h_plus_3": 0, "errors": []}

    try:
        unpaid = Installment.query.filter_by(status='Unpaid').all()

        for inst in unpaid:
            try:
                due_date = datetime.strptime(inst.due_date, "%Y-%m-%d").date()
                days_diff = (due_date - today).days

                budget_item = BudgetItem.query.get(inst.budget_item_id)
                if not budget_item:
                    continue

                project = Project.query.get(budget_item.project_id)
                if not project:
                    continue

                item_name = budget_item.item_name
                emails = [project.bride_email, project.groom_email]

                subject = ""
                message = ""

                if days_diff == 3:
                    subject = f"Reminder: Upcoming Payment for {item_name}"
                    message = f"Your payment for <strong>{item_name}</strong> is due in 3 days ({inst.due_date})."
                    results["h_minus_3"] += 1
                elif days_diff == 0:
                    subject = f"Action Required: Payment Due Today for {item_name}"
                    message = f"Your payment for <strong>{item_name}</strong> is due today ({inst.due_date})."
                    results["due_today"] += 1
                elif days_diff == -3:
                    subject = f"Urgent: Payment Overdue for {item_name}"
                    message = f"Your payment for <strong>{item_name}</strong> is 3 days overdue (was due {inst.due_date})."
                    results["h_plus_3"] += 1

                if subject:
                    html_body = f"""
                    <html>
                    <body style="font-family: Arial, sans-serif; padding: 20px; background-color: #FDFBF6;">
                        <div style="max-width: 600px; margin: 0 auto; background: white; padding: 40px; border-radius: 8px;">
                            <h1 style="color: #8B0000; text-align: center;">Knots Wedding Organizer</h1>
                            <h2 style="color: #D4AF37;">{subject}</h2>
                            <p>{message}</p>
                            <div style="background: #FDFBF6; padding: 20px; border-radius: 8px; margin: 20px 0;">
                                <p><strong>Amount:</strong> Rp {inst.amount:,.0f}</p>
                                <p><strong>Description:</strong> {inst.description or '-'}</p>
                            </div>
                            <p>Please contact your wedding planner for payment details.</p>
                            <br>
                            <p style="color: #666;">Best regards,<br><strong style="color: #8B0000;">Knots Wedding Organizer Team</strong></p>
                        </div>
                    </body>
                    </html>
                    """
                    for email in emails:
                        send_email(email, subject, html_body)

            except Exception as e:
                results["errors"].append(f"Error processing installment {inst.id}: {str(e)}")

        log_system_event(
            "CRON_REMINDER",
            f"Payment reminders sent: H-3={results['h_minus_3']}, Due={results['due_today']}, H+3={results['h_plus_3']}",
            str(results)
        )
        return jsonify({"status": "success", "results": results})

    except Exception as e:
        log_system_event("CRON_ERROR", f"Cron job failed: {str(e)}", "")
        return jsonify({"detail": str(e)}), 500


# ==================== PDF EXPORT ====================

@api.route('/projects/<project_id>/export-pdf', methods=['GET'])
@require_auth
def export_project_pdf(user, project_id):
    project = Project.query.get(project_id)
    if not project:
        return jsonify({"detail": "Project not found"}), 404

    if user.role != 'leader':
        if project.bride_email != user.email and project.groom_email != user.email:
            return jsonify({"detail": "Access denied"}), 403

    budget_items = BudgetItem.query.filter_by(project_id=project_id).all()

    # Create PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1*cm, bottomMargin=1*cm, leftMargin=1.5*cm, rightMargin=1.5*cm)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B0000'), alignment=TA_CENTER, spaceAfter=20)
    subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'], fontSize=14, textColor=colors.HexColor('#D4AF37'), alignment=TA_CENTER, spaceAfter=30)
    normal_style = ParagraphStyle('Normal', parent=styles['Normal'], fontSize=10, leading=14)

    elements = []

    # Header
    elements.append(Paragraph("KNOTS", title_style))
    elements.append(Paragraph("Wedding Organizer & Planner", subtitle_style))
    elements.append(Spacer(1, 20))

    # Project Info
    elements.append(Paragraph(f"<b>Wedding of:</b> {project.bride_name} & {project.groom_name}", normal_style))
    elements.append(Paragraph(f"<b>Date:</b> {project.wedding_date}", normal_style))
    elements.append(Paragraph(f"<b>Location:</b> {project.location}", normal_style))
    elements.append(Paragraph(f"<b>Target Budget:</b> Rp {project.target_budget:,.0f}", normal_style))
    elements.append(Spacer(1, 30))

    # Budget Table
    table_data = [['Item Name', 'Vendor', 'Estimated', 'Realization', 'Notes', 'Final Date']]

    for item in budget_items:
        est = item.estimated_budget
        real = item.realization
        if real > est:
            note = 'Over Budget'
        elif real < est:
            note = 'Under Budget'
        else:
            note = 'Suitable'

        last_paid = Installment.query.filter_by(
            budget_item_id=item.id, status='Paid'
        ).order_by(Installment.paid_at.desc()).first()
        final_date = (last_paid.paid_at or '-')[:10] if last_paid else '-'

        table_data.append([
            item.item_name,
            item.vendor_name or '-',
            f"Rp {est:,.0f}",
            f"Rp {real:,.0f}",
            note,
            final_date
        ])

    total_est = sum(i.estimated_budget for i in budget_items)
    total_real = sum(i.realization for i in budget_items)
    table_data.append(['TOTAL', '', f"Rp {total_est:,.0f}", f"Rp {total_real:,.0f}", '', ''])

    table = Table(table_data, colWidths=[2.5*cm, 2.5*cm, 2.5*cm, 2.5*cm, 2*cm, 2*cm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#8B0000')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#FDFBF6')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E0D8')),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#FDFBF6')]),
    ]))

    elements.append(table)
    elements.append(Spacer(1, 30))

    footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=colors.HexColor('#78716C'), alignment=TA_CENTER)
    elements.append(Paragraph(f"Generated on {get_jakarta_now().strftime('%Y-%m-%d %H:%M')} WIB", footer_style))
    elements.append(Paragraph("Knots Wedding Organizer & Planner", footer_style))

    doc.build(elements)
    buffer.seek(0)

    filename = f"knots_budget_{project.bride_name}_{project.groom_name}_{get_jakarta_now().strftime('%Y%m%d')}.pdf"

    return send_file(
        buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=filename
    )


# ==================== LOGS (LEADER ONLY) ====================

@api.route('/logs/login', methods=['GET'])
@require_leader_role
def get_login_logs(user):
    logs = LoginLog.query.order_by(LoginLog.timestamp.desc()).limit(500).all()
    return jsonify([log.to_dict() for log in logs])


@api.route('/logs/system', methods=['GET'])
@require_leader_role
def get_system_logs(user):
    logs = SystemLog.query.order_by(SystemLog.timestamp.desc()).limit(500).all()
    return jsonify([log.to_dict() for log in logs])


# ==================== INVITATION PROJECTS ====================

@api.route('/invitations', methods=['GET'])
@require_auth
def get_invitation_projects(user):
    if user.role == 'leader':
        projects = InvitationProject.query.all()
    else:
        projects = InvitationProject.query.filter_by(client_email=user.email).all()

    result = []
    for p in projects:
        total_rsvp, total_attending = calc_invitation_stats(p.id)
        result.append(p.to_dict(total_rsvp=total_rsvp, total_attending=total_attending))

    return jsonify(result)


@api.route('/invitations/<invitation_id>', methods=['GET'])
@require_auth
def get_invitation_project(user, invitation_id):
    project = InvitationProject.query.get(invitation_id)
    if not project:
        return jsonify({"detail": "Invitation project not found"}), 404

    if user.role != 'leader' and project.client_email != user.email:
        return jsonify({"detail": "Access denied"}), 403

    total_rsvp, total_attending = calc_invitation_stats(project.id)
    return jsonify(project.to_dict(total_rsvp=total_rsvp, total_attending=total_attending))


@api.route('/invitations', methods=['POST'])
@require_leader_role
def create_invitation_project(user):
    data = request.get_json()
    project = InvitationProject(
        id=str(uuid.uuid4()),
        bride_groom_name=data['bride_groom_name'],
        client_email=data['client_email'],
        sangjit_date=data['sangjit_date'],
        sangjit_place=data['sangjit_place'],
        target_pax=data['target_pax'],
        status=data.get('status', 0),
        created_at=get_jakarta_now().isoformat()
    )
    db.session.add(project)
    db.session.commit()
    return jsonify(project.to_dict(total_rsvp=0, total_attending=0))


@api.route('/invitations/<invitation_id>', methods=['PUT'])
@require_leader_role
def update_invitation_project(user, invitation_id):
    data = request.get_json()
    project = InvitationProject.query.get(invitation_id)
    if not project:
        return jsonify({"detail": "Invitation project not found"}), 404

    project.bride_groom_name = data['bride_groom_name']
    project.client_email = data['client_email']
    project.sangjit_date = data['sangjit_date']
    project.sangjit_place = data['sangjit_place']
    project.target_pax = data['target_pax']
    project.status = data.get('status', 0)
    db.session.commit()

    total_rsvp, total_attending = calc_invitation_stats(project.id)
    return jsonify(project.to_dict(total_rsvp=total_rsvp, total_attending=total_attending))


@api.route('/invitations/<invitation_id>', methods=['DELETE'])
@require_leader_role
def delete_invitation_project(user, invitation_id):
    project = InvitationProject.query.get(invitation_id)
    if not project:
        return jsonify({"detail": "Invitation project not found"}), 404

    SangjitRsvp.query.filter_by(invitation_id=invitation_id).delete()
    db.session.delete(project)
    db.session.commit()
    return jsonify({"message": "Invitation project deleted successfully"})


# ==================== SANGJIT RSVP ====================

@api.route('/invitations/<invitation_id>/rsvps', methods=['GET'])
@require_auth
def get_sangjit_rsvps(user, invitation_id):
    project = InvitationProject.query.get(invitation_id)
    if not project:
        return jsonify({"detail": "Invitation project not found"}), 404

    if user.role != 'leader' and project.client_email != user.email:
        return jsonify({"detail": "Access denied"}), 403

    rsvps = SangjitRsvp.query.filter_by(invitation_id=invitation_id).order_by(SangjitRsvp.submitted_at.desc()).all()
    return jsonify([r.to_dict() for r in rsvps])


@api.route('/rsvps/all', methods=['GET'])
@require_leader_role
def get_all_rsvps(user):
    """Leader only - get all RSVPs across all projects"""
    rsvps = SangjitRsvp.query.order_by(SangjitRsvp.submitted_at.desc()).all()
    return jsonify([r.to_dict() for r in rsvps])


@api.route('/invitations/<invitation_id>/rsvps', methods=['POST'])
@require_auth
def create_sangjit_rsvp(user, invitation_id):
    data = request.get_json()
    project = InvitationProject.query.get(invitation_id)
    if not project:
        return jsonify({"detail": "Invitation project not found"}), 404

    if user.role != 'leader' and project.client_email != user.email:
        return jsonify({"detail": "Access denied"}), 403

    valid_statuses = ["No Attendance", "Yes - 1 Person", "Yes - 2 People"]
    status = data.get('status', 'No Attendance')
    if status not in valid_statuses:
        return jsonify({"detail": f"Invalid status. Must be one of: {valid_statuses}"}), 400

    rsvp = SangjitRsvp(
        id=str(uuid.uuid4()),
        invitation_id=invitation_id,
        guest_name=data['guest_name'],
        status=status,
        no_table=data.get('no_table', 0),
        description=data.get('description', ''),
        submitted_at=get_jakarta_now().isoformat(),
        modify_by=user.email,
        modify_date=get_jakarta_now().isoformat()
    )
    db.session.add(rsvp)
    db.session.commit()
    return jsonify(rsvp.to_dict())


@api.route('/rsvps/<rsvp_id>', methods=['PUT'])
@require_auth
def update_sangjit_rsvp(user, rsvp_id):
    data = request.get_json()
    rsvp = SangjitRsvp.query.get(rsvp_id)
    if not rsvp:
        return jsonify({"detail": "RSVP not found"}), 404

    project = InvitationProject.query.get(rsvp.invitation_id)
    if not project:
        return jsonify({"detail": "Invitation project not found"}), 404

    if user.role != 'leader' and project.client_email != user.email:
        return jsonify({"detail": "Access denied"}), 403

    if data.get('status'):
        valid_statuses = ["No Attendance", "Yes - 1 Person", "Yes - 2 People"]
        if data['status'] not in valid_statuses:
            return jsonify({"detail": f"Invalid status. Must be one of: {valid_statuses}"}), 400

    if 'guest_name' in data and data['guest_name'] is not None:
        rsvp.guest_name = data['guest_name']
    if 'status' in data and data['status'] is not None:
        rsvp.status = data['status']
    if 'no_table' in data and data['no_table'] is not None:
        rsvp.no_table = data['no_table']
    if 'description' in data and data['description'] is not None:
        rsvp.description = data['description']

    rsvp.modify_by = user.email
    rsvp.modify_date = get_jakarta_now().isoformat()
    db.session.commit()
    return jsonify(rsvp.to_dict())


@api.route('/rsvps/<rsvp_id>', methods=['DELETE'])
@require_auth
def delete_sangjit_rsvp(user, rsvp_id):
    rsvp = SangjitRsvp.query.get(rsvp_id)
    if not rsvp:
        return jsonify({"detail": "RSVP not found"}), 404

    project = InvitationProject.query.get(rsvp.invitation_id)
    if not project:
        return jsonify({"detail": "Invitation project not found"}), 404

    if user.role != 'leader' and project.client_email != user.email:
        return jsonify({"detail": "Access denied"}), 403

    db.session.delete(rsvp)
    db.session.commit()
    return jsonify({"message": "RSVP deleted successfully"})


# ==================== INIT & REGISTER ====================

app.register_blueprint(api)

CORS(app,
    supports_credentials=True,
    origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    methods=["*"],
    allow_headers=["*"]
)


def init_default_data():
    """Create default leader account and categories if not exists"""
    with app.app_context():
        # Default leader
        existing = User.query.filter_by(role='leader').first()
        if not existing:
            leader = User(
                id=str(uuid.uuid4()),
                email='admin@knots.com',
                full_name='Admin Leader',
                password_hash=hash_password('admin123'),
                role='leader',
                created_at=get_jakarta_now().isoformat()
            )
            db.session.add(leader)
            db.session.commit()
            logger.info("Default leader account created: admin@knots.com / admin123")

        # Default test client
        test_client = User.query.filter_by(email='client@knots.com').first()
        if not test_client:
            client_user = User(
                id=str(uuid.uuid4()),
                email='client@knots.com',
                full_name='Test Client',
                password_hash=hash_password('client123'),
                role='client',
                created_at=get_jakarta_now().isoformat()
            )
            db.session.add(client_user)
            db.session.commit()
            logger.info("Default test client account created: client@knots.com / client123")

        # Default categories and subcategories
        cat_count = Category.query.count()
        if cat_count == 0:
            default_data = {
                "BRIDE": ["Wedding Gown", "MUA + Hairstylist", "Hairpiece", "Heels", "Robe", "Hand Bouquet"],
                "GROOM": ["Suit + Shirt + Trousers + Tie", "Shoe", "Belt", "Parfum", "Hairstylist", "Corsage"],
                "HOLY MATRIMONY": ["Place", "Holy Matrimony Decoration", "Persembahan", "Choir", "Stipendium"],
                "RECEPTION": ["Venue", "Catering", "Venue + Catering", "Reception Decoration", "Lighting", "Entertainment", "Master of Ceremony (MC)", "Wedding Cake", "Invitation", "E-Invitation", "E-Guest Book", "Usher", "Guest Star", "LED Screen", "Souvenir"],
                "MOM OF GROOM": ["Morning Dress", "Night Dress", "Shoe"],
                "SISTER OF GROOM": ["Morning Dress", "Night Dress", "Shoe"],
                "FATHER OF GROOM": ["Suit + Shirt + Trousers + Tie", "Shoe", "Belt", "Hairstylist"],
                "BROTHER OF GROOM": ["Suit + Shirt + Trousers + Tie", "Shoe", "Belt", "Hairstylist"],
                "OTHERS": ["Wedding Car", "Photographer + Videographer", "Candid Photographer", "Wedding Content Creator (WCC)"]
            }
            for cat_name, subcats in default_data.items():
                cat_id = str(uuid.uuid4())
                category = Category(
                    id=cat_id,
                    name=cat_name,
                    description=f"{cat_name} related items",
                    created_at=get_jakarta_now().isoformat()
                )
                db.session.add(category)
                for sub_name in subcats:
                    subcategory = Subcategory(
                        id=str(uuid.uuid4()),
                        category_id=cat_id,
                        name=sub_name,
                        description='',
                        created_at=get_jakarta_now().isoformat()
                    )
                    db.session.add(subcategory)
            db.session.commit()
            logger.info("Default categories and subcategories created")


if __name__ == '__main__':
    init_default_data()
    app.run(host='0.0.0.0', port=8001, debug=True)
