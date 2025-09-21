"""
NAMASTE + ICD-11 TM2 Terminology Service
Main FastAPI application entry point
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from contextlib import asynccontextmanager
import uvicorn
from loguru import logger
from typing import List, Optional, Dict, Any
import os

from .config import Settings, get_settings
from .auth import AuthManager, get_current_user
from .fhir_utils import FHIRGenerator, FHIRBundle
from .namaste_ingest import NAMASTEProcessor
from .icd11_sync import ICD11Synchronizer
from .audit import AuditLogger

# Initialize settings
settings = get_settings()

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    # Startup
    logger.info("🚀 Starting NAMASTE + ICD-11 TM2 Terminology Service")
    
    # Initialize components
    app.state.auth_manager = AuthManager(settings)
    app.state.fhir_generator = FHIRGenerator(settings)
    app.state.namaste_processor = NAMASTEProcessor(settings)
    app.state.icd11_sync = ICD11Synchronizer(settings)
    app.state.audit_logger = AuditLogger(settings)
    
    # Sync ICD-11 data on startup
    try:
        await app.state.icd11_sync.sync_tm2_codes()
        logger.info("✅ ICD-11 TM2 synchronization completed")
    except Exception as e:
        logger.warning(f"⚠️ ICD-11 sync failed: {e}")
    
    yield
    
    # Shutdown
    logger.info("🔄 Shutting down NAMASTE + ICD-11 TM2 Service")


# Create FastAPI app
app = FastAPI(
    title="NAMASTE + ICD-11 TM2 Terminology Service",
    description="FHIR R4-compliant microservice for AYUSH-WHO terminology harmonization",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "NAMASTE + ICD-11 TM2 Terminology Service",
        "version": "1.0.0",
        "timestamp": settings.current_timestamp()
    }


# Authentication endpoints
@app.post("/auth/token", tags=["Authentication"])
async def login_for_access_token(
    username: str,
    password: str,
    auth_manager: AuthManager = Depends(lambda: app.state.auth_manager)
):
    """OAuth 2.0 token endpoint with ABHA integration"""
    try:
        token_data = await auth_manager.authenticate_user(username, password)
        if not token_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return token_data
    except Exception as e:
        logger.error(f"Authentication failed: {e}")
        raise HTTPException(status_code=500, detail="Authentication service error")


# Core terminology endpoints
@app.get("/codesystem/namaste", tags=["Terminology"])
async def get_namaste_codesystem(
    current_user: dict = Depends(get_current_user)
):
    """Get NAMASTE CodeSystem as FHIR R4 resource"""
    try:
        fhir_gen = app.state.fhir_generator
        codesystem = await fhir_gen.generate_namaste_codesystem()
        
        # Log audit trail
        await app.state.audit_logger.log_access(
            user_id=current_user["sub"],
            resource_type="CodeSystem",
            resource_id="namaste",
            action="read"
        )
        
        return codesystem
    except Exception as e:
        logger.error(f"Failed to generate NAMASTE CodeSystem: {e}")
        raise HTTPException(status_code=500, detail="CodeSystem generation failed")


@app.get("/codesystem/icd11-tm2", tags=["Terminology"])
async def get_icd11_tm2_codesystem(
    current_user: dict = Depends(get_current_user)
):
    """Get ICD-11 TM2 CodeSystem as FHIR R4 resource"""
    try:
        icd11_sync = app.state.icd11_sync
        codesystem = await icd11_sync.get_tm2_codesystem()
        
        # Log audit trail
        await app.state.audit_logger.log_access(
            user_id=current_user["sub"],
            resource_type="CodeSystem", 
            resource_id="icd11-tm2",
            action="read"
        )
        
        return codesystem
    except Exception as e:
        logger.error(f"Failed to get ICD-11 TM2 CodeSystem: {e}")
        raise HTTPException(status_code=500, detail="ICD-11 CodeSystem unavailable")


@app.get("/conceptmap/namaste-to-tm2", tags=["Terminology"])
async def get_concept_mapping(
    current_user: dict = Depends(get_current_user)
):
    """Get ConceptMap between NAMASTE and ICD-11 TM2"""
    try:
        fhir_gen = app.state.fhir_generator
        conceptmap = await fhir_gen.generate_concept_map()
        
        # Log audit trail
        await app.state.audit_logger.log_access(
            user_id=current_user["sub"],
            resource_type="ConceptMap",
            resource_id="namaste-to-tm2", 
            action="read"
        )
        
        return conceptmap
    except Exception as e:
        logger.error(f"Failed to generate ConceptMap: {e}")
        raise HTTPException(status_code=500, detail="ConceptMap generation failed")


@app.get("/valueset/search", tags=["Terminology"])
async def search_codes(
    q: str,
    system: Optional[str] = None,
    limit: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """Auto-complete search across terminology systems"""
    try:
        namaste_proc = app.state.namaste_processor
        icd11_sync = app.state.icd11_sync
        
        results = []
        
        # Search NAMASTE if no system specified or system is namaste
        if not system or system.lower() == "namaste":
            namaste_results = await namaste_proc.search_codes(q, limit // 2)
            results.extend(namaste_results)
        
        # Search ICD-11 TM2 if no system specified or system is icd11
        if not system or system.lower() == "icd11":
            icd11_results = await icd11_sync.search_codes(q, limit // 2)
            results.extend(icd11_results)
        
        # Log search audit
        await app.state.audit_logger.log_search(
            user_id=current_user["sub"],
            query=q,
            system=system,
            result_count=len(results)
        )
        
        return {
            "query": q,
            "system": system,
            "total": len(results),
            "results": results[:limit]
        }
        
    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(status_code=500, detail="Search service error")


@app.post("/fhir/bundle", tags=["FHIR"])
async def upload_fhir_bundle(
    bundle: FHIRBundle,
    current_user: dict = Depends(get_current_user)
):
    """Upload patient Encounter Bundle with dual-coded diagnoses"""
    try:
        fhir_gen = app.state.fhir_generator
        
        # Validate and process bundle
        processed_bundle = await fhir_gen.process_encounter_bundle(bundle)
        
        # Log bundle upload
        await app.state.audit_logger.log_bundle_upload(
            user_id=current_user["sub"],
            bundle_id=processed_bundle["id"],
            patient_id=bundle.get("subject", {}).get("reference", "unknown")
        )
        
        return {
            "status": "accepted",
            "bundle_id": processed_bundle["id"],
            "message": "FHIR Bundle processed successfully"
        }
        
    except Exception as e:
        logger.error(f"Bundle upload failed: {e}")
        raise HTTPException(status_code=500, detail="Bundle processing failed")


# Advanced feature endpoints
@app.post("/ai/treatment-plan", tags=["AI Features"])
async def generate_treatment_plan(
    patient_data: Dict[str, Any],
    include_ayush: bool = True,
    include_allopathy: bool = True,
    current_user: dict = Depends(get_current_user)
):
    """Generate personalized integrated treatment plan"""
    # TODO: Implement AI treatment planning logic
    return {
        "status": "not_implemented",
        "message": "AI treatment planning coming soon",
        "patient_id": patient_data.get("patient_id"),
        "features": {
            "ayush_protocols": include_ayush,
            "allopathy_protocols": include_allopathy
        }
    }


@app.get("/alerts/interactions", tags=["Clinical Decision Support"]) 
async def check_interactions(
    medications: List[str],
    ayush_treatments: List[str],
    current_user: dict = Depends(get_current_user)
):
    """Check for cross-system treatment interactions"""
    # TODO: Implement interaction checking logic
    return {
        "status": "not_implemented", 
        "message": "Interaction checking coming soon",
        "checked_medications": len(medications),
        "checked_treatments": len(ayush_treatments)
    }


if __name__ == "__main__":
    # Run with uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
