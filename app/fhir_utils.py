"""
FHIR R4 utilities and resource generation
Handles CodeSystem, ConceptMap, and Bundle creation
"""

from typing import Dict, List, Any, Optional, Union
from datetime import datetime
import uuid
from fhir.resources.codesystem import CodeSystem, CodeSystemConcept, CodeSystemProperty
from fhir.resources.conceptmap import ConceptMap, ConceptMapGroup, ConceptMapGroupElement, ConceptMapGroupElementTarget
from fhir.resources.bundle import Bundle, BundleEntry
from fhir.resources.encounter import Encounter
from fhir.resources.patient import Patient
from fhir.resources.condition import Condition
from fhir.resources.coding import Coding
from fhir.resources.codeableconcept import CodeableConcept
from pydantic import BaseModel, Field
from loguru import logger

from .config import Settings


class FHIRBundle(BaseModel):
    """FHIR Bundle model for input validation"""
    resourceType: str = "Bundle"
    type: str = "transaction"
    entry: List[Dict[str, Any]] = Field(default_factory=list)


class FHIRGenerator:
    """FHIR R4 resource generator"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.base_url = settings.fhir_base_url
        
    async def generate_namaste_codesystem(self) -> Dict[str, Any]:
        """Generate NAMASTE CodeSystem as FHIR R4 resource"""
        try:
            # Create CodeSystem resource
            codesystem = CodeSystem(
                id="namaste-disorders",
                url=f"{self.base_url}/CodeSystem/namaste-disorders",
                version="1.0.0",
                name="NAMASTEDisorders",
                title="National AYUSH Morbidity & Standardized Terminologies Electronic (NAMASTE)",
                status="active",
                experimental=False,
                date=datetime.now().isoformat(),
                publisher="Government of India - Ministry of AYUSH",
                contact=[
                    {
                        "name": "Ministry of AYUSH",
                        "telecom": [
                            {
                                "system": "url",
                                "value": "https://ayush.gov.in"
                            }
                        ]
                    }
                ],
                description="Standardized terminology for Ayurveda, Siddha, and Unani disorders with over 4,500 terms",
                copyright="Copyright © Government of India - Ministry of AYUSH",
                caseSensitive=False,
                content="complete",
                count=4500,
                property=[
                    CodeSystemProperty(
                        code="system",
                        type="string",
                        description="Traditional medicine system (Ayurveda, Siddha, Unani)"
                    ),
                    CodeSystemProperty(
                        code="category",
                        type="string", 
                        description="Disorder category classification"
                    ),
                    CodeSystemProperty(
                        code="severity",
                        type="string",
                        description="Severity level if applicable"
                    )
                ],
                concept=self._get_sample_namaste_concepts()
            )
            
            return codesystem.dict(exclude_none=True)
            
        except Exception as e:
            logger.error(f"Failed to generate NAMASTE CodeSystem: {e}")
            raise
    
    def _get_sample_namaste_concepts(self) -> List[Dict[str, Any]]:
        """Generate sample NAMASTE concepts"""
        sample_concepts = [
            {
                "code": "NAM001",
                "display": "Madhumeha (Diabetes Mellitus)",
                "definition": "Ayurvedic term for diabetes mellitus, characterized by excessive urination and sweet taste",
                "property": [
                    {"code": "system", "valueString": "Ayurveda"},
                    {"code": "category", "valueString": "Metabolic Disorders"},
                    {"code": "severity", "valueString": "Chronic"}
                ]
            },
            {
                "code": "NAM002", 
                "display": "Vataroga (Neurological Disorders)",
                "definition": "Vata-related disorders affecting nervous system functions",
                "property": [
                    {"code": "system", "valueString": "Ayurveda"},
                    {"code": "category", "valueString": "Neurological Disorders"}
                ]
            },
            {
                "code": "NAM003",
                "display": "Amavata (Rheumatoid Arthritis)",
                "definition": "Ayurvedic term for inflammatory arthritis with ama (toxins) involvement",
                "property": [
                    {"code": "system", "valueString": "Ayurveda"},
                    {"code": "category", "valueString": "Musculoskeletal Disorders"},
                    {"code": "severity", "valueString": "Moderate to Severe"}
                ]
            },
            {
                "code": "SID001",
                "display": "Gunma Nooi (Peptic Ulcer)",
                "definition": "Siddha term for peptic ulcer disease",
                "property": [
                    {"code": "system", "valueString": "Siddha"},
                    {"code": "category", "valueString": "Gastrointestinal Disorders"}
                ]
            },
            {
                "code": "UNA001",
                "display": "Qirhat (Hypertension)",
                "definition": "Unani term for high blood pressure",
                "property": [
                    {"code": "system", "valueString": "Unani"},
                    {"code": "category", "valueString": "Cardiovascular Disorders"}
                ]
            }
        ]
        
        return sample_concepts
    
    async def generate_concept_map(self) -> Dict[str, Any]:
        """Generate ConceptMap between NAMASTE and ICD-11 TM2"""
        try:
            conceptmap = ConceptMap(
                id="namaste-to-icd11-tm2",
                url=f"{self.base_url}/ConceptMap/namaste-to-icd11-tm2",
                version="1.0.0",
                name="NAMASTEToICD11TM2",
                title="NAMASTE to ICD-11 TM2 Concept Mapping",
                status="active",
                experimental=False,
                date=datetime.now().isoformat(),
                publisher="NAMASTE + ICD-11 TM2 Integration Project",
                description="Mapping between NAMASTE traditional medicine codes and WHO ICD-11 TM2 codes",
                sourceUri=f"{self.base_url}/CodeSystem/namaste-disorders",
                targetUri="http://id.who.int/icd/release/11/2019-04/mms/tm",
                group=self._get_concept_mappings()
            )
            
            return conceptmap.dict(exclude_none=True)
            
        except Exception as e:
            logger.error(f"Failed to generate ConceptMap: {e}")
            raise
    
    def _get_concept_mappings(self) -> List[Dict[str, Any]]:
        """Generate sample concept mappings"""
        mappings = [
            {
                "source": f"{self.base_url}/CodeSystem/namaste-disorders",
                "target": "http://id.who.int/icd/release/11/2019-04/mms/tm",
                "element": [
                    {
                        "code": "NAM001",
                        "display": "Madhumeha (Diabetes Mellitus)",
                        "target": [
                            {
                                "code": "TM-5Y00",
                                "display": "Traditional medicine patterns related to diabetes mellitus",
                                "equivalence": "equivalent",
                                "comment": "Direct mapping between Ayurvedic Madhumeha and ICD-11 TM2 diabetes pattern"
                            }
                        ]
                    },
                    {
                        "code": "NAM002",
                        "display": "Vataroga (Neurological Disorders)",
                        "target": [
                            {
                                "code": "TM-8B00",
                                "display": "Traditional medicine patterns related to nervous system disorders",
                                "equivalence": "wider",
                                "comment": "Vata disorders encompass broader neurological patterns"
                            }
                        ]
                    },
                    {
                        "code": "NAM003",
                        "display": "Amavata (Rheumatoid Arthritis)",
                        "target": [
                            {
                                "code": "TM-FB00",
                                "display": "Traditional medicine patterns related to musculoskeletal disorders",
                                "equivalence": "equivalent"
                            }
                        ]
                    }
                ]
            }
        ]
        
        return mappings
    
    async def process_encounter_bundle(self, bundle: FHIRBundle) -> Dict[str, Any]:
        """Process and validate FHIR Encounter Bundle"""
        try:
            # Generate unique bundle ID
            bundle_id = str(uuid.uuid4())
            
            # Create processed bundle
            processed_bundle = Bundle(
                id=bundle_id,
                type="transaction",
                timestamp=datetime.now().isoformat(),
                entry=[]
            )
            
            # Process each entry in the bundle
            for entry_data in bundle.entry:
                try:
                    entry = BundleEntry(**entry_data)
                    
                    # Validate and enrich the entry
                    if entry.resource:
                        enriched_resource = await self._enrich_resource(entry.resource)
                        entry.resource = enriched_resource
                    
                    processed_bundle.entry.append(entry)
                    
                except Exception as e:
                    logger.warning(f"Failed to process bundle entry: {e}")
                    continue
            
            return processed_bundle.dict(exclude_none=True)
            
        except Exception as e:
            logger.error(f"Failed to process FHIR bundle: {e}")
            raise
    
    async def _enrich_resource(self, resource: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich FHIR resource with additional metadata"""
        resource_type = resource.get("resourceType")
        
        if resource_type == "Condition":
            # Enrich Condition with dual coding
            return await self._enrich_condition(resource)
        elif resource_type == "Encounter":
            # Enrich Encounter with audit metadata
            return await self._enrich_encounter(resource)
        
        return resource
    
    async def _enrich_condition(self, condition: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich Condition resource with dual coding"""
        try:
            # Check if condition has NAMASTE coding
            code = condition.get("code", {})
            codings = code.get("coding", [])
            
            # Add dual coding if NAMASTE code is present
            for coding in codings:
                if coding.get("system", "").endswith("namaste-disorders"):
                    namaste_code = coding.get("code")
                    
                    # Look up corresponding ICD-11 TM2 code
                    icd11_code = await self._lookup_icd11_mapping(namaste_code)
                    if icd11_code:
                        # Add ICD-11 TM2 coding
                        codings.append({
                            "system": "http://id.who.int/icd/release/11/2019-04/mms/tm",
                            "code": icd11_code["code"],
                            "display": icd11_code["display"]
                        })
            
            condition["code"]["coding"] = codings
            
            # Add metadata
            condition.setdefault("meta", {}).update({
                "lastUpdated": datetime.now().isoformat(),
                "tag": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/v3-ActReason",
                        "code": "TREAT",
                        "display": "Traditional Medicine Treatment"
                    }
                ]
            })
            
            return condition
            
        except Exception as e:
            logger.warning(f"Failed to enrich condition: {e}")
            return condition
    
    async def _enrich_encounter(self, encounter: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich Encounter resource with audit metadata"""
        try:
            encounter.setdefault("meta", {}).update({
                "lastUpdated": datetime.now().isoformat(),
                "tag": [
                    {
                        "system": "http://namaste-tm2.gov.in/tags",
                        "code": "dual-coded",
                        "display": "Dual Coded with NAMASTE and ICD-11 TM2"
                    }
                ]
            })
            
            return encounter
            
        except Exception as e:
            logger.warning(f"Failed to enrich encounter: {e}")
            return encounter
    
    async def _lookup_icd11_mapping(self, namaste_code: str) -> Optional[Dict[str, str]]:
        """Look up ICD-11 TM2 mapping for NAMASTE code"""
        # Sample mappings - in production, this would query the ConceptMap
        mappings = {
            "NAM001": {"code": "TM-5Y00", "display": "Traditional medicine patterns related to diabetes mellitus"},
            "NAM002": {"code": "TM-8B00", "display": "Traditional medicine patterns related to nervous system disorders"},
            "NAM003": {"code": "TM-FB00", "display": "Traditional medicine patterns related to musculoskeletal disorders"},
            "SID001": {"code": "TM-DA00", "display": "Traditional medicine patterns related to digestive disorders"},
            "UNA001": {"code": "TM-BA00", "display": "Traditional medicine patterns related to cardiovascular disorders"}
        }
        
        return mappings.get(namaste_code)
    
    def create_problem_list(self, conditions: List[Dict[str, Any]], patient_id: str) -> Dict[str, Any]:
        """Create FHIR List resource for dual-coded problems"""
        try:
            problem_list = {
                "resourceType": "List",
                "id": str(uuid.uuid4()),
                "meta": {
                    "lastUpdated": datetime.now().isoformat(),
                    "tag": [
                        {
                            "system": "http://namaste-tm2.gov.in/tags",
                            "code": "dual-coded-problems",
                            "display": "Dual Coded Problem List"
                        }
                    ]
                },
                "status": "current",
                "mode": "working",
                "title": "Dual Coded Problem List (NAMASTE + ICD-11 TM2)",
                "code": {
                    "coding": [
                        {
                            "system": "http://loinc.org",
                            "code": "11450-4",
                            "display": "Problem list"
                        }
                    ]
                },
                "subject": {
                    "reference": f"Patient/{patient_id}"
                },
                "date": datetime.now().isoformat(),
                "source": {
                    "display": "NAMASTE + ICD-11 TM2 Integration Service"
                },
                "entry": []
            }
            
            # Add condition entries
            for condition in conditions:
                entry = {
                    "item": {
                        "reference": f"Condition/{condition.get('id', str(uuid.uuid4()))}"
                    },
                    "date": datetime.now().isoformat()
                }
                problem_list["entry"].append(entry)
            
            return problem_list
            
        except Exception as e:
            logger.error(f"Failed to create problem list: {e}")
            raise
