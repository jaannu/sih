"""
Authentication and authorization module
OAuth 2.0 + ABHA (Ayushman Bharat Health Account) integration
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Union
import jwt
import httpx
from passlib.context import CryptContext
from fastapi import HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer
from loguru import logger
import hashlib
import secrets
from pydantic import BaseModel

from .config import Settings


class TokenData(BaseModel):
    """Token data model"""
    username: Optional[str] = None
    scopes: list[str] = []


class User(BaseModel):
    """User model"""
    username: str
    email: Optional[str] = None
    full_name: Optional[str] = None
    abha_id: Optional[str] = None
    is_active: bool = True
    scopes: list[str] = []


class UserInDB(User):
    """User model with hashed password"""
    hashed_password: str


class AuthManager:
    """Authentication and authorization manager"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        self.oauth2_scheme = OAuth2PasswordBearer(
            tokenUrl="/auth/token",
            scopes={
                "read": "Read access to terminology data",
                "write": "Write access to upload FHIR bundles", 
                "admin": "Administrative access",
                "ai": "Access to AI features"
            }
        )
        
        # In production, this should be stored in a secure database
        self.fake_users_db = {
            "demo_user": UserInDB(
                username="demo_user",
                email="demo@example.com",
                full_name="Demo User",
                hashed_password=self.get_password_hash("demo123"),
                abha_id="12-3456-7890-1234",
                is_active=True,
                scopes=["read", "write", "ai"]
            ),
            "admin": UserInDB(
                username="admin",
                email="admin@example.com", 
                full_name="System Administrator",
                hashed_password=self.get_password_hash("admin123"),
                is_active=True,
                scopes=["read", "write", "admin", "ai"]
            )
        }
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        return self.pwd_context.verify(plain_password, hashed_password)
    
    def get_password_hash(self, password: str) -> str:
        """Generate password hash"""
        return self.pwd_context.hash(password)
    
    def get_user(self, username: str) -> Optional[UserInDB]:
        """Get user by username"""
        return self.fake_users_db.get(username)
    
    def authenticate_user(self, username: str, password: str) -> Optional[UserInDB]:
        """Authenticate user credentials"""
        user = self.get_user(username)
        if not user:
            return None
        if not self.verify_password(password, user.hashed_password):
            return None
        return user
    
    async def authenticate_with_abha(self, abha_id: str, otp: str) -> Optional[Dict[str, Any]]:
        """Authenticate with ABHA (Ayushman Bharat Health Account)"""
        try:
            if not self.settings.abha_client_id or not self.settings.abha_client_secret:
                logger.warning("ABHA credentials not configured, using mock authentication")
                return {
                    "abha_id": abha_id,
                    "full_name": "Mock ABHA User",
                    "mobile": "+91-XXXX-XXXX",
                    "verified": True
                }
            
            # Real ABHA authentication would happen here
            async with httpx.AsyncClient() as client:
                auth_data = {
                    "clientId": self.settings.abha_client_id,
                    "clientSecret": self.settings.abha_client_secret,
                    "abhaId": abha_id,
                    "otp": otp
                }
                
                response = await client.post(
                    f"{self.settings.abha_api_url}/api/v1/auth/verify",
                    json=auth_data,
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"ABHA authentication failed: {response.status_code}")
                    return None
                    
        except Exception as e:
            logger.error(f"ABHA authentication error: {e}")
            return None
    
    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """Create JWT access token"""
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                minutes=self.settings.access_token_expire_minutes
            )
        
        to_encode.update({
            "exp": expire,
            "iat": datetime.utcnow(),
            "iss": "namaste-tm2-service",
            "jti": secrets.token_urlsafe(16)  # JWT ID for revocation
        })
        
        return jwt.encode(
            to_encode,
            self.settings.secret_key,
            algorithm=self.settings.algorithm
        )
    
    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify JWT token"""
        try:
            payload = jwt.decode(
                token,
                self.settings.secret_key,
                algorithms=[self.settings.algorithm],
                issuer="namaste-tm2-service"
            )
            
            username: str = payload.get("sub")
            if username is None:
                return None
            
            # Check if token is expired (handled by jwt.decode)
            # Check if user still exists and is active
            user = self.get_user(username)
            if not user or not user.is_active:
                return None
            
            return payload
            
        except jwt.ExpiredSignatureError:
            logger.warning("Token has expired")
            return None
        except jwt.JWTError as e:
            logger.warning(f"Token validation failed: {e}")
            return None
    
    async def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """Authenticate user and return token data"""
        user = self.authenticate_user(username, password)
        if not user:
            return None
        
        access_token_expires = timedelta(minutes=self.settings.access_token_expire_minutes)
        
        token_data = {
            "sub": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "abha_id": user.abha_id,
            "scopes": user.scopes
        }
        
        access_token = self.create_access_token(
            data=token_data,
            expires_delta=access_token_expires
        )
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": self.settings.access_token_expire_minutes * 60,
            "scope": " ".join(user.scopes),
            "user": {
                "username": user.username,
                "email": user.email,
                "full_name": user.full_name,
                "abha_id": user.abha_id
            }
        }
    
    def has_scope(self, user_scopes: list[str], required_scope: str) -> bool:
        """Check if user has required scope"""
        return required_scope in user_scopes or "admin" in user_scopes


# FastAPI dependencies
def get_auth_manager() -> AuthManager:
    """Get authentication manager instance"""
    from .config import get_settings
    return AuthManager(get_settings())


async def get_current_user(
    token: str = Depends(OAuth2PasswordBearer(tokenUrl="/auth/token")),
    auth_manager: AuthManager = Depends(get_auth_manager)
) -> Dict[str, Any]:
    """Get current authenticated user"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = auth_manager.verify_token(token)
        if payload is None:
            raise credentials_exception
        return payload
    except Exception:
        raise credentials_exception


async def get_current_active_user(
    current_user: Dict[str, Any] = Depends(get_current_user),
    auth_manager: AuthManager = Depends(get_auth_manager)
) -> User:
    """Get current active user"""
    username = current_user.get("sub")
    user = auth_manager.get_user(username)
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    
    return User(
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        abha_id=user.abha_id,
        is_active=user.is_active,
        scopes=user.scopes
    )


def require_scope(required_scope: str):
    """Decorator to require specific scope"""
    def scope_checker(
        current_user: Dict[str, Any] = Depends(get_current_user),
        auth_manager: AuthManager = Depends(get_auth_manager)
    ):
        user_scopes = current_user.get("scopes", [])
        if not auth_manager.has_scope(user_scopes, required_scope):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required scope: {required_scope}"
            )
        return current_user
    
    return scope_checker


# Rate limiting helper
class RateLimiter:
    """Simple rate limiter implementation"""
    
    def __init__(self, max_requests: int = 100, window_minutes: int = 1):
        self.max_requests = max_requests
        self.window_minutes = window_minutes
        self.requests: Dict[str, list] = {}
    
    def is_allowed(self, client_id: str) -> bool:
        """Check if request is within rate limit"""
        now = datetime.utcnow()
        window_start = now - timedelta(minutes=self.window_minutes)
        
        if client_id not in self.requests:
            self.requests[client_id] = []
        
        # Remove old requests outside window
        self.requests[client_id] = [
            req_time for req_time in self.requests[client_id]
            if req_time > window_start
        ]
        
        # Check if within limit
        if len(self.requests[client_id]) >= self.max_requests:
            return False
        
        # Add current request
        self.requests[client_id].append(now)
        return True
