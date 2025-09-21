"""
ISO 22600 Compliant Audit Logging Module
Handles secure audit trails and access logging
"""

import json
from datetime import datetime
from typing import Dict, Any, Optional, List
from pathlib import Path
import hashlib
import hmac
from loguru import logger
import uuid
from enum import Enum

from .config import Settings


class AuditEventType(Enum):
    """Audit event types based on ISO 22600"""
    ACCESS = "access"
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    SEARCH = "search"
    BUNDLE_UPLOAD = "bundle_upload"
    AUTH_SUCCESS = "auth_success"
    AUTH_FAILURE = "auth_failure"
    SYSTEM_START = "system_start"
    SYSTEM_STOP = "system_stop"
    ERROR = "error"


class AuditOutcome(Enum):
    """Audit outcome codes"""
    SUCCESS = "0"  # Success
    MINOR_FAILURE = "4"  # Minor failure
    SERIOUS_FAILURE = "8"  # Serious failure  
    MAJOR_FAILURE = "12"  # Major failure


class AuditLogger:
    """ISO 22600 compliant audit logger"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.audit_log_path = Path(settings.audit_log_path)
        self.enabled = settings.enable_audit_logging
        self.secret_key = settings.secret_key
        
        # Ensure audit log directory exists
        self.audit_log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize audit log if enabled
        if self.enabled:
            self._initialize_audit_log()
    
    def _initialize_audit_log(self):
        """Initialize audit log with proper headers"""
        try:
            if not self.audit_log_path.exists():
                # Create audit log with header
                audit_header = {
                    "resourceType": "AuditLog",
                    "version": "1.0",
                    "description": "NAMASTE + ICD-11 TM2 Service Audit Log",
                    "compliance": "ISO 22600",
                    "created": datetime.now().isoformat(),
                    "system": {
                        "name": self.settings.app_name,
                        "version": self.settings.version,
                        "timezone": self.settings.timezone
                    }
                }
                
                with open(self.audit_log_path, 'w', encoding='utf-8') as f:
                    f.write(json.dumps(audit_header, indent=2) + '\n')
                    f.write('--- AUDIT EVENTS ---\n')
                
                logger.info(f"Initialized audit log at {self.audit_log_path}")
                
        except Exception as e:
            logger.error(f"Failed to initialize audit log: {e}")
    
    def _generate_audit_id(self) -> str:
        """Generate unique audit event ID"""
        return str(uuid.uuid4())
    
    def _calculate_integrity_hash(self, event_data: Dict[str, Any]) -> str:
        """Calculate HMAC-SHA256 integrity hash for audit event"""
        try:
            # Create canonical string representation
            canonical_data = json.dumps(event_data, sort_keys=True, separators=(',', ':'))
            
            # Calculate HMAC-SHA256
            signature = hmac.new(
                self.secret_key.encode('utf-8'),
                canonical_data.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            return signature
            
        except Exception as e:
            logger.error(f"Failed to calculate integrity hash: {e}")
            return "ERROR_CALCULATING_HASH"
    
    async def log_audit_event(
        self,
        event_type: AuditEventType,
        outcome: AuditOutcome,
        user_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        action: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        source_ip: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> str:
        """Log an audit event following ISO 22600 standards"""
        
        if not self.enabled:
            return "audit_disabled"
        
        try:
            audit_id = self._generate_audit_id()
            timestamp = datetime.now().isoformat()
            
            # Build audit event structure
            audit_event = {
                "audit_id": audit_id,
                "timestamp": timestamp,
                "event_type": event_type.value,
                "outcome": outcome.value,
                "system": {
                    "name": self.settings.app_name,
                    "version": self.settings.version
                }
            }
            
            # Add user information
            if user_id:
                audit_event["user"] = {
                    "user_id": user_id,
                    "source_ip": source_ip or "unknown",
                    "user_agent": user_agent or "unknown"
                }
            
            # Add resource information
            if resource_type or resource_id:
                audit_event["resource"] = {
                    "type": resource_type or "unknown",
                    "id": resource_id or "unknown",
                    "action": action or "unknown"
                }
            
            # Add additional details
            if details:
                audit_event["details"] = details
            
            # Calculate integrity hash
            audit_event["integrity_hash"] = self._calculate_integrity_hash(audit_event)
            
            # Write to audit log
            with open(self.audit_log_path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(audit_event, separators=(',', ':')) + '\n')
            
            return audit_id
            
        except Exception as e:
            logger.error(f"Failed to log audit event: {e}")
            return "audit_error"
    
    async def log_access(
        self,
        user_id: str,
        resource_type: str,
        resource_id: str,
        action: str,
        outcome: AuditOutcome = AuditOutcome.SUCCESS,
        source_ip: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> str:
        """Log resource access event"""
        
        return await self.log_audit_event(
            event_type=AuditEventType.ACCESS,
            outcome=outcome,
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            source_ip=source_ip,
            user_agent=user_agent
        )
    
    async def log_search(
        self,
        user_id: str,
        query: str,
        system: Optional[str] = None,
        result_count: int = 0,
        outcome: AuditOutcome = AuditOutcome.SUCCESS,
        source_ip: Optional[str] = None
    ) -> str:
        """Log search operation"""
        
        details = {
            "query": query[:100],  # Limit query length for security
            "system": system,
            "result_count": result_count
        }
        
        return await self.log_audit_event(
            event_type=AuditEventType.SEARCH,
            outcome=outcome,
            user_id=user_id,
            resource_type="terminology",
            action="search",
            details=details,
            source_ip=source_ip
        )
    
    async def log_bundle_upload(
        self,
        user_id: str,
        bundle_id: str,
        patient_id: str,
        outcome: AuditOutcome = AuditOutcome.SUCCESS,
        source_ip: Optional[str] = None
    ) -> str:
        """Log FHIR bundle upload"""
        
        details = {
            "bundle_id": bundle_id,
            "patient_id": patient_id,
            "bundle_type": "encounter"
        }
        
        return await self.log_audit_event(
            event_type=AuditEventType.BUNDLE_UPLOAD,
            outcome=outcome,
            user_id=user_id,
            resource_type="Bundle",
            resource_id=bundle_id,
            action="upload",
            details=details,
            source_ip=source_ip
        )
    
    async def log_authentication(
        self,
        user_id: str,
        success: bool,
        auth_method: str = "oauth2",
        source_ip: Optional[str] = None,
        failure_reason: Optional[str] = None
    ) -> str:
        """Log authentication event"""
        
        event_type = AuditEventType.AUTH_SUCCESS if success else AuditEventType.AUTH_FAILURE
        outcome = AuditOutcome.SUCCESS if success else AuditOutcome.MINOR_FAILURE
        
        details = {
            "auth_method": auth_method
        }
        
        if failure_reason:
            details["failure_reason"] = failure_reason
        
        return await self.log_audit_event(
            event_type=event_type,
            outcome=outcome,
            user_id=user_id,
            resource_type="authentication",
            action="login",
            details=details,
            source_ip=source_ip
        )
    
    async def log_system_event(
        self,
        event_type: AuditEventType,
        details: Optional[Dict[str, Any]] = None,
        outcome: AuditOutcome = AuditOutcome.SUCCESS
    ) -> str:
        """Log system-level events"""
        
        return await self.log_audit_event(
            event_type=event_type,
            outcome=outcome,
            resource_type="system",
            action=event_type.value,
            details=details
        )
    
    async def log_error(
        self,
        error_message: str,
        error_type: str,
        user_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        source_ip: Optional[str] = None
    ) -> str:
        """Log error events"""
        
        details = {
            "error_message": error_message[:500],  # Limit error message length
            "error_type": error_type
        }
        
        return await self.log_audit_event(
            event_type=AuditEventType.ERROR,
            outcome=AuditOutcome.SERIOUS_FAILURE,
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            action="error",
            details=details,
            source_ip=source_ip
        )
    
    async def get_audit_events(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        user_id: Optional[str] = None,
        event_type: Optional[AuditEventType] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Retrieve audit events with filtering"""
        
        if not self.enabled or not self.audit_log_path.exists():
            return []
        
        try:
            events = []
            
            with open(self.audit_log_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('---') or line.startswith('{\"resourceType\"'):
                        continue
                    
                    try:
                        event = json.loads(line)
                        
                        # Apply filters
                        if start_time and datetime.fromisoformat(event['timestamp']) < start_time:
                            continue
                        
                        if end_time and datetime.fromisoformat(event['timestamp']) > end_time:
                            continue
                        
                        if user_id and event.get('user', {}).get('user_id') != user_id:
                            continue
                        
                        if event_type and event.get('event_type') != event_type.value:
                            continue
                        
                        events.append(event)
                        
                        if len(events) >= limit:
                            break
                            
                    except json.JSONDecodeError:
                        continue
            
            return events
            
        except Exception as e:
            logger.error(f"Failed to retrieve audit events: {e}")
            return []
    
    async def verify_audit_integrity(self) -> Dict[str, Any]:
        """Verify integrity of audit log"""
        
        if not self.enabled or not self.audit_log_path.exists():
            return {"status": "disabled_or_missing", "verified": False}
        
        try:
            total_events = 0
            verified_events = 0
            corrupted_events = []
            
            with open(self.audit_log_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line or line.startswith('---') or line.startswith('{\"resourceType\"'):
                        continue
                    
                    try:
                        event = json.loads(line)
                        total_events += 1
                        
                        # Verify integrity hash
                        stored_hash = event.pop('integrity_hash', None)
                        calculated_hash = self._calculate_integrity_hash(event)
                        
                        if stored_hash == calculated_hash:
                            verified_events += 1
                        else:
                            corrupted_events.append({
                                "line": line_num,
                                "audit_id": event.get('audit_id', 'unknown'),
                                "timestamp": event.get('timestamp', 'unknown')
                            })
                        
                        # Restore hash for future verification
                        event['integrity_hash'] = stored_hash
                        
                    except json.JSONDecodeError:
                        corrupted_events.append({
                            "line": line_num,
                            "error": "invalid_json",
                            "content": line[:50] + "..." if len(line) > 50 else line
                        })
            
            return {
                "status": "complete",
                "verified": len(corrupted_events) == 0,
                "total_events": total_events,
                "verified_events": verified_events,
                "corrupted_events": corrupted_events,
                "integrity_percentage": (verified_events / total_events * 100) if total_events > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Failed to verify audit integrity: {e}")
            return {
                "status": "error",
                "verified": False,
                "error": str(e)
            }
    
    async def get_audit_statistics(self) -> Dict[str, Any]:
        """Get audit log statistics"""
        
        if not self.enabled or not self.audit_log_path.exists():
            return {"status": "disabled_or_missing"}
        
        try:
            stats = {
                "total_events": 0,
                "event_types": {},
                "outcomes": {},
                "users": set(),
                "date_range": {"earliest": None, "latest": None}
            }
            
            with open(self.audit_log_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('---') or line.startswith('{\"resourceType\"'):
                        continue
                    
                    try:
                        event = json.loads(line)
                        stats["total_events"] += 1
                        
                        # Count event types
                        event_type = event.get('event_type', 'unknown')
                        stats["event_types"][event_type] = stats["event_types"].get(event_type, 0) + 1
                        
                        # Count outcomes
                        outcome = event.get('outcome', 'unknown')
                        stats["outcomes"][outcome] = stats["outcomes"].get(outcome, 0) + 1
                        
                        # Track users
                        user_id = event.get('user', {}).get('user_id')
                        if user_id:
                            stats["users"].add(user_id)
                        
                        # Track date range
                        timestamp = event.get('timestamp')
                        if timestamp:
                            if not stats["date_range"]["earliest"]:
                                stats["date_range"]["earliest"] = timestamp
                                stats["date_range"]["latest"] = timestamp
                            else:
                                if timestamp < stats["date_range"]["earliest"]:
                                    stats["date_range"]["earliest"] = timestamp
                                if timestamp > stats["date_range"]["latest"]:
                                    stats["date_range"]["latest"] = timestamp
                        
                    except json.JSONDecodeError:
                        continue
            
            # Convert set to count
            stats["unique_users"] = len(stats["users"])
            del stats["users"]  # Remove set for JSON serialization
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get audit statistics: {e}")
            return {"status": "error", "error": str(e)}
