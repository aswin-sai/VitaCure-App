from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timedelta
import bcrypt
import jwt
from bson import ObjectId

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'vitacure_secret_key_change_in_production')
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_HOURS = 24

# Security
security = HTTPBearer()

# Create the main app
app = FastAPI(title="VitaCure API")
api_router = APIRouter(prefix="/api")

# ============== Models ==============

class UserRegister(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    phone: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    phone: Optional[str] = None
    created_at: datetime

class AuthResponse(BaseModel):
    user: UserResponse
    token: str

class ServiceCategory(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: str
    icon: str
    price_range: str
    image: Optional[str] = None  # base64

class Caregiver(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    photo: Optional[str] = None  # base64
    qualification: str
    specializations: List[str]
    experience_years: int
    languages: List[str]
    rating: float = 0.0
    total_reviews: int = 0
    bio: Optional[str] = None
    hourly_rate: float
    available: bool = True

class HospitalPartner(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    cover_image: Optional[str] = None  # base64
    specialties: List[str]
    description: str
    phone: str
    address: str
    website: Optional[str] = None
    rating: float = 0.0

class BookingCreate(BaseModel):
    service_category: str
    patient_name: str
    patient_age: int
    patient_gender: str
    condition: str
    service_date: str
    service_time: str
    duration_hours: int
    sessions: int
    address: str
    prescriptions: Optional[List[str]] = []  # base64 images
    special_requirements: Optional[str] = None
    emergency_contact: str
    total_price: float

class Booking(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    service_category: str
    patient_name: str
    patient_age: int
    patient_gender: str
    condition: str
    service_date: str
    service_time: str
    duration_hours: int
    sessions: int
    address: str
    prescriptions: Optional[List[str]] = []
    special_requirements: Optional[str] = None
    emergency_contact: str
    total_price: float
    status: str = "pending"  # pending, confirmed, completed, cancelled
    payment_status: str = "pending"  # pending, paid, failed
    reference_number: str = Field(default_factory=lambda: f"VC{uuid.uuid4().hex[:8].upper()}")
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Review(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    caregiver_id: str
    rating: int  # 1-5
    comment: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

# ============== Helper Functions ==============

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_id: str) -> str:
    expiration = datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS)
    return jwt.encode(
        {"user_id": user_id, "exp": expiration},
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("user_id")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        user = await db.users.find_one({"id": user_id})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# ============== Routes ==============

@api_router.post("/auth/register", response_model=AuthResponse)
async def register(user_data: UserRegister):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_id = str(uuid.uuid4())
    user = {
        "id": user_id,
        "email": user_data.email,
        "password": hash_password(user_data.password),
        "full_name": user_data.full_name,
        "phone": user_data.phone,
        "created_at": datetime.utcnow()
    }
    
    await db.users.insert_one(user)
    
    # Generate token
    token = create_token(user_id)
    
    return {
        "user": UserResponse(
            id=user_id,
            email=user["email"],
            full_name=user["full_name"],
            phone=user["phone"],
            created_at=user["created_at"]
        ),
        "token": token
    }

@api_router.post("/auth/login", response_model=AuthResponse)
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email})
    if not user or not verify_password(credentials.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    token = create_token(user["id"])
    
    return {
        "user": UserResponse(
            id=user["id"],
            email=user["email"],
            full_name=user["full_name"],
            phone=user.get("phone"),
            created_at=user["created_at"]
        ),
        "token": token
    }

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user = Depends(get_current_user)):
    return UserResponse(
        id=current_user["id"],
        email=current_user["email"],
        full_name=current_user["full_name"],
        phone=current_user.get("phone"),
        created_at=current_user["created_at"]
    )

@api_router.get("/services", response_model=List[ServiceCategory])
async def get_services():
    services = await db.service_categories.find().to_list(100)
    if not services:
        # Initialize default services
        default_services = [
            {
                "id": str(uuid.uuid4()),
                "name": "Basic Caretaking",
                "description": "Comprehensive daily care including elderly care, medication management, and personal assistance",
                "icon": "medical",
                "price_range": "₹500-800/hour",
                "image": None
            },
            {
                "id": str(uuid.uuid4()),
                "name": "Post-Operative Care",
                "description": "Specialized care for recovery after surgery with medical monitoring",
                "icon": "heart",
                "price_range": "₹800-1200/hour",
                "image": None
            },
            {
                "id": str(uuid.uuid4()),
                "name": "Physiotherapy",
                "description": "Professional physiotherapy sessions for rehabilitation and pain management",
                "icon": "fitness",
                "price_range": "₹600-1000/session",
                "image": None
            }
        ]
        await db.service_categories.insert_many(default_services)
        services = default_services
    
    return [ServiceCategory(**service) for service in services]

@api_router.get("/caregivers", response_model=List[Caregiver])
async def get_caregivers():
    caregivers = await db.caregivers.find().to_list(100)
    if not caregivers:
        # Initialize sample caregivers
        default_caregivers = [
            {
                "id": str(uuid.uuid4()),
                "name": "Dr. Priya Sharma",
                "photo": None,
                "qualification": "RN, BSc Nursing",
                "specializations": ["Elderly Care", "Post-Operative"],
                "experience_years": 8,
                "languages": ["English", "Hindi", "Tamil"],
                "rating": 4.8,
                "total_reviews": 127,
                "bio": "Experienced nurse with passion for patient care",
                "hourly_rate": 750.0,
                "available": True
            },
            {
                "id": str(uuid.uuid4()),
                "name": "Rajesh Kumar",
                "photo": None,
                "qualification": "Certified Physiotherapist",
                "specializations": ["Physiotherapy", "Rehabilitation"],
                "experience_years": 5,
                "languages": ["English", "Hindi"],
                "rating": 4.6,
                "total_reviews": 89,
                "bio": "Dedicated to helping patients recover mobility",
                "hourly_rate": 800.0,
                "available": True
            }
        ]
        await db.caregivers.insert_many(default_caregivers)
        caregivers = default_caregivers
    
    return [Caregiver(**caregiver) for caregiver in caregivers]

@api_router.get("/hospitals", response_model=List[HospitalPartner])
async def get_hospitals():
    hospitals = await db.hospital_partners.find().to_list(100)
    if not hospitals:
        # Initialize sample hospitals
        default_hospitals = [
            {
                "id": str(uuid.uuid4()),
                "name": "Apollo Healthcare Center",
                "cover_image": None,
                "specialties": ["Cardiology", "Orthopedics", "Neurology"],
                "description": "Premier multi-specialty hospital with 24/7 emergency care",
                "phone": "+91-9876543210",
                "address": "123 Health Street, Mumbai",
                "website": "https://apollo.com",
                "rating": 4.7
            },
            {
                "id": str(uuid.uuid4()),
                "name": "Fortis Medical Institute",
                "cover_image": None,
                "specialties": ["General Surgery", "Pediatrics", "Maternity"],
                "description": "Trusted healthcare provider with experienced specialists",
                "phone": "+91-9876543211",
                "address": "456 Medical Road, Delhi",
                "website": "https://fortis.com",
                "rating": 4.5
            }
        ]
        await db.hospital_partners.insert_many(default_hospitals)
        hospitals = default_hospitals
    
    return [HospitalPartner(**hospital) for hospital in hospitals]

@api_router.post("/bookings", response_model=Booking)
async def create_booking(booking_data: BookingCreate, current_user = Depends(get_current_user)):
    booking_dict = booking_data.dict()
    booking_dict["user_id"] = current_user["id"]
    booking_dict["id"] = str(uuid.uuid4())
    booking_dict["status"] = "pending"
    booking_dict["payment_status"] = "pending"
    booking_dict["reference_number"] = f"VC{uuid.uuid4().hex[:8].upper()}"
    booking_dict["created_at"] = datetime.utcnow()
    
    await db.bookings.insert_one(booking_dict)
    
    return Booking(**booking_dict)

@api_router.get("/bookings", response_model=List[Booking])
async def get_bookings(current_user = Depends(get_current_user)):
    bookings = await db.bookings.find({"user_id": current_user["id"]}).sort("created_at", -1).to_list(100)
    return [Booking(**booking) for booking in bookings]

@api_router.get("/bookings/{booking_id}", response_model=Booking)
async def get_booking(booking_id: str, current_user = Depends(get_current_user)):
    booking = await db.bookings.find_one({"id": booking_id, "user_id": current_user["id"]})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    return Booking(**booking)

@api_router.post("/bookings/{booking_id}/payment")
async def process_payment(booking_id: str, current_user = Depends(get_current_user)):
    booking = await db.bookings.find_one({"id": booking_id, "user_id": current_user["id"]})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Mock payment success
    await db.bookings.update_one(
        {"id": booking_id},
        {"$set": {"payment_status": "paid", "status": "confirmed"}}
    )
    
    return {"success": True, "message": "Payment processed successfully"}

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
