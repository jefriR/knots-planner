from fastapi import FastAPI, APIRouter, HTTPException, Depends, Header, UploadFile, File, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import FileResponse, StreamingResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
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
from reportlab.lib.units import inch, cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
import aiofiles
import pytz

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Jakarta timezone
JAKARTA_TZ = pytz.timezone('Asia/Jakarta')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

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

# Create the main app
app = FastAPI(title="Knots Wedding CRM")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

security = HTTPBearer()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== MODELS ====================

class UserBase(BaseModel):
    model_config = ConfigDict(extra="ignore")
    email: EmailStr
    full_name: str
    role: str = "client"  # "leader" or "client"

class UserCreate(BaseModel):
    email: EmailStr
    full_name: str
    password: str
    role: str = "client"

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    email: str
    full_name: str
    role: str
    created_at: str

class PasswordChange(BaseModel):
    current_password: str
    new_password: str

class CategoryCreate(BaseModel):
    name: str
    description: Optional[str] = ""

class CategoryResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    name: str
    description: str
    created_at: str

class SubcategoryCreate(BaseModel):
    category_id: str
    name: str
    description: Optional[str] = ""

class SubcategoryResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    category_id: str
    category_name: Optional[str] = ""
    name: str
    description: str
    created_at: str

class ProjectCreate(BaseModel):
    bride_name: str
    groom_name: str
    bride_email: EmailStr
    groom_email: EmailStr
    wedding_date: str
    location: str
    target_budget: float
    event_category: str = "Wedding Planner"  # "Wedding Planner", "Wedding Organizer", "Sangjit"
    notes: Optional[str] = ""
    status: Optional[int] = 0  # 0=Active, 1=Finish, 2=Pending

class ProjectResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    bride_name: str
    groom_name: str
    bride_email: str
    groom_email: str
    wedding_date: str
    location: str
    target_budget: float
    event_category: Optional[str] = "Wedding Planner"
    notes: str
    status: int = 0
    created_at: str
    total_estimated: Optional[float] = 0
    total_realized: Optional[float] = 0

class BudgetItemCreate(BaseModel):
    project_id: str
    category_id: str
    subcategory_id: Optional[str] = ""
    item_name: Optional[str] = ""
    vendor_name: Optional[str] = ""
    estimated_budget: Optional[float] = 0
    realization: Optional[float] = 0
    status: str = "Screening"  # Screening, Deal, Progress, Done
    timeline_start: Optional[str] = ""
    timeline_end: Optional[str] = ""
    notes: Optional[str] = ""

class BudgetItemResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    project_id: str
    category_id: str
    category_name: Optional[str] = ""
    subcategory_id: str
    subcategory_name: Optional[str] = ""
    item_name: str
    vendor_name: str
    estimated_budget: float
    realization: float
    status: str
    timeline_start: str
    timeline_end: str
    notes: str
    total_paid: Optional[float] = 0
    contract_price: Optional[float] = 0
    created_at: str

class InstallmentCreate(BaseModel):
    budget_item_id: str
    amount: float
    due_date: str
    description: Optional[str] = ""

class InstallmentResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    budget_item_id: str
    amount: float
    due_date: str
    status: str  # Unpaid, Paid
    description: str
    payment_proof: Optional[str] = ""
    paid_at: Optional[str] = ""
    created_at: str

class LoginLogResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_email: str
    timestamp: str
    ip_address: str
    device_type: str

class SystemLogResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    log_type: str
    message: str
    details: str
    timestamp: str

# ==================== INVITATION MODELS ====================

class InvitationProjectCreate(BaseModel):
    bride_groom_name: str
    client_email: EmailStr
    sangjit_date: str
    sangjit_place: str
    target_pax: int
    status: Optional[int] = 0  # 0=Active, 1=Finish, 2=Pending

class InvitationProjectResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    bride_groom_name: str
    client_email: str
    sangjit_date: str
    sangjit_place: str
    target_pax: int
    status: int = 0
    created_at: str
    total_rsvp: Optional[int] = 0
    total_attending: Optional[int] = 0

class SangjitRsvpCreate(BaseModel):
    invitation_id: str
    guest_name: str
    status: str = "No Attendance"  # "No Attendance", "Yes - 1 Person", "Yes - 2 People"
    no_table: int = 0
    description: Optional[str] = ""

class SangjitRsvpUpdate(BaseModel):
    guest_name: Optional[str] = None
    status: Optional[str] = None
    no_table: Optional[int] = None
    description: Optional[str] = None

class SangjitRsvpResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    invitation_id: str
    guest_name: str
    status: str
    no_table: int
    description: str
    submitted_at: str
    modify_by: Optional[str] = ""
    modify_date: Optional[str] = ""

# ==================== HELPER FUNCTIONS ====================

def get_jakarta_now():
    return datetime.now(JAKARTA_TZ)

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)

def generate_random_password(length: int = 12) -> str:
    chars = string.ascii_letters + string.digits
    return ''.join(secrets.choice(chars) for _ in range(length))

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def require_leader(user: dict = Depends(get_current_user)):
    if user.get("role") != "leader":
        raise HTTPException(status_code=403, detail="Leader access required")
    return user

def send_email(to_email: str, subject: str, html_body: str):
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

async def log_system_event(log_type: str, message: str, details: str = ""):
    """Log system events"""
    log_entry = {
        "id": str(uuid.uuid4()),
        "log_type": log_type,
        "message": message,
        "details": details,
        "timestamp": get_jakarta_now().isoformat()
    }
    await db.system_logs.insert_one(log_entry)

# ==================== AUTH ROUTES ====================

