# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Common Development Commands

### Running the Application
```bash
# Start the FastAPI service locally
python app/main.py

# Run with specific configuration
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### CLI Operations
```bash
# Search terminology codes
python cli/ayush_cli.py search --term "diabetes" --system all --limit 10

# Map codes between systems
python cli/ayush_cli.py map --from-system namaste --code NAM001 --to-system icd11

# Generate FHIR Bundle
python cli/ayush_cli.py bundle --patient-id 12345 --codes NAM001,NAM002

# Show terminology statistics
python cli/ayush_cli.py stats --system namaste

# Synchronize ICD-11 TM2 data
python cli/ayush_cli.py sync

# Test service connectivity
python cli/ayush_cli.py test --url http://localhost:8000
```

### Development & Testing
```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your API keys and configuration

# Run tests (when available)
pytest tests/

# Code quality checks
black app/ cli/ tests/
flake8 app/ cli/ tests/  
mypy app/ cli/

# Run individual test categories
pytest tests/test_namaste_processor.py -v
pytest tests/test_fhir_generation.py -v
```

## High-Level Architecture

### Core Service Components

**FastAPI Application (`app/main.py`)**
- Entry point with lifespan management for component initialization
- OAuth2 + ABHA authentication integration
- FHIR R4 terminology endpoints (CodeSystem, ConceptMap, ValueSet)
- Audit logging with ISO 22600 compliance
- Advanced features (AI treatment planning, interaction checking - coming soon)

**Configuration Management (`app/config.py`)**
- Pydantic-based settings with environment variable support
- Handles ABHA, ICD-11 API, FHIR, blockchain, IoT, and AI/ML configurations
- Timezone-aware timestamps and directory management
- Validation for CORS origins and log levels

**Authentication System (`app/auth.py`)**
- OAuth 2.0 implementation with ABHA (Ayushman Bharat Health Account) integration
- JWT token management with configurable expiration
- Integration with India's healthcare identity system

**FHIR Resource Generation (`app/fhir_utils.py`)**
- Creates FHIR R4 compliant CodeSystem resources for NAMASTE terminology
- Generates ConceptMap resources for NAMASTE ↔ ICD-11 TM2 mappings
- Handles FHIR Bundle processing for patient encounters
- Sample data includes Ayurveda, Siddha, and Unani disorder codes

**Data Processing Components**
- `namaste_ingest.py`: Processes NAMASTE CSV data with 4,500+ traditional medicine terms
- `icd11_sync.py`: Synchronizes with WHO ICD-11 Traditional Medicine Module 2 (TM2)
- `audit.py`: ISO 22600 compliant audit trail logging

### CLI Interface (`cli/ayush_cli.py`)
- Rich-based terminal interface with progress bars and formatted tables
- Async operations for terminology search and code mapping
- FHIR Bundle generation with dual-coded conditions
- Service connectivity testing and data synchronization

### Data Architecture

**Terminology Systems Integration**
- **NAMASTE**: 4,500+ standardized terms for Ayurveda, Siddha, Unani disorders
- **ICD-11 TM2**: WHO's Traditional Medicine Module 2 with 529 disorder categories
- **Bi-directional mapping**: Equivalent, wider, narrower relationships between systems

**FHIR Compliance**
- Full FHIR R4 specification adherence
- India EHR Standards 2016 compliance (SNOMED CT, LOINC semantics)
- CodeSystem properties for traditional medicine system classification

### Key API Endpoints

**Core Terminology Services**
- `GET /codesystem/namaste` - NAMASTE CodeSystem resource
- `GET /codesystem/icd11-tm2` - ICD-11 TM2 CodeSystem resource  
- `GET /conceptmap/namaste-to-tm2` - Mapping between systems
- `GET /valueset/search` - Auto-complete search across both systems

**Authentication & Data Upload**
- `POST /auth/token` - OAuth 2.0 + ABHA authentication
- `POST /fhir/bundle` - Patient Encounter Bundle upload with dual-coded diagnoses

### Development Notes

**Environment Configuration**
- Copy `.env.example` to `.env` and configure API keys for:
  - WHO ICD-11 API access (optional but recommended for live data)
  - ABHA client credentials for production authentication
  - OpenAI API for AI features (when enabled)

**Data Sources**
- NAMASTE sample data in `data/namaste_sample.csv`
- Code mappings configuration in `data/mappings.json`
- Logs stored in `logs/` directory with audit trail

**Technology Stack**
- **Backend**: FastAPI with async support, Pydantic for validation
- **FHIR**: fhir.resources library for R4 compliance
- **Authentication**: python-jose for JWT, OAuth2 integration
- **Data**: SQLAlchemy with SQLite (configurable to other databases)
- **CLI**: Click + Rich for interactive terminal experience
- **Optional**: Redis for caching, OpenAI for AI features

**Compliance & Standards**
- FHIR R4 specification compliance
- India EHR Standards 2016 adherence
- ISO 22600 access control and audit requirements
- WHO ICD-11 official API integration

The service acts as a bridge between traditional Indian medicine terminologies (AYUSH sector) and international healthcare standards (WHO ICD-11), enabling interoperability in electronic health records while preserving the semantic richness of traditional medicine classifications.
