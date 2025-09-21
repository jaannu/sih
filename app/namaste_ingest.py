"""
NAMASTE CSV Data Processing Module
Handles ingestion and processing of NAMASTE terminology data
"""

import pandas as pd
import csv
from typing import List, Dict, Any, Optional
import asyncio
from loguru import logger
import os
from pathlib import Path

from .config import Settings


class NAMASTEProcessor:
    """NAMASTE data processor for CSV ingestion"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.csv_path = Path(settings.namaste_csv_path)
        self.data_cache: Optional[pd.DataFrame] = None
        
    async def load_namaste_data(self) -> pd.DataFrame:
        """Load NAMASTE data from CSV file"""
        try:
            if self.data_cache is not None:
                return self.data_cache
                
            if not self.csv_path.exists():
                logger.warning(f"NAMASTE CSV not found at {self.csv_path}, creating sample data")
                await self._create_sample_data()
            
            # Load CSV data
            self.data_cache = pd.read_csv(self.csv_path, encoding='utf-8')
            logger.info(f"Loaded {len(self.data_cache)} NAMASTE codes from CSV")
            
            return self.data_cache
            
        except Exception as e:
            logger.error(f"Failed to load NAMASTE data: {e}")
            raise
    
    async def _create_sample_data(self):
        """Create sample NAMASTE CSV data"""
        sample_data = [
            {
                'code': 'NAM001',
                'display': 'Madhumeha (Diabetes Mellitus)',
                'definition': 'Ayurvedic term for diabetes mellitus, characterized by excessive urination and sweet taste',
                'system': 'Ayurveda',
                'category': 'Metabolic Disorders',
                'severity': 'Chronic',
                'synonyms': 'Prameha, Madhumeha Roga',
                'clinical_features': 'Polyuria, polydipsia, sweet taste in urine',
                'dosha': 'Kapha predominant',
                'dhatu': 'Medas, Mamsa, Kleda',
                'mala': 'Mutra',
                'status': 'active'
            },
            {
                'code': 'NAM002',
                'display': 'Vataroga (Neurological Disorders)',
                'definition': 'Vata-related disorders affecting nervous system functions',
                'system': 'Ayurveda',
                'category': 'Neurological Disorders',
                'severity': 'Variable',
                'synonyms': 'Vata Vikara, Vata Vyadhi',
                'clinical_features': 'Tremors, rigidity, paralysis, pain',
                'dosha': 'Vata predominant',
                'dhatu': 'Majja, Asthi',
                'mala': 'Vata',
                'status': 'active'
            },
            {
                'code': 'NAM003',
                'display': 'Amavata (Rheumatoid Arthritis)',
                'definition': 'Ayurvedic term for inflammatory arthritis with ama (toxins) involvement',
                'system': 'Ayurveda',
                'category': 'Musculoskeletal Disorders',
                'severity': 'Moderate to Severe',
                'synonyms': 'Ama-vata, Sandhi-vata',
                'clinical_features': 'Joint pain, swelling, morning stiffness, fever',
                'dosha': 'Vata-Kapha',
                'dhatu': 'Asthi, Majja',
                'mala': 'Ama',
                'status': 'active'
            },
            {
                'code': 'SID001',
                'display': 'Gunma Nooi (Peptic Ulcer)',
                'definition': 'Siddha term for peptic ulcer disease',
                'system': 'Siddha',
                'category': 'Gastrointestinal Disorders',
                'severity': 'Moderate',
                'synonyms': 'Stomach Ulcer, Gunma',
                'clinical_features': 'Epigastric pain, bloating, nausea',
                'mukkutram': 'Pitham excess',
                'udal_kattugal': 'Saaram affected',
                'status': 'active'
            },
            {
                'code': 'UNA001',
                'display': 'Qirhat (Hypertension)',
                'definition': 'Unani term for high blood pressure',
                'system': 'Unani',
                'category': 'Cardiovascular Disorders',
                'severity': 'Variable',
                'synonyms': 'High Blood Pressure, Zaghtud Dam',
                'clinical_features': 'Headache, dizziness, chest tightness',
                'mizaj': 'Har Yabis',
                'akhlat': 'Dam ghaleez',
                'status': 'active'
            },
            {
                'code': 'NAM004',
                'display': 'Swasa Roga (Respiratory Disorders)',
                'definition': 'Ayurvedic term for breathing disorders including asthma',
                'system': 'Ayurveda',
                'category': 'Respiratory Disorders',
                'severity': 'Mild to Severe',
                'synonyms': 'Tamaka Swasa, Kshudra Swasa',
                'clinical_features': 'Dyspnea, wheezing, cough',
                'dosha': 'Vata-Kapha',
                'dhatu': 'Prana, Udaka',
                'status': 'active'
            }
        ]
        
        # Create directories if they don't exist
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write sample data to CSV
        with open(self.csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = sample_data[0].keys()
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(sample_data)
        
        logger.info(f"Created sample NAMASTE CSV data at {self.csv_path}")
    
    async def search_codes(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Search NAMASTE codes by query term"""
        try:
            data = await self.load_namaste_data()
            
            # Perform case-insensitive search across multiple columns
            search_columns = ['code', 'display', 'definition', 'synonyms', 'clinical_features']
            
            # Create boolean mask for matching rows
            mask = data[search_columns].fillna('').astype(str).apply(
                lambda x: x.str.contains(query, case=False, na=False)
            ).any(axis=1)
            
            # Filter and limit results
            results = data[mask].head(limit)
            
            # Convert to list of dictionaries
            search_results = []
            for _, row in results.iterrows():
                result = {
                    'code': row['code'],
                    'display': row['display'],
                    'definition': row.get('definition', ''),
                    'system': row.get('system', ''),
                    'category': row.get('category', ''),
                    'severity': row.get('severity', ''),
                    'synonyms': row.get('synonyms', ''),
                    'clinical_features': row.get('clinical_features', ''),
                    'status': row.get('status', 'active')
                }
                
                # Add system-specific fields
                if row.get('system') == 'Ayurveda':
                    result.update({
                        'dosha': row.get('dosha', ''),
                        'dhatu': row.get('dhatu', ''),
                        'mala': row.get('mala', '')
                    })
                elif row.get('system') == 'Siddha':
                    result.update({
                        'mukkutram': row.get('mukkutram', ''),
                        'udal_kattugal': row.get('udal_kattugal', '')
                    })
                elif row.get('system') == 'Unani':
                    result.update({
                        'mizaj': row.get('mizaj', ''),
                        'akhlat': row.get('akhlat', '')
                    })
                
                search_results.append(result)
            
            return search_results
            
        except Exception as e:
            logger.error(f"Failed to search NAMASTE codes: {e}")
            return []
    
    async def get_code_details(self, code: str) -> Optional[Dict[str, Any]]:
        """Get detailed information for a specific NAMASTE code"""
        try:
            data = await self.load_namaste_data()
            
            # Find the code
            code_row = data[data['code'] == code]
            
            if code_row.empty:
                return None
            
            row = code_row.iloc[0]
            
            details = {
                'code': row['code'],
                'display': row['display'],
                'definition': row.get('definition', ''),
                'system': row.get('system', ''),
                'category': row.get('category', ''),
                'severity': row.get('severity', ''),
                'synonyms': row.get('synonyms', '').split(', ') if row.get('synonyms') else [],
                'clinical_features': row.get('clinical_features', ''),
                'status': row.get('status', 'active')
            }
            
            # Add system-specific details
            if row.get('system') == 'Ayurveda':
                details.update({
                    'ayurveda_specifics': {
                        'dosha': row.get('dosha', ''),
                        'dhatu': row.get('dhatu', ''),
                        'mala': row.get('mala', '')
                    }
                })
            elif row.get('system') == 'Siddha':
                details.update({
                    'siddha_specifics': {
                        'mukkutram': row.get('mukkutram', ''),
                        'udal_kattugal': row.get('udal_kattugal', '')
                    }
                })
            elif row.get('system') == 'Unani':
                details.update({
                    'unani_specifics': {
                        'mizaj': row.get('mizaj', ''),
                        'akhlat': row.get('akhlat', '')
                    }
                })
            
            return details
            
        except Exception as e:
            logger.error(f"Failed to get code details for {code}: {e}")
            return None
    
    async def get_codes_by_system(self, system: str) -> List[Dict[str, Any]]:
        """Get all codes for a specific traditional medicine system"""
        try:
            data = await self.load_namaste_data()
            
            # Filter by system
            system_data = data[data['system'].str.lower() == system.lower()]
            
            codes = []
            for _, row in system_data.iterrows():
                code_info = {
                    'code': row['code'],
                    'display': row['display'],
                    'category': row.get('category', ''),
                    'status': row.get('status', 'active')
                }
                codes.append(code_info)
            
            return codes
            
        except Exception as e:
            logger.error(f"Failed to get codes for system {system}: {e}")
            return []
    
    async def get_categories(self) -> List[Dict[str, Any]]:
        """Get all disorder categories with counts"""
        try:
            data = await self.load_namaste_data()
            
            # Group by category and system
            category_counts = data.groupby(['category', 'system']).size().reset_index(name='count')
            
            categories = []
            for _, row in category_counts.iterrows():
                category_info = {
                    'category': row['category'],
                    'system': row['system'],
                    'code_count': int(row['count'])
                }
                categories.append(category_info)
            
            return categories
            
        except Exception as e:
            logger.error(f"Failed to get categories: {e}")
            return []
    
    async def validate_csv_format(self, csv_path: str) -> Dict[str, Any]:
        """Validate NAMASTE CSV format and data quality"""
        try:
            required_columns = ['code', 'display', 'system', 'category', 'status']
            optional_columns = ['definition', 'severity', 'synonyms', 'clinical_features']
            
            # Read CSV
            data = pd.read_csv(csv_path, encoding='utf-8')
            
            validation_results = {
                'valid': True,
                'total_rows': len(data),
                'issues': [],
                'warnings': []
            }
            
            # Check required columns
            missing_columns = [col for col in required_columns if col not in data.columns]
            if missing_columns:
                validation_results['valid'] = False
                validation_results['issues'].append(f"Missing required columns: {missing_columns}")
            
            # Check for duplicate codes
            duplicate_codes = data[data['code'].duplicated()]['code'].tolist()
            if duplicate_codes:
                validation_results['valid'] = False
                validation_results['issues'].append(f"Duplicate codes found: {duplicate_codes}")
            
            # Check for empty required fields
            for col in required_columns:
                if col in data.columns:
                    empty_rows = data[data[col].isna() | (data[col] == '')].index.tolist()
                    if empty_rows:
                        validation_results['warnings'].append(
                            f"Empty values in {col} at rows: {empty_rows[:10]}{'...' if len(empty_rows) > 10 else ''}"
                        )
            
            # Check system values
            valid_systems = ['Ayurveda', 'Siddha', 'Unani']
            if 'system' in data.columns:
                invalid_systems = data[~data['system'].isin(valid_systems)]['system'].unique().tolist()
                if invalid_systems:
                    validation_results['warnings'].append(f"Invalid system values: {invalid_systems}")
            
            return validation_results
            
        except Exception as e:
            logger.error(f"Failed to validate CSV format: {e}")
            return {
                'valid': False,
                'error': str(e),
                'issues': [f"Failed to read CSV: {str(e)}"]
            }
    
    async def export_to_fhir_codesystem(self, output_path: Optional[str] = None) -> str:
        """Export NAMASTE data to FHIR CodeSystem JSON"""
        try:
            from .fhir_utils import FHIRGenerator
            
            fhir_gen = FHIRGenerator(self.settings)
            codesystem = await fhir_gen.generate_namaste_codesystem()
            
            if output_path is None:
                output_path = self.settings.data_dir + "/namaste_codesystem.json"
            
            # Ensure output directory exists
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            
            # Write FHIR CodeSystem to file
            import json
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(codesystem, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Exported NAMASTE CodeSystem to {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to export FHIR CodeSystem: {e}")
            raise