@api_router.post("/auth/login")
async def login(data: UserLogin, request: Request):
    user = await db.users.find_one({"email": data.email}, {"_id": 0})
    if not user or not verify_password(data.password, user.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Client login restriction: only allow if at least one active project/invitation
    if user["role"] == "client":
        email = user["email"]
        active_project = await db.projects.find_one({
            "$or": [{"bride_email": email}, {"groom_email": email}],
            "status": 0
        }, {"_id": 0, "id": 1})
        active_invitation = await db.invitation_projects.find_one({
            "client_email": email,
            "status": 0
        }, {"_id": 0, "id": 1})
        if not active_project and not active_invitation:
            raise HTTPException(status_code=403, detail="Your project access is currently inactive. Please contact your wedding planner.")
    
    # Log login
    log_entry = {
        "id": str(uuid.uuid4()),
        "user_email": user["email"],
        "timestamp": get_jakarta_now().isoformat(),
        "ip_address": request.client.host if request.client else "unknown",
        "device_type": request.headers.get("User-Agent", "unknown")[:200]
    }
    await db.login_logs.insert_one(log_entry)
    
    token = create_token({"sub": user["id"], "email": user["email"], "role": user["role"]})
    return {
        "token": token,
        "user": {
            "id": user["id"],
            "email": user["email"],
            "full_name": user["full_name"],
            "role": user["role"]
        }
    }

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(user: dict = Depends(get_current_user)):
    return UserResponse(
        id=user["id"],
        email=user["email"],
        full_name=user["full_name"],
        role=user["role"],
        created_at=user.get("created_at", "")
    )

@api_router.get("/auth/client-access")
async def get_client_access(user: dict = Depends(get_current_user)):
    """Get what menus a client has access to based on their email registration (only active status=0)"""
    if user["role"] == "leader":
        return {
            "has_projects": True,
            "has_invitations": True,
            "projects": [],
            "invitations": []
        }
    
    email = user["email"]
    
    # Check active projects where client email is bride or groom
    projects = await db.projects.find({
        "$or": [
            {"bride_email": email},
            {"groom_email": email}
        ],
        "status": 0
    }, {"_id": 0, "id": 1, "bride_name": 1, "groom_name": 1}).to_list(100)
    
    # Check active invitations where client email is registered
    invitations = await db.invitation_projects.find({
        "client_email": email,
        "status": 0
    }, {"_id": 0, "id": 1, "bride_groom_name": 1}).to_list(100)
    
    return {
        "has_projects": len(projects) > 0,
        "has_invitations": len(invitations) > 0,
        "projects": projects,
        "invitations": invitations
    }

@api_router.post("/auth/change-password")
async def change_password(data: PasswordChange, user: dict = Depends(get_current_user)):
    if not verify_password(data.current_password, user.get("password_hash", "")):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    
    new_hash = hash_password(data.new_password)
    await db.users.update_one({"id": user["id"]}, {"$set": {"password_hash": new_hash}})
    return {"message": "Password updated successfully"}

# ==================== USER MANAGEMENT (LEADER ONLY) ====================

@api_router.get("/users", response_model=List[UserResponse])
async def get_users(user: dict = Depends(require_leader)):
    users = await db.users.find({}, {"_id": 0, "password_hash": 0}).to_list(1000)
    return [UserResponse(**u) for u in users]

@api_router.post("/users", response_model=UserResponse)
async def create_user(data: UserCreate, user: dict = Depends(require_leader)):
    existing = await db.users.find_one({"email": data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    new_user = {
        "id": str(uuid.uuid4()),
        "email": data.email,
        "full_name": data.full_name,
        "password_hash": hash_password(data.password),
        "role": data.role,
        "created_at": get_jakarta_now().isoformat()
    }
    await db.users.insert_one(new_user)
    
    return UserResponse(
        id=new_user["id"],
        email=new_user["email"],
        full_name=new_user["full_name"],
        role=new_user["role"],
        created_at=new_user["created_at"]
    )

@api_router.post("/users/{user_id}/reset-password")
async def reset_user_password(user_id: str, leader: dict = Depends(require_leader)):
    target_user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    new_password = generate_random_password()
    new_hash = hash_password(new_password)
    await db.users.update_one({"id": user_id}, {"$set": {"password_hash": new_hash}})
    
    # Send email with new password
    html_body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; padding: 20px;">
        <h2 style="color: #8B0000;">Password Reset - Knots Wedding Organizer</h2>
        <p>Dear {target_user['full_name']},</p>
        <p>Your password has been reset. Here are your new credentials:</p>
        <p><strong>Email:</strong> {target_user['email']}</p>
        <p><strong>New Password:</strong> {new_password}</p>
        <p>Please change your password after logging in.</p>
        <br>
        <p>Best regards,<br>Knots Wedding Organizer Team</p>
    </body>
    </html>
    """
    send_email(target_user['email'], "Password Reset - Knots Wedding Organizer", html_body)
    
    return {"message": "Password reset successfully. New password sent to user's email."}

@api_router.delete("/users/{user_id}")
async def delete_user(user_id: str, leader: dict = Depends(require_leader)):
    result = await db.users.delete_one({"id": user_id, "role": {"$ne": "leader"}})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found or cannot delete leader")
    return {"message": "User deleted successfully"}

# ==================== CATEGORIES ====================

@api_router.get("/categories", response_model=List[CategoryResponse])
async def get_categories(user: dict = Depends(get_current_user)):
    categories = await db.categories.find({}, {"_id": 0}).to_list(1000)
    return [CategoryResponse(**c) for c in categories]

@api_router.post("/categories", response_model=CategoryResponse)
async def create_category(data: CategoryCreate, user: dict = Depends(require_leader)):
    category = {
        "id": str(uuid.uuid4()),
        "name": data.name,
        "description": data.description or "",
        "created_at": get_jakarta_now().isoformat()
    }
    await db.categories.insert_one(category)
    return CategoryResponse(**category)

@api_router.put("/categories/{category_id}", response_model=CategoryResponse)
async def update_category(category_id: str, data: CategoryCreate, user: dict = Depends(require_leader)):
    result = await db.categories.update_one(
        {"id": category_id},
        {"$set": {"name": data.name, "description": data.description or ""}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Category not found")
    category = await db.categories.find_one({"id": category_id}, {"_id": 0})
    return CategoryResponse(**category)

@api_router.delete("/categories/{category_id}")
async def delete_category(category_id: str, user: dict = Depends(require_leader)):
    result = await db.categories.delete_one({"id": category_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Category not found")
    # Also delete subcategories
    await db.subcategories.delete_many({"category_id": category_id})
    return {"message": "Category deleted successfully"}

# ==================== SUBCATEGORIES ====================

@api_router.get("/subcategories", response_model=List[SubcategoryResponse])
async def get_subcategories(category_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    query = {}
    if category_id:
        query["category_id"] = category_id
    subcategories = await db.subcategories.find(query, {"_id": 0}).to_list(1000)
    
    # Get category names
    for sub in subcategories:
        category = await db.categories.find_one({"id": sub["category_id"]}, {"_id": 0})
        sub["category_name"] = category["name"] if category else ""
    
    return [SubcategoryResponse(**s) for s in subcategories]

@api_router.post("/subcategories", response_model=SubcategoryResponse)
async def create_subcategory(data: SubcategoryCreate, user: dict = Depends(require_leader)):
    category = await db.categories.find_one({"id": data.category_id}, {"_id": 0})
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    subcategory = {
        "id": str(uuid.uuid4()),
        "category_id": data.category_id,
        "name": data.name,
        "description": data.description or "",
        "created_at": get_jakarta_now().isoformat()
    }
    await db.subcategories.insert_one(subcategory)
    subcategory["category_name"] = category["name"]
    return SubcategoryResponse(**subcategory)

@api_router.put("/subcategories/{subcategory_id}", response_model=SubcategoryResponse)
async def update_subcategory(subcategory_id: str, data: SubcategoryCreate, user: dict = Depends(require_leader)):
    result = await db.subcategories.update_one(
        {"id": subcategory_id},
        {"$set": {"name": data.name, "description": data.description or "", "category_id": data.category_id}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Subcategory not found")
    subcategory = await db.subcategories.find_one({"id": subcategory_id}, {"_id": 0})
    category = await db.categories.find_one({"id": subcategory["category_id"]}, {"_id": 0})
    subcategory["category_name"] = category["name"] if category else ""
    return SubcategoryResponse(**subcategory)

@api_router.delete("/subcategories/{subcategory_id}")
async def delete_subcategory(subcategory_id: str, user: dict = Depends(require_leader)):
    result = await db.subcategories.delete_one({"id": subcategory_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Subcategory not found")
    return {"message": "Subcategory deleted successfully"}

# ==================== PROJECTS ====================

@api_router.get("/projects", response_model=List[ProjectResponse])
async def get_projects(user: dict = Depends(get_current_user)):
    if user["role"] == "leader":
        projects = await db.projects.find({}, {"_id": 0}).to_list(1000)
    else:
        # Clients only see their projects
        projects = await db.projects.find({
            "$or": [
                {"bride_email": user["email"]},
                {"groom_email": user["email"]}
            ]
        }, {"_id": 0}).to_list(1000)
    
    # Calculate totals for each project
    for project in projects:
        budget_items = await db.budget_items.find({"project_id": project["id"]}, {"_id": 0}).to_list(1000)
        project["total_estimated"] = sum(item.get("estimated_budget", 0) for item in budget_items)
        project["total_realized"] = sum(item.get("realization", 0) for item in budget_items)
    
    return [ProjectResponse(**p) for p in projects]

@api_router.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check access
    if user["role"] != "leader":
        if project["bride_email"] != user["email"] and project["groom_email"] != user["email"]:
            raise HTTPException(status_code=403, detail="Access denied")
    
    budget_items = await db.budget_items.find({"project_id": project["id"]}, {"_id": 0}).to_list(1000)
    project["total_estimated"] = sum(item.get("estimated_budget", 0) for item in budget_items)
    project["total_realized"] = sum(item.get("realization", 0) for item in budget_items)
    
    return ProjectResponse(**project)

@api_router.post("/projects", response_model=ProjectResponse)
async def create_project(data: ProjectCreate, user: dict = Depends(require_leader)):
    project = {
        "id": str(uuid.uuid4()),
        "bride_name": data.bride_name,
        "groom_name": data.groom_name,
        "bride_email": data.bride_email,
        "groom_email": data.groom_email,
        "wedding_date": data.wedding_date,
        "location": data.location,
        "target_budget": data.target_budget,
        "event_category": data.event_category,
        "notes": data.notes or "",
        "status": data.status if data.status is not None else 0,
        "created_at": get_jakarta_now().isoformat()
    }
    await db.projects.insert_one(project)
    
    # Create client accounts and send welcome emails
    dashboard_url = os.environ.get('REACT_APP_BACKEND_URL', 'https://wedding-finance-hub-1.preview.emergentagent.com').replace('/api', '')
    
    for email, name in [(data.bride_email, data.bride_name), (data.groom_email, data.groom_name)]:
        existing = await db.users.find_one({"email": email})
        if not existing:
            password = generate_random_password()
            new_user = {
                "id": str(uuid.uuid4()),
                "email": email,
                "full_name": name,
                "password_hash": hash_password(password),
                "role": "client",
                "created_at": get_jakarta_now().isoformat()
            }
            await db.users.insert_one(new_user)
            
            # Send welcome email
            html_body = f"""
            <html>
            <body style="font-family: Arial, sans-serif; padding: 20px; background-color: #FDFBF6;">
                <div style="max-width: 600px; margin: 0 auto; background: white; padding: 40px; border-radius: 8px;">
                    <h1 style="color: #8B0000; text-align: center;">Welcome to Knots</h1>
                    <h2 style="color: #D4AF37; text-align: center;">Wedding Organizer & Planner</h2>
                    <p>Dear {name},</p>
                    <p>Congratulations on your upcoming wedding! We are thrilled to be part of your special journey.</p>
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
    all_categories = await db.categories.find({}, {"_id": 0}).to_list(1000)
    for cat in all_categories:
        all_subs = await db.subcategories.find({"category_id": cat["id"]}, {"_id": 0}).to_list(1000)
        for sub in all_subs:
            budget_item = {
                "id": str(uuid.uuid4()),
                "project_id": project["id"],
                "category_id": cat["id"],
                "subcategory_id": sub["id"],
                "item_name": "",
                "vendor_name": "",
                "estimated_budget": 0,
                "realization": 0,
                "status": "Screening",
                "timeline_start": "",
                "timeline_end": "",
                "notes": "",
                "created_at": get_jakarta_now().isoformat()
            }
            await db.budget_items.insert_one(budget_item)
    
    project["total_estimated"] = 0
    project["total_realized"] = 0
    return ProjectResponse(**project)

@api_router.put("/projects/{project_id}", response_model=ProjectResponse)
async def update_project(project_id: str, data: ProjectCreate, user: dict = Depends(require_leader)):
    result = await db.projects.update_one(
        {"id": project_id},
        {"$set": {
            "bride_name": data.bride_name,
            "groom_name": data.groom_name,
            "bride_email": data.bride_email,
            "groom_email": data.groom_email,
            "wedding_date": data.wedding_date,
            "location": data.location,
            "target_budget": data.target_budget,
            "event_category": data.event_category,
            "notes": data.notes or "",
            "status": data.status if data.status is not None else 0
        }}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = await db.projects.find_one({"id": project_id}, {"_id": 0})
    budget_items = await db.budget_items.find({"project_id": project["id"]}, {"_id": 0}).to_list(1000)
    project["total_estimated"] = sum(item.get("estimated_budget", 0) for item in budget_items)
    project["total_realized"] = sum(item.get("realization", 0) for item in budget_items)
    return ProjectResponse(**project)

@api_router.delete("/projects/{project_id}")
async def delete_project(project_id: str, user: dict = Depends(require_leader)):
    result = await db.projects.delete_one({"id": project_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    # Delete related budget items and installments
    await db.budget_items.delete_many({"project_id": project_id})
    return {"message": "Project deleted successfully"}

# ==================== BUDGET ITEMS ====================

@api_router.get("/budget-items", response_model=List[BudgetItemResponse])
async def get_budget_items(project_id: str, user: dict = Depends(get_current_user)):
    # Check project access
    project = await db.projects.find_one({"id": project_id}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    if user["role"] != "leader":
        if project["bride_email"] != user["email"] and project["groom_email"] != user["email"]:
            raise HTTPException(status_code=403, detail="Access denied")
    
    items = await db.budget_items.find({"project_id": project_id}, {"_id": 0}).to_list(1000)
    
    # Enrich with category/subcategory names and payment totals
    for item in items:
        category = await db.categories.find_one({"id": item.get("category_id")}, {"_id": 0})
        item["category_name"] = category["name"] if category else ""
        
        if item.get("subcategory_id"):
            subcategory = await db.subcategories.find_one({"id": item["subcategory_id"]}, {"_id": 0})
            item["subcategory_name"] = subcategory["name"] if subcategory else ""
        else:
            item["subcategory_name"] = ""
        
        # Calculate total paid
        installments = await db.installments.find({"budget_item_id": item["id"], "status": "Paid"}, {"_id": 0}).to_list(1000)
        item["total_paid"] = sum(inst.get("amount", 0) for inst in installments)
        item["contract_price"] = item.get("realization", 0)
    
    return [BudgetItemResponse(**i) for i in items]

@api_router.post("/budget-items", response_model=BudgetItemResponse)
async def create_budget_item(data: BudgetItemCreate, user: dict = Depends(get_current_user)):
    # Check project access and permissions
    project = await db.projects.find_one({"id": data.project_id}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check access
    if user["role"] != "leader":
        if project.get("bride_email") != user["email"] and project.get("groom_email") != user["email"]:
            raise HTTPException(status_code=403, detail="Access denied")
        # Wedding Planner category: client cannot create
        if project.get("event_category") == "Wedding Planner":
            raise HTTPException(status_code=403, detail="Wedding Planner projects are managed by Leader only")
    
    item = {
        "id": str(uuid.uuid4()),
        "project_id": data.project_id,
        "category_id": data.category_id,
        "subcategory_id": data.subcategory_id or "",
        "item_name": data.item_name,
        "vendor_name": data.vendor_name or "",
        "estimated_budget": data.estimated_budget,
        "realization": data.realization or 0,
        "status": data.status,
        "timeline_start": data.timeline_start or "",
        "timeline_end": data.timeline_end or "",
        "notes": data.notes or "",
        "created_at": get_jakarta_now().isoformat()
    }
    await db.budget_items.insert_one(item)
    
    category = await db.categories.find_one({"id": data.category_id}, {"_id": 0})
    item["category_name"] = category["name"] if category else ""
    item["subcategory_name"] = ""
    if data.subcategory_id:
        subcategory = await db.subcategories.find_one({"id": data.subcategory_id}, {"_id": 0})
        item["subcategory_name"] = subcategory["name"] if subcategory else ""
    item["total_paid"] = 0
    item["contract_price"] = item["realization"]
    
    return BudgetItemResponse(**item)

@api_router.put("/budget-items/{item_id}", response_model=BudgetItemResponse)
async def update_budget_item(item_id: str, data: BudgetItemCreate, user: dict = Depends(get_current_user)):
    # Get item and check project access
    existing_item = await db.budget_items.find_one({"id": item_id}, {"_id": 0})
    if not existing_item:
        raise HTTPException(status_code=404, detail="Budget item not found")
    
    project = await db.projects.find_one({"id": existing_item["project_id"]}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check access
    if user["role"] != "leader":
        if project.get("bride_email") != user["email"] and project.get("groom_email") != user["email"]:
            raise HTTPException(status_code=403, detail="Access denied")
        # Wedding Planner category: client cannot update
        if project.get("event_category") == "Wedding Planner":
            raise HTTPException(status_code=403, detail="Wedding Planner projects are managed by Leader only")
    
    result = await db.budget_items.update_one(
        {"id": item_id},
        {"$set": {
            "category_id": data.category_id,
            "subcategory_id": data.subcategory_id or "",
            "item_name": data.item_name,
            "vendor_name": data.vendor_name or "",
            "estimated_budget": data.estimated_budget,
            "realization": data.realization or 0,
            "status": data.status,
            "timeline_start": data.timeline_start or "",
            "timeline_end": data.timeline_end or "",
            "notes": data.notes or ""
        }}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Budget item not found")
    
    item = await db.budget_items.find_one({"id": item_id}, {"_id": 0})
    category = await db.categories.find_one({"id": item["category_id"]}, {"_id": 0})
    item["category_name"] = category["name"] if category else ""
    item["subcategory_name"] = ""
    if item.get("subcategory_id"):
        subcategory = await db.subcategories.find_one({"id": item["subcategory_id"]}, {"_id": 0})
        item["subcategory_name"] = subcategory["name"] if subcategory else ""
    
    installments = await db.installments.find({"budget_item_id": item["id"], "status": "Paid"}, {"_id": 0}).to_list(1000)
    item["total_paid"] = sum(inst.get("amount", 0) for inst in installments)
    item["contract_price"] = item["realization"]
    
    return BudgetItemResponse(**item)

@api_router.delete("/budget-items/{item_id}")
async def delete_budget_item(item_id: str, user: dict = Depends(require_leader)):
    # Only leader can delete budget items
    result = await db.budget_items.delete_one({"id": item_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Budget item not found")
    await db.installments.delete_many({"budget_item_id": item_id})
    return {"message": "Budget item deleted successfully"}

# ==================== INSTALLMENTS ====================

@api_router.get("/installments", response_model=List[InstallmentResponse])
async def get_installments(budget_item_id: str, user: dict = Depends(get_current_user)):
    installments = await db.installments.find({"budget_item_id": budget_item_id}, {"_id": 0}).to_list(1000)
    return [InstallmentResponse(**i) for i in installments]

# Helper to check installment permissions
async def check_installment_permission(budget_item_id: str, user: dict, action: str = "update"):
    """Check if user has permission for installment operations"""
    budget_item = await db.budget_items.find_one({"id": budget_item_id}, {"_id": 0})
    if not budget_item:
        raise HTTPException(status_code=404, detail="Budget item not found")
    
    project = await db.projects.find_one({"id": budget_item["project_id"]}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    if user["role"] == "leader":
        return project
    
    # Check client access
    if project.get("bride_email") != user["email"] and project.get("groom_email") != user["email"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Wedding Planner: client cannot modify
    if project.get("event_category") == "Wedding Planner":
        raise HTTPException(status_code=403, detail="Wedding Planner projects are managed by Leader only")
    
    return project

@api_router.post("/installments", response_model=InstallmentResponse)
async def create_installment(data: InstallmentCreate, user: dict = Depends(get_current_user)):
    await check_installment_permission(data.budget_item_id, user, "create")
    
    installment = {
        "id": str(uuid.uuid4()),
        "budget_item_id": data.budget_item_id,
        "amount": data.amount,
        "due_date": data.due_date,
        "status": "Unpaid",
        "description": data.description or "",
        "payment_proof": "",
        "paid_at": "",
        "created_at": get_jakarta_now().isoformat()
    }
    await db.installments.insert_one(installment)
    return InstallmentResponse(**installment)

@api_router.put("/installments/{installment_id}", response_model=InstallmentResponse)
async def update_installment(installment_id: str, data: InstallmentCreate, user: dict = Depends(get_current_user)):
    installment = await db.installments.find_one({"id": installment_id}, {"_id": 0})
    if not installment:
        raise HTTPException(status_code=404, detail="Installment not found")
    
    await check_installment_permission(installment["budget_item_id"], user, "update")
    
    result = await db.installments.update_one(
        {"id": installment_id},
        {"$set": {
            "amount": data.amount,
            "due_date": data.due_date,
            "description": data.description or ""
        }}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Installment not found")
    installment = await db.installments.find_one({"id": installment_id}, {"_id": 0})
    return InstallmentResponse(**installment)

@api_router.post("/installments/{installment_id}/pay")
async def mark_installment_paid(installment_id: str, user: dict = Depends(get_current_user)):
    installment = await db.installments.find_one({"id": installment_id}, {"_id": 0})
    if not installment:
        raise HTTPException(status_code=404, detail="Installment not found")
    
    await check_installment_permission(installment["budget_item_id"], user, "update")
    
    result = await db.installments.update_one(
        {"id": installment_id},
        {"$set": {"status": "Paid", "paid_at": get_jakarta_now().isoformat()}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Installment not found")
    installment = await db.installments.find_one({"id": installment_id}, {"_id": 0})
    return InstallmentResponse(**installment)

@api_router.post("/installments/{installment_id}/upload-proof")
async def upload_payment_proof(installment_id: str, file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    installment = await db.installments.find_one({"id": installment_id}, {"_id": 0})
    if not installment:
        raise HTTPException(status_code=404, detail="Installment not found")
    
    await check_installment_permission(installment["budget_item_id"], user, "update")
    
    # Save file
    file_ext = Path(file.filename).suffix
    file_name = f"{installment_id}_{uuid.uuid4().hex[:8]}{file_ext}"
    file_path = UPLOAD_DIR / 'payment_proofs' / file_name
    
    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)
    
    # Update installment
    await db.installments.update_one(
        {"id": installment_id},
        {"$set": {"payment_proof": file_name, "status": "Paid", "paid_at": get_jakarta_now().isoformat()}}
    )
    
    installment = await db.installments.find_one({"id": installment_id}, {"_id": 0})
    return InstallmentResponse(**installment)

@api_router.get("/payment-proof/{filename}")
async def get_payment_proof(filename: str, user: dict = Depends(get_current_user)):
    file_path = UPLOAD_DIR / 'payment_proofs' / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path)

@api_router.delete("/installments/{installment_id}")
async def delete_installment(installment_id: str, user: dict = Depends(require_leader)):
    # Only leader can delete installments
    result = await db.installments.delete_one({"id": installment_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Installment not found")
    return {"message": "Installment deleted successfully"}

# ==================== CRON - PAYMENT REMINDERS ====================

@api_router.get("/cron/reminders")
async def run_payment_reminders(x_cron_key: str = Header(None)):
    if x_cron_key != CRON_KEY:
        raise HTTPException(status_code=401, detail="Invalid cron key")
    
    today = get_jakarta_now().date()
    results = {"h_minus_3": 0, "due_today": 0, "h_plus_3": 0, "errors": []}
    
    try:
        unpaid = await db.installments.find({"status": "Unpaid"}, {"_id": 0}).to_list(10000)
        
        for inst in unpaid:
            try:
                due_date = datetime.strptime(inst["due_date"], "%Y-%m-%d").date()
                days_diff = (due_date - today).days
                
                # Get budget item and project info
                budget_item = await db.budget_items.find_one({"id": inst["budget_item_id"]}, {"_id": 0})
                if not budget_item:
                    continue
                
                project = await db.projects.find_one({"id": budget_item["project_id"]}, {"_id": 0})
                if not project:
                    continue
                
                item_name = budget_item["item_name"]
                emails = [project["bride_email"], project["groom_email"]]
                
                subject = ""
                message = ""
                
                if days_diff == 3:
                    subject = f"Reminder: Upcoming Payment for {item_name}"
                    message = f"Your payment for <strong>{item_name}</strong> is due in 3 days ({inst['due_date']})."
                    results["h_minus_3"] += 1
                elif days_diff == 0:
                    subject = f"Action Required: Payment Due Today for {item_name}"
                    message = f"Your payment for <strong>{item_name}</strong> is due today ({inst['due_date']})."
                    results["due_today"] += 1
                elif days_diff == -3:
                    subject = f"Urgent: Payment Overdue for {item_name}"
                    message = f"Your payment for <strong>{item_name}</strong> is 3 days overdue (was due {inst['due_date']})."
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
                                <p><strong>Amount:</strong> Rp {inst['amount']:,.0f}</p>
                                <p><strong>Description:</strong> {inst.get('description', '-')}</p>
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
                results["errors"].append(f"Error processing installment {inst['id']}: {str(e)}")
        
        # Log the cron run
        await log_system_event(
            "CRON_REMINDER",
            f"Payment reminders sent: H-3={results['h_minus_3']}, Due={results['due_today']}, H+3={results['h_plus_3']}",
            str(results)
        )
        
        return {"status": "success", "results": results}
        
    except Exception as e:
        await log_system_event("CRON_ERROR", f"Cron job failed: {str(e)}", "")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== PDF EXPORT ====================

@api_router.get("/projects/{project_id}/export-pdf")
async def export_project_pdf(project_id: str, user: dict = Depends(get_current_user)):
    project = await db.projects.find_one({"id": project_id}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    if user["role"] != "leader":
        if project["bride_email"] != user["email"] and project["groom_email"] != user["email"]:
            raise HTTPException(status_code=403, detail="Access denied")
    
    budget_items = await db.budget_items.find({"project_id": project_id}, {"_id": 0}).to_list(1000)
    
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
    elements.append(Paragraph(f"<b>Wedding of:</b> {project['bride_name']} & {project['groom_name']}", normal_style))
    elements.append(Paragraph(f"<b>Date:</b> {project['wedding_date']}", normal_style))
    elements.append(Paragraph(f"<b>Location:</b> {project['location']}", normal_style))
    elements.append(Paragraph(f"<b>Target Budget:</b> Rp {project['target_budget']:,.0f}", normal_style))
    elements.append(Spacer(1, 30))
    
    # Budget Table
    table_data = [['Item Name', 'Vendor', 'Estimated', 'Realization', 'Notes', 'Final Date']]
    
    for item in budget_items:
        # Calculate notes
        est = item.get('estimated_budget', 0)
        real = item.get('realization', 0)
        if real > est:
            note = 'Over Budget'
        elif real < est:
            note = 'Under Budget'
        else:
            note = 'Suitable'
        
        # Get last paid installment date
        last_paid = await db.installments.find_one(
            {"budget_item_id": item["id"], "status": "Paid"},
            {"_id": 0},
            sort=[("paid_at", -1)]
        )
        final_date = last_paid.get("paid_at", "-")[:10] if last_paid else "-"
        
        table_data.append([
            item.get('item_name', ''),
            item.get('vendor_name', '-'),
            f"Rp {est:,.0f}",
            f"Rp {real:,.0f}",
            note,
            final_date
        ])
    
    # Add totals row
    total_est = sum(item.get('estimated_budget', 0) for item in budget_items)
    total_real = sum(item.get('realization', 0) for item in budget_items)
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
    
    # Footer
    footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=colors.HexColor('#78716C'), alignment=TA_CENTER)
    elements.append(Paragraph(f"Generated on {get_jakarta_now().strftime('%Y-%m-%d %H:%M')} WIB", footer_style))
    elements.append(Paragraph("Knots Wedding Organizer & Planner", footer_style))
    
    doc.build(elements)
    buffer.seek(0)
    
    filename = f"knots_budget_{project['bride_name']}_{project['groom_name']}_{get_jakarta_now().strftime('%Y%m%d')}.pdf"
    
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

# ==================== LOGS (LEADER ONLY) ====================

@api_router.get("/logs/login", response_model=List[LoginLogResponse])
async def get_login_logs(user: dict = Depends(require_leader)):
    logs = await db.login_logs.find({}, {"_id": 0}).sort("timestamp", -1).to_list(500)
    return [LoginLogResponse(**log) for log in logs]

@api_router.get("/logs/system", response_model=List[SystemLogResponse])
async def get_system_logs(user: dict = Depends(require_leader)):
    logs = await db.system_logs.find({}, {"_id": 0}).sort("timestamp", -1).to_list(500)
    return [SystemLogResponse(**log) for log in logs]

# ==================== INVITATION PROJECTS ====================

@api_router.get("/invitations", response_model=List[InvitationProjectResponse])
async def get_invitation_projects(user: dict = Depends(get_current_user)):
    if user["role"] == "leader":
        # Leader sees all projects
        projects = await db.invitation_projects.find({}, {"_id": 0}).to_list(1000)
    else:
        # Client only sees their projects
        projects = await db.invitation_projects.find(
            {"client_email": user["email"]}, 
            {"_id": 0}
        ).to_list(1000)
    
    # Calculate totals for each project
    for project in projects:
        rsvps = await db.sangjit_rsvps.find({"invitation_id": project["id"]}, {"_id": 0}).to_list(10000)
        project["total_rsvp"] = len(rsvps)
        attending = 0
        for rsvp in rsvps:
            if rsvp["status"] == "Yes - 1 Person":
                attending += 1
            elif rsvp["status"] == "Yes - 2 People":
                attending += 2
        project["total_attending"] = attending
    
    return [InvitationProjectResponse(**p) for p in projects]

@api_router.get("/invitations/{invitation_id}", response_model=InvitationProjectResponse)
async def get_invitation_project(invitation_id: str, user: dict = Depends(get_current_user)):
    project = await db.invitation_projects.find_one({"id": invitation_id}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Invitation project not found")
    
    # Check access for clients
    if user["role"] != "leader" and project["client_email"] != user["email"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Calculate totals
    rsvps = await db.sangjit_rsvps.find({"invitation_id": project["id"]}, {"_id": 0}).to_list(10000)
    project["total_rsvp"] = len(rsvps)
    attending = 0
    for rsvp in rsvps:
        if rsvp["status"] == "Yes - 1 Person":
            attending += 1
        elif rsvp["status"] == "Yes - 2 People":
            attending += 2
    project["total_attending"] = attending
    
    return InvitationProjectResponse(**project)

@api_router.post("/invitations", response_model=InvitationProjectResponse)
async def create_invitation_project(data: InvitationProjectCreate, user: dict = Depends(require_leader)):
    project = {
        "id": str(uuid.uuid4()),
        "bride_groom_name": data.bride_groom_name,
        "client_email": data.client_email,
        "sangjit_date": data.sangjit_date,
        "sangjit_place": data.sangjit_place,
        "target_pax": data.target_pax,
        "status": data.status if data.status is not None else 0,
        "created_at": get_jakarta_now().isoformat()
    }
    await db.invitation_projects.insert_one(project)
    project["total_rsvp"] = 0
    project["total_attending"] = 0
    return InvitationProjectResponse(**project)

@api_router.put("/invitations/{invitation_id}", response_model=InvitationProjectResponse)
async def update_invitation_project(invitation_id: str, data: InvitationProjectCreate, user: dict = Depends(require_leader)):
    result = await db.invitation_projects.update_one(
        {"id": invitation_id},
        {"$set": {
            "bride_groom_name": data.bride_groom_name,
            "client_email": data.client_email,
            "sangjit_date": data.sangjit_date,
            "sangjit_place": data.sangjit_place,
            "target_pax": data.target_pax,
            "status": data.status if data.status is not None else 0
        }}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Invitation project not found")
    
    project = await db.invitation_projects.find_one({"id": invitation_id}, {"_id": 0})
    rsvps = await db.sangjit_rsvps.find({"invitation_id": invitation_id}, {"_id": 0}).to_list(10000)
    project["total_rsvp"] = len(rsvps)
    attending = sum(1 if r["status"] == "Yes - 1 Person" else 2 if r["status"] == "Yes - 2 People" else 0 for r in rsvps)
    project["total_attending"] = attending
    
    return InvitationProjectResponse(**project)

@api_router.delete("/invitations/{invitation_id}")
async def delete_invitation_project(invitation_id: str, user: dict = Depends(require_leader)):
    result = await db.invitation_projects.delete_one({"id": invitation_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Invitation project not found")
    # Delete related RSVPs
    await db.sangjit_rsvps.delete_many({"invitation_id": invitation_id})
    return {"message": "Invitation project deleted successfully"}

# ==================== SANGJIT RSVP ====================

@api_router.get("/invitations/{invitation_id}/rsvps", response_model=List[SangjitRsvpResponse])
async def get_sangjit_rsvps(invitation_id: str, user: dict = Depends(get_current_user)):
    # Check project access
    project = await db.invitation_projects.find_one({"id": invitation_id}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Invitation project not found")
    
    if user["role"] != "leader" and project["client_email"] != user["email"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    rsvps = await db.sangjit_rsvps.find({"invitation_id": invitation_id}, {"_id": 0}).sort("submitted_at", -1).to_list(10000)
    return [SangjitRsvpResponse(**r) for r in rsvps]

@api_router.get("/rsvps/all", response_model=List[SangjitRsvpResponse])
async def get_all_rsvps(user: dict = Depends(require_leader)):
    """Leader only - get all RSVPs across all projects"""
    rsvps = await db.sangjit_rsvps.find({}, {"_id": 0}).sort("submitted_at", -1).to_list(10000)
    return [SangjitRsvpResponse(**r) for r in rsvps]

@api_router.post("/invitations/{invitation_id}/rsvps", response_model=SangjitRsvpResponse)
async def create_sangjit_rsvp(invitation_id: str, data: SangjitRsvpCreate, user: dict = Depends(get_current_user)):
    # Check project access
    project = await db.invitation_projects.find_one({"id": invitation_id}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Invitation project not found")
    
    if user["role"] != "leader" and project["client_email"] != user["email"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Validate status
    valid_statuses = ["No Attendance", "Yes - 1 Person", "Yes - 2 People"]
    if data.status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
    
    rsvp = {
        "id": str(uuid.uuid4()),
        "invitation_id": invitation_id,
        "guest_name": data.guest_name,
        "status": data.status,
        "no_table": data.no_table,
        "description": data.description or "",
        "submitted_at": get_jakarta_now().isoformat(),
        "modify_by": user["email"],
        "modify_date": get_jakarta_now().isoformat()
    }
    await db.sangjit_rsvps.insert_one(rsvp)
    return SangjitRsvpResponse(**rsvp)

@api_router.put("/rsvps/{rsvp_id}", response_model=SangjitRsvpResponse)
async def update_sangjit_rsvp(rsvp_id: str, data: SangjitRsvpUpdate, user: dict = Depends(get_current_user)):
    rsvp = await db.sangjit_rsvps.find_one({"id": rsvp_id}, {"_id": 0})
    if not rsvp:
        raise HTTPException(status_code=404, detail="RSVP not found")
    
    # Check project access
    project = await db.invitation_projects.find_one({"id": rsvp["invitation_id"]}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Invitation project not found")
    
    if user["role"] != "leader" and project["client_email"] != user["email"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Validate status if provided
    if data.status:
        valid_statuses = ["No Attendance", "Yes - 1 Person", "Yes - 2 People"]
        if data.status not in valid_statuses:
            raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
    
    # Build update dict
    update_data = {
        "modify_by": user["email"],
        "modify_date": get_jakarta_now().isoformat()
    }
    if data.guest_name is not None:
        update_data["guest_name"] = data.guest_name
    if data.status is not None:
        update_data["status"] = data.status
    if data.no_table is not None:
        update_data["no_table"] = data.no_table
    if data.description is not None:
        update_data["description"] = data.description
    
    await db.sangjit_rsvps.update_one({"id": rsvp_id}, {"$set": update_data})
    
    rsvp = await db.sangjit_rsvps.find_one({"id": rsvp_id}, {"_id": 0})
    return SangjitRsvpResponse(**rsvp)

@api_router.delete("/rsvps/{rsvp_id}")
async def delete_sangjit_rsvp(rsvp_id: str, user: dict = Depends(get_current_user)):
    rsvp = await db.sangjit_rsvps.find_one({"id": rsvp_id}, {"_id": 0})
    if not rsvp:
        raise HTTPException(status_code=404, detail="RSVP not found")
    
    # Check project access
    project = await db.invitation_projects.find_one({"id": rsvp["invitation_id"]}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Invitation project not found")
    
    if user["role"] != "leader" and project["client_email"] != user["email"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    await db.sangjit_rsvps.delete_one({"id": rsvp_id})
    return {"message": "RSVP deleted successfully"}

# ==================== INIT DEFAULT LEADER ====================

@app.on_event("startup")
async def init_default_leader():
    """Create default leader account if not exists"""
    existing = await db.users.find_one({"role": "leader"})
    if not existing:
        leader = {
            "id": str(uuid.uuid4()),
            "email": "admin@knots.com",
            "full_name": "Admin Leader",
            "password_hash": hash_password("admin123"),
            "role": "leader",
            "created_at": get_jakarta_now().isoformat()
        }
        await db.users.insert_one(leader)
        logger.info("Default leader account created: admin@knots.com / admin123")
    
    # Create default test client account
    test_client = await db.users.find_one({"email": "client@knots.com"})
    if not test_client:
        client_user = {
            "id": str(uuid.uuid4()),
            "email": "client@knots.com",
            "full_name": "Test Client",
            "password_hash": hash_password("client123"),
            "role": "client",
            "created_at": get_jakarta_now().isoformat()
        }
        await db.users.insert_one(client_user)
        logger.info("Default test client account created: client@knots.com / client123")
    
    # Create default categories and subcategories if not exists
    cat_count = await db.categories.count_documents({})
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
        for cat_name, subcategories in default_data.items():
            cat_id = str(uuid.uuid4())
            cat = {
                "id": cat_id,
                "name": cat_name,
                "description": f"{cat_name} related items",
                "created_at": get_jakarta_now().isoformat()
            }
            await db.categories.insert_one(cat)
            for sub_name in subcategories:
                sub = {
                    "id": str(uuid.uuid4()),
                    "category_id": cat_id,
                    "name": sub_name,
                    "description": "",
                    "created_at": get_jakarta_now().isoformat()
                }
                await db.subcategories.insert_one(sub)
        logger.info("Default categories and subcategories created")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
