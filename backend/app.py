from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import logging
import jwt
from passlib.context import CryptContext
from sqlalchemy import create_engine, Column, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(
    filename='app.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(
    title="To-Do App API",
    description="A simple API for user authentication",
    version="1.0.0",
    openapi_url="/openapi.json",
    docs_url="/docs",
)

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security settings
SECRET_KEY = "f91fcb26eace46cafcfff68146df78ad"  # Should be in env var in production
ALGORITHM = "HS256"
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# SQLite database setup
DATABASE_URL = "sqlite:///users.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
Base = declarative_base()

# User model
class UserDB(Base):
    __tablename__ = "users"
    username = Column(String, primary_key=True, index=True)
    hashed_password = Column(String, nullable=False)

# Create tables
Base.metadata.create_all(bind=engine)

# Session management
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Pydantic model for request validation
class User(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)

# Register endpoint
@app.post("/register")
async def register(user: User, db: Session = Depends(get_db)):
    try:
        existing_user = db.query(UserDB).filter(UserDB.username == user.username).first()
        if existing_user:
            logger.error(f"Registration attempt for existing user: {user.username}")
            raise HTTPException(status_code=400, detail="User already exists")
        
        hashed_password = pwd_context.hash(user.password)
        new_user = UserDB(username=user.username, hashed_password=hashed_password)
        db.add(new_user)
        db.commit()
        logger.info(f"User registered: {user.username}")
        return {"message": "User registered successfully"}
    except HTTPException as http_err:
        raise http_err
    except Exception as e:
        logger.error(f"Registration error for {user.username}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Login endpoint
@app.post("/login")
async def login(user: User, db: Session = Depends(get_db)):
    try:
        db_user = db.query(UserDB).filter(UserDB.username == user.username).first()
        if not db_user:
            logger.error(f"Failed login attempt for non-existent user: {user.username}")
            raise HTTPException(status_code=401, detail="Invalid credentials")
        if not pwd_context.verify(user.password, db_user.hashed_password):
            logger.error(f"Failed login attempt for user: {user.username} - wrong password")
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        expire = datetime.utcnow() + timedelta(hours=24)
        token = jwt.encode({"sub": user.username, "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)
        logger.info(f"User logged in: {user.username}")
        return {"token": token}
    except HTTPException as http_err:
        raise http_err
    except Exception as e:
        logger.error(f"Unexpected login error for {user.username}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Protected endpoint
@app.get("/protected")
async def protected(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise ValueError("Invalid payload")
        logger.info(f"Protected route accessed by: {username}")
        return {"message": f"Welcome, {username}! This is a protected route."}
    except jwt.PyJWTError as e:
        logger.error(f"Token validation failed: {str(e)}")
        raise HTTPException(status_code=401, detail="Invalid token")
    except Exception as e:
        logger.error(f"Protected route error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")