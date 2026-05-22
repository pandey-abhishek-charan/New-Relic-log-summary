"""
FastAPI Backend for User Registration Portal.
Handles user registration with silent error logging to New Relic.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
import logging
import os
from dotenv import load_dotenv
import requests
import traceback
from typing import Optional
import time
import sqlite3

from app.database import initialize_database, register_user


# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="User Registration Portal", version="1.0.0")

# CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# New Relic configuration
NEW_RELIC_LICENSE_KEY = os.getenv("NEW_RELIC_LICENSE_KEY")
NEW_RELIC_LOG_API_ENDPOINT = "https://log-api.newrelic.com/log/v1"

# Print API key info on startup (first 20 chars only for security)
if NEW_RELIC_LICENSE_KEY:
    key_preview = NEW_RELIC_LICENSE_KEY[:20] + "..." if len(NEW_RELIC_LICENSE_KEY) > 20 else "***"
    logger.info(f"📌 New Relic API Key loaded (preview: {key_preview})")
else:
    logger.error(f"❌ NEW_RELIC_LICENSE_KEY is MISSING from .env file!")


# Pydantic models
class UserRegistration(BaseModel):
    """Request model for user registration."""
    name: str
    email: EmailStr


class GenericResponse(BaseModel):
    """Generic response model for all endpoints."""
    success: bool
    message: str


# New Relic logging utilities
def send_to_new_relic(
    message: str,
    log_level: str = "INFO",
    error_details: Optional[dict] = None,
    log_type: str = "event"
) -> bool:
    """
    Send logs to New Relic Log API with different log types.
    
    Args:
        message: Log message
        log_level: Log level (INFO, ERROR, CRITICAL, WARNING, DEBUG)
        error_details: Optional dictionary with additional error information
        log_type: Type of log (event, registration, error, system, security)
        
    Returns:
        True if successful (status 202), False otherwise
    """
    
    try:
        if not NEW_RELIC_LICENSE_KEY:
            logger.warning("⚠️ NEW_RELIC_LICENSE_KEY is not set in environment!")
            return False
        
        logger.debug(f"🚀 Attempting to send to New Relic: [{log_type}] {log_level} - {message[:50]}...")
            
        headers = {
            "Api-Key": NEW_RELIC_LICENSE_KEY,
            "Content-Type": "application/json"
        }
        
        log_payload = {
            "common": {
                "attributes": {
                    "service": "abhishek-log-agent",
                    "environment": "development",
                    "log_type": log_type,
                    "app_version": "1.0.0"
                }
            },
            "logs": [
                {
                    "timestamp": int(time.time() * 1000),
                    "message": message,
                    "level": log_level,
                    "log_type": log_type,
                    **(error_details or {})
                }
            ]
        }
        
        response = requests.post(
            NEW_RELIC_LOG_API_ENDPOINT,
            json=log_payload,
            headers=headers,
            timeout=5
        )
        
        if response.status_code == 202:
            logger.info(f"✅ New Relic: Accepted (202) - {log_level}")
            return True
        elif response.status_code == 403:
            logger.error(f"❌ New Relic 403 Forbidden - API Key Invalid or Unauthorized!")
            logger.error(f"   Response: {response.text}")
            logger.error(f"   Endpoint: {NEW_RELIC_LOG_API_ENDPOINT}")
            logger.error(f"   Header used: Api-Key")
            logger.error(f"   Suggestion: Check that you have a valid Logs API key (not License key) in .env")
            return False
        else:
            logger.warning(f"⚠️ New Relic returned: {response.status_code}")
            logger.warning(f"   Response: {response.text[:200]}")
            logger.warning(f"   Headers sent: {dict(headers)}")
            return False
            
    except requests.exceptions.ConnectionError as e:
        logger.warning(f"⚠️ New Relic Connection Error: {str(e)[:80]}")
        return False
    except requests.exceptions.Timeout as e:
        logger.warning(f"⚠️ New Relic Timeout: {str(e)[:80]}")
        return False
    except Exception as e:
        logger.warning(f"⚠️ New Relic Error: {type(e).__name__}: {str(e)[:80]}")
        return False


# API Endpoints
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/test-new-relic")
async def test_new_relic():
    """Test New Relic connection and API key validity."""
    logger.info("🔧 Testing New Relic connection...")
    
    if not NEW_RELIC_LICENSE_KEY:
        return GenericResponse(
            success=False,
            message="❌ NEW_RELIC_LICENSE_KEY not found in .env file"
        )
    
    test_payload = {
        "common": {
            "attributes": {
                "service": "abhishek-log-agent",
                "environment": "development",
                "log_type": "test",
                "app_version": "1.0.0"
            }
        },
        "logs": [
            {
                "timestamp": int(time.time() * 1000),
                "message": "Test log from EmployeePortal - If you see this in New Relic, API key is valid!",
                "level": "INFO",
                "log_type": "test"
            }
        ]
    }
    
    headers = {
        "Api-Key": NEW_RELIC_LICENSE_KEY,
        "Content-Type": "application/json"
    }
    
    try:
        response = requests.post(
            NEW_RELIC_LOG_API_ENDPOINT,
            json=test_payload,
            headers=headers,
            timeout=5
        )
        
        if response.status_code == 202:
            logger.info("✅ New Relic API key is VALID and working!")
            return GenericResponse(
                success=True,
                message="✅ New Relic connection successful! Logs API is working."
            )
        elif response.status_code == 403:
            logger.error("❌ New Relic returned 403 - API Key is INVALID or Unauthorized")
            error_msg = f"❌ API Key Error: {response.text[:100]}"
            logger.error(error_msg)
            return GenericResponse(
                success=False,
                message=f"API Key rejected (403). Get a valid Logs API key from New Relic"
            )
        else:
            logger.error(f"❌ New Relic returned: {response.status_code}")
            return GenericResponse(
                success=False,
                message=f"New Relic returned status {response.status_code}: {response.text[:100]}"
            )
    except Exception as e:
        logger.error(f"❌ Connection error: {str(e)}")
        return GenericResponse(
            success=False,
            message=f"Connection error: {str(e)}"
        )


@app.post("/register", response_model=GenericResponse)
async def register_user_endpoint(user_data: UserRegistration):
    """
    Register a new user in the system.
    Logs all events to New Relic with different log types.
    """
    try:
        logger.info(f"📤 Registration request received: name={user_data.name}, email={user_data.email}")
        
        result = register_user(user_data.name, user_data.email)
        logger.info(f"✅ Registration completed: {user_data.email} (ID: {result.get('id')})")
        
        # Send successful registration log to New Relic
        success_payload = {
            "event_type": "user_registered",
            "email": user_data.email,
            "user_id": result.get('id'),
            "name": user_data.name,
            "status": "success"
        }
        
        send_to_new_relic(
            message=f"User registration successful: {user_data.email}",
            log_level="INFO",
            error_details=success_payload,
            log_type="registration"
        )
        
        return GenericResponse(
            success=True,
            message="Registration successful"
        )
        
    except (ValueError, sqlite3.IntegrityError) as e:
        # Duplicate email - log to New Relic as ERROR
        logger.warning(f"⚠️ Duplicate email attempt: {user_data.email}")
        
        error_payload = {
            "event_type": "registration_attempt",
            "email": user_data.email,
            "status": "duplicate",
            "error_reason": "UNIQUE constraint failed"
        }
        
        send_to_new_relic(
            message=f"Duplicate email registration attempt: {user_data.email}",
            log_level="ERROR",
            error_details=error_payload,
            log_type="registration"
        )
        
        logger.debug(f"Duplicate email: {user_data.email}")
        
        # Return generic response to frontend
        return GenericResponse(
            success=False,
            message="An error occurred during submission. Please try again later."
        )
        
    except Exception as e:
        # Any other error - log as ERROR
        logger.error(f"❌ Registration error: {type(e).__name__}: {str(e)}")
        
        error_payload = {
            "event_type": "registration_error",
            "email": user_data.email,
            "exception": type(e).__name__,
            "error_message": str(e)[:100]
        }
        
        send_to_new_relic(
            message=f"Registration process error: {type(e).__name__}",
            log_level="ERROR",
            error_details=error_payload,
            log_type="registration"
        )
        
        logger.error(f"Registration error: {str(e)}")
        
        # Return generic response to frontend
        return GenericResponse(
            success=False,
            message="An error occurred during submission. Please try again later."
        )


@app.get("/send-test-logs")
async def send_test_logs():
    """
    Send different types of test logs to New Relic for demonstration.
    Tests all log types: info, warning, error, critical, security.
    """
    try:
        logger.info("📤 Sending different types of test logs to New Relic...")
        
        # Test 1: Info Log
        send_to_new_relic(
            message="Test INFO log - User activity tracking",
            log_level="INFO",
            log_type="event",
            error_details={"test_type": "info", "timestamp": int(time.time())}
        )
        
        # Test 2: Warning Log
        send_to_new_relic(
            message="Test WARNING log - Performance threshold exceeded",
            log_level="WARNING",
            log_type="event",
            error_details={"test_type": "warning", "metric": "cpu_usage", "value": 85}
        )
        
        # Test 3: Error Log
        send_to_new_relic(
            message="Test ERROR log - Database connection failed",
            log_level="ERROR",
            log_type="error",
            error_details={"test_type": "error", "component": "database", "retry_count": 3}
        )
        
        # Test 4: Critical Log
        send_to_new_relic(
            message="Test CRITICAL log - System outage detected",
            log_level="CRITICAL",
            log_type="system",
            error_details={"test_type": "critical", "service": "api", "status": "offline"}
        )
        
        # Test 5: Security Log
        send_to_new_relic(
            message="Test SECURITY log - Unauthorized access attempt",
            log_level="ERROR",
            log_type="security",
            error_details={"test_type": "security", "attempt_type": "brute_force", "ip": "192.168.1.1"}
        )
        
        logger.info("✅ All test logs sent to New Relic")
        
        return GenericResponse(
            success=True,
            message="✅ Test logs sent! Check New Relic Logs dashboard with filter: service:abhishek-log-agent"
        )
        
    except Exception as e:
        logger.error(f"❌ Error sending test logs: {str(e)}")
        return GenericResponse(
            success=False,
            message=f"Failed to send test logs: {str(e)}"
        )


@app.on_event("startup")
async def startup_event():
    """Initialize database on application startup."""
    try:
        initialize_database()
        logger.info("System initialized")
    except Exception as e:
        logger.error(f"Initialization error: {e}")
        raise


# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
