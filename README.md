# NAMASTE + ICD-11 TM2 EMR Integration Project

A FHIR R4-compliant terminology microservice for harmonizing India's AYUSH sector coding systems with WHO's International Classification of Diseases.

## Overview

This project bridges traditional medicine terminologies through:

- **NAMASTE Codes**: 4,500+ standardized terms for Ayurveda, Siddha, and Unani disorders
- **WHO ICD-11 TM2**: Traditional Medicine Module 2 with 529 disorder categories and 196 pattern codes
- **FHIR R4 Compliance**: Full adherence to India's 2016 EHR Standards

## Key Features

### Core Functionality
- ✅ FHIR CodeSystem generation from NAMASTE CSV data
- ✅ WHO ICD-11 API synchronization
- ✅ Bi-directional code mapping (NAMASTE ↔ TM2)
- ✅ OAuth 2.0 + ABHA authentication
- ✅ ISO 22600 compliant audit trails

### Advanced Modules
- 🤖 **AI Treatment Planner**: Personalized AYUSH + Allopathy protocols
- ⚠️ **Cross-System Alerts**: Real-time interaction detection
- 🧘 **Mental Health Monitoring**: Mood, meditation, yoga tracking
- 🏘️ **Social Determinants Analytics**: Community health insights
- 📱 **AR-Assisted Diagnosis**: Mobile therapy point overlay
- 🔐 **Federated Learning**: Privacy-preserving AI refinement
- ⛓️ **Blockchain Consent**: Dynamic privacy management
- 📊 **IoT Integration**: Wearable device data fusion

## Project Structure

```
namaste-tm2-terminology-service/
├── app/
│   ├── main.py              # FastAPI application entry point
│   ├── auth.py              # OAuth 2.0 + ABHA authentication
│   ├── fhir_utils.py        # FHIR R4 resource utilities
│   ├── namaste_ingest.py    # NAMASTE CSV processing
│   ├── icd11_sync.py        # WHO ICD-11 API integration
│   ├── config.py            # Configuration management
│   └── audit.py             # ISO 22600 audit logging
├── cli/
│   └── ayush_cli.py         # Command-line interface
├── data/
│   ├── namaste_sample.csv   # Sample NAMASTE data
│   └── mappings.json        # Code mapping configurations
├── tests/                   # Unit and integration tests
└── logs/                    # Application logs
```

## Quick Start

### Prerequisites
- Python 3.9+
- Git
- WHO ICD-11 API access (optional)

### Installation

```bash
# Clone and enter project directory
git clone https://github.com/yourusername/namaste-tm2-terminology-service.git
cd namaste-tm2-terminology-service

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys and configuration

# Run the service
python app/main.py
```

### CLI Usage

```bash
# Search NAMASTE codes
python cli/ayush_cli.py search --term "diabetes"

# Map codes between systems
python cli/ayush_cli.py map --from-system namaste --code NAM001 --to-system icd11

# Generate FHIR Bundle
python cli/ayush_cli.py bundle --patient-id 12345 --codes NAM001,ICD11-TM2-X123
```

## API Endpoints

### Core Terminology Services
- `GET /codesystem/namaste` - NAMASTE CodeSystem
- `GET /codesystem/icd11-tm2` - ICD-11 TM2 CodeSystem  
- `GET /conceptmap/namaste-to-tm2` - Mapping ConceptMap
- `GET /valueset/search?q={term}` - Auto-complete search

### Authentication & Upload
- `POST /auth/token` - OAuth 2.0 token exchange
- `POST /fhir/bundle` - Upload patient Encounter Bundles

### Advanced Features
- `POST /ai/treatment-plan` - Generate integrated treatment plans
- `GET /alerts/interactions` - Check for cross-system conflicts
- `POST /analytics/social-determinants` - Social health analysis

## Compliance & Standards

- **FHIR R4**: Full specification compliance
- **India EHR Standards 2016**: SNOMED CT, LOINC semantics
- **ISO 22600**: Access control and audit requirements
- **OAuth 2.0**: ABHA-linked authentication
- **WHO ICD-11**: Official API integration

## Development

### Testing
```bash
pytest tests/
```

### Code Quality
```bash
black app/ cli/ tests/
flake8 app/ cli/ tests/
mypy app/ cli/
```

### Docker Deployment
```bash
docker build -t namaste-tm2-service .
docker run -p 8000:8000 namaste-tm2-service
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- WHO for ICD-11 Traditional Medicine classifications
- Government of India for NAMASTE terminology standards  
- FHIR Community for interoperability frameworks
- AYUSH practitioners and healthcare institutions

---

**Building the Future of Integrated Traditional and Modern Medicine** 🌿💊🔬
