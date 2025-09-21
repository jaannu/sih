"""
Configuration management for NAMASTE + ICD-11 TM2 Service
"""

from pydantic_settings import BaseSettings
from pydantic import Field, validator
from typing import List, Optional, Dict, Any
from functools import lru_cache
import os
from datetime import datetime
import pytz


class Settings(BaseSettings):
    """Application configuration settings"""
    
    # Application settings
    app_name: str = Field(default="NAMASTE + ICD-11 TM2 Terminology Service")
    version: str = Field(default="1.0.0")
    debug: bool = Field(default=True)
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    log_level: str = Field(default="INFO")
    
    # CORS settings
    allowed_origins: List[str] = Field(default=["http://localhost:3000", "http://localhost:8080"])
    
    # Database settings
    database_url: str = Field(default="sqlite:///./namaste_tm2.db")
    redis_url: Optional[str] = Field(default=None)
    
    # Authentication settings
    secret_key: str = Field(default="your-super-secret-key-change-in-production")
    algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=30)
    
    # ABHA (Ayushman Bharat Health Account) settings
    abha_api_url: str = Field(default="https://healthidsbx.abdm.gov.in")
    abha_client_id: Optional[str] = Field(default=None)
    abha_client_secret: Optional[str] = Field(default=None)
    
    # WHO ICD-11 API settings
    icd11_api_url: str = Field(default="https://id.who.int/icd")
    icd11_client_id: Optional[str] = Field(default=None)
    icd11_client_secret: Optional[str] = Field(default=None)
    icd11_sync_interval: int = Field(default=24)  # hours
    
    # FHIR settings
    fhir_base_url: str = Field(default="https://terminology.hl7.org/fhir")
    fhir_version: str = Field(default="R4")
    
    # Data file paths
    data_dir: str = Field(default="./data")
    namaste_csv_path: str = Field(default="./data/namaste_sample.csv")
    mappings_json_path: str = Field(default="./data/mappings.json")
    
    # Logging settings
    log_dir: str = Field(default="./logs")
    audit_log_path: str = Field(default="./logs/audit.log")
    enable_audit_logging: bool = Field(default=True)
    
    # AI/ML settings
    openai_api_key: Optional[str] = Field(default=None)
    model_name: str = Field(default="gpt-3.5-turbo")
    enable_ai_features: bool = Field(default=False)
    
    # Blockchain settings (for consent management)
    blockchain_network: str = Field(default="ethereum_testnet")
    web3_provider_url: Optional[str] = Field(default=None)
    smart_contract_address: Optional[str] = Field(default=None)
    
    # IoT settings
    mqtt_broker_url: Optional[str] = Field(default=None)
    mqtt_port: int = Field(default=1883)
    mqtt_username: Optional[str] = Field(default=None)
    mqtt_password: Optional[str] = Field(default=None)
    
    # Performance settings
    max_search_results: int = Field(default=100)
    cache_ttl_seconds: int = Field(default=3600)
    rate_limit_per_minute: int = Field(default=100)
    
    # Timezone settings
    timezone: str = Field(default="Asia/Kolkata")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
    
    @validator('allowed_origins', pre=True)
    def parse_origins(cls, v):
        """Parse CORS origins from string or list"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    @validator('log_level')
    def validate_log_level(cls, v):
        """Validate log level"""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid log level. Must be one of: {valid_levels}")
        return v.upper()
    
    @property 
    def timezone_obj(self) -> pytz.BaseTzInfo:
        """Get timezone object"""
        return pytz.timezone(self.timezone)
    
    def current_timestamp(self) -> str:
        """Get current timestamp in configured timezone"""
        now = datetime.now(self.timezone_obj)
        return now.isoformat()
    
    def get_database_config(self) -> Dict[str, Any]:
        """Get database configuration"""
        return {
            "url": self.database_url,
            "echo": self.debug,
            "pool_size": 10,
            "max_overflow": 20
        }
    
    def get_redis_config(self) -> Optional[Dict[str, Any]]:
        """Get Redis configuration"""
        if not self.redis_url:
            return None
        return {
            "url": self.redis_url,
            "decode_responses": True,
            "health_check_interval": 30
        }
    
    def get_auth_config(self) -> Dict[str, Any]:
        """Get authentication configuration"""
        return {
            "secret_key": self.secret_key,
            "algorithm": self.algorithm,
            "access_token_expire_minutes": self.access_token_expire_minutes,
            "abha_api_url": self.abha_api_url,
            "abha_client_id": self.abha_client_id,
            "abha_client_secret": self.abha_client_secret
        }
    
    def get_icd11_config(self) -> Dict[str, Any]:
        """Get ICD-11 API configuration"""
        return {
            "api_url": self.icd11_api_url,
            "client_id": self.icd11_client_id,
            "client_secret": self.icd11_client_secret,
            "sync_interval": self.icd11_sync_interval
        }
    
    def get_fhir_config(self) -> Dict[str, Any]:
        """Get FHIR configuration"""
        return {
            "base_url": self.fhir_base_url,
            "version": self.fhir_version
        }
    
    def ensure_directories(self) -> None:
        """Ensure required directories exist"""
        dirs_to_create = [
            self.data_dir,
            self.log_dir,
            os.path.dirname(self.namaste_csv_path),
            os.path.dirname(self.mappings_json_path),
            os.path.dirname(self.audit_log_path)
        ]
        
        for dir_path in dirs_to_create:
            if dir_path and not os.path.exists(dir_path):
                os.makedirs(dir_path, exist_ok=True)


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    settings = Settings()
    settings.ensure_directories()
    return settings
