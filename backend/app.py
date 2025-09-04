from fastapi.openapi.models import HTTPBearer as HTTPBearerModel
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import logging
import jwt
import hashlib
from sqlalchemy import create_engine, Column, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

# Configuring login
logging.basicConfig(
    filename='app.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# FastAPI app
app = FastAPI(
    openapi_extra={
        "components": {
            "securitySchemes": {
                "BearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "JWT"
                }
            }
        },
        "security": [{"BearerAuth": []}]
    }
)

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# JWT settings
SECRET_KEY = "f91fcb26eace46cafcfff68146df78ad" 
ALGORITHM = "HS256"

# SQLite database setup
DATABASE_URL = "sqlite:///users.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
Base = declarative_base()

# User model for database
class UserDB(Base):
    __tablename__ = "users"
    username = Column(String, primary_key=True, index=True)
    hashed_password = Column(String, nullable=False)

# Create the database tables
Base.metadata.create_all(bind=engine)

# Create a session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Pydantic model for request validation
class User(BaseModel):
    username: str
    password: str

@app.post("/register")
async def register(user: User, db: Session = Depends(get_db)):
    # Check if user already exists
    existing_user = db.query(UserDB).filter(UserDB.username == user.username).first()
    if existing_user:
        logging.error(f"Registration attempt for existing user: {user.username}")
        raise HTTPException(status_code=400, detail="User already exists")
    
    # Hash password and create new user
    hashed_password = hashlib.sha256(user.password.encode()).hexdigest()
    new_user = UserDB(username=user.username, hashed_password=hashed_password)
    db.add(new_user)
    db.commit()
    logging.info(f"User registered: {user.username}")
    return {"message": "User registered successfully"}

@app.post("/login")
async def login(user: User, db: Session = Depends(get_db)):
    # Verify user credentials
    db_user = db.query(UserDB).filter(UserDB.username == user.username).first()
    hashed_password = hashlib.sha256(user.password.encode()).hexdigest()
    if not db_user or db_user.hashed_password != hashed_password:
        logging.error(f"Failed login attempt for user: {user.username}")
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Generate JWT token
    token = jwt.encode({"sub": user.username}, SECRET_KEY, algorithm=ALGORITHM)
    logging.info(f"User logged in: {user.username}")
    return {"token": token}

security = HTTPBearer()

@app.get("/protected", dependencies=[Depends(security)])
async def protected(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise ValueError("Invalid payload")
        logging.info(f"Protected route accessed by: {username}")
        return {"message": f"Welcome, {username}! This is a protected route."}
    except jwt.PyJWTError as e:
        logging.error(f"Token validation failed: {str(e)}")
        raise HTTPException(status_code=401, detail="Invalid token")