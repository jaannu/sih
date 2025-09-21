"""
WHO ICD-11 API Synchronization Module
Handles fetching and syncing ICD-11 TM2 data from WHO API
"""

import httpx
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from loguru import logger
import json
import os
from pathlib import Path

from .config import Settings


class ICD11Synchronizer:
    """ICD-11 TM2 data synchronizer"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.api_url = settings.icd11_api_url
        self.client_id = settings.icd11_client_id
        self.client_secret = settings.icd11_client_secret
        self.cache_file = Path(settings.data_dir) / "icd11_tm2_cache.json"
        self.token_cache = None
        self.token_expires = None
        
    async def get_access_token(self) -> Optional[str]:
        """Get OAuth2 access token for ICD-11 API"""
        try:
            # Check if we have a valid cached token
            if (self.token_cache and self.token_expires and 
                datetime.now() < self.token_expires):
                return self.token_cache
            
            if not self.client_id or not self.client_secret:
                logger.warning("ICD-11 credentials not configured, using mock data")
                return "mock_token"
            
            # Request new token
            async with httpx.AsyncClient() as client:
                auth_data = {
                    'client_id': self.client_id,
                    'client_secret': self.client_secret,
                    'scope': 'icdapi_access',
                    'grant_type': 'client_credentials'
                }
                
                response = await client.post(
                    f"{self.api_url}/connect/token",
                    data=auth_data,
                    headers={'Content-Type': 'application/x-www-form-urlencoded'},
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    token_data = response.json()
                    self.token_cache = token_data['access_token']
                    expires_in = token_data.get('expires_in', 3600)
                    self.token_expires = datetime.now() + timedelta(seconds=expires_in - 60)
                    
                    return self.token_cache
                else:
                    logger.error(f"Failed to get ICD-11 access token: {response.status_code}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error getting ICD-11 access token: {e}")
            return None
    
    async def sync_tm2_codes(self) -> bool:
        """Synchronize ICD-11 TM2 traditional medicine codes"""
        try:
            token = await self.get_access_token()
            if not token:
                logger.warning("Unable to get ICD-11 token, using cached/mock data")
                return await self._use_cached_or_mock_data()
            
            if token == "mock_token":
                return await self._create_mock_tm2_data()
            
            # Fetch TM2 codes from ICD-11 API
            tm2_data = await self._fetch_tm2_codes(token)
            if not tm2_data:
                return await self._use_cached_or_mock_data()
            
            # Cache the data
            await self._cache_tm2_data(tm2_data)
            
            logger.info(f"Successfully synchronized {len(tm2_data.get('concepts', []))} TM2 codes")
            return True
            
        except Exception as e:
            logger.error(f"Failed to sync ICD-11 TM2 codes: {e}")
            return await self._use_cached_or_mock_data()
    
    async def _fetch_tm2_codes(self, token: str) -> Optional[Dict[str, Any]]:
        """Fetch TM2 codes from WHO ICD-11 API"""
        try:
            async with httpx.AsyncClient() as client:
                headers = {
                    'Authorization': f'Bearer {token}',
                    'Accept': 'application/json',
                    'Accept-Language': 'en',
                    'API-Version': 'v2'
                }
                
                # Fetch TM2 chapter
                tm2_url = f"{self.api_url}/entity/tm"
                response = await client.get(tm2_url, headers=headers, timeout=30.0)
                
                if response.status_code == 200:
                    tm2_chapter = response.json()
                    
                    # Fetch detailed concepts
                    detailed_codes = await self._fetch_detailed_tm2_concepts(client, headers, tm2_chapter)
                    
                    return {
                        'chapter': tm2_chapter,
                        'concepts': detailed_codes,
                        'last_updated': datetime.now().isoformat(),
                        'source': 'WHO ICD-11 API'
                    }
                else:
                    logger.error(f"Failed to fetch TM2 codes: HTTP {response.status_code}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error fetching TM2 codes: {e}")
            return None
    
    async def _fetch_detailed_tm2_concepts(self, client: httpx.AsyncClient, 
                                         headers: Dict[str, str], 
                                         chapter: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Fetch detailed information for TM2 concepts"""
        detailed_codes = []
        
        # Get child concepts from chapter
        children = chapter.get('child', [])
        
        for child_url in children[:50]:  # Limit for demo
            try:
                response = await client.get(child_url, headers=headers, timeout=15.0)
                if response.status_code == 200:
                    concept_data = response.json()
                    detailed_codes.append(concept_data)
                    
                    # Small delay to respect rate limits
                    await asyncio.sleep(0.1)
                    
            except Exception as e:
                logger.warning(f"Failed to fetch concept {child_url}: {e}")
                continue
        
        return detailed_codes
    
    async def _create_mock_tm2_data(self) -> bool:
        """Create mock TM2 data for development/testing"""
        mock_data = {
            'chapter': {
                'id': 'tm',
                'title': 'Traditional Medicine Module 2',
                'definition': 'WHO ICD-11 Traditional Medicine Module 2 - Disorders and Patterns'
            },
            'concepts': [
                {
                    'id': 'TM-5Y00',
                    'code': 'TM-5Y00', 
                    'title': 'Traditional medicine patterns related to diabetes mellitus',
                    'definition': 'Traditional medicine patterns and disorders related to diabetes mellitus',
                    'category': 'Endocrine, nutritional or metabolic diseases patterns',
                    'synonyms': ['Diabetes patterns', 'Metabolic disorder patterns'],
                    'status': 'active'
                },
                {
                    'id': 'TM-8B00',
                    'code': 'TM-8B00',
                    'title': 'Traditional medicine patterns related to nervous system disorders', 
                    'definition': 'Traditional medicine patterns affecting the nervous system',
                    'category': 'Diseases of the nervous system patterns',
                    'synonyms': ['Neurological patterns', 'Nervous system patterns'],
                    'status': 'active'
                },
                {
                    'id': 'TM-FB00',
                    'code': 'TM-FB00',
                    'title': 'Traditional medicine patterns related to musculoskeletal disorders',
                    'definition': 'Traditional medicine patterns affecting musculoskeletal system',
                    'category': 'Diseases of the musculoskeletal system patterns',
                    'synonyms': ['Joint patterns', 'Bone and muscle patterns'],
                    'status': 'active'
                },
                {
                    'id': 'TM-DA00',
                    'code': 'TM-DA00',
                    'title': 'Traditional medicine patterns related to digestive disorders',
                    'definition': 'Traditional medicine patterns affecting digestive system',
                    'category': 'Diseases of the digestive system patterns',
                    'synonyms': ['Gastrointestinal patterns', 'Digestive patterns'],
                    'status': 'active'
                },
                {
                    'id': 'TM-BA00',
                    'code': 'TM-BA00',
                    'title': 'Traditional medicine patterns related to cardiovascular disorders',
                    'definition': 'Traditional medicine patterns affecting cardiovascular system',
                    'category': 'Diseases of the circulatory system patterns',
                    'synonyms': ['Heart patterns', 'Circulation patterns'],
                    'status': 'active'
                }
            ],
            'last_updated': datetime.now().isoformat(),
            'source': 'Mock Data for Development'
        }
        
        await self._cache_tm2_data(mock_data)
        logger.info(f"Created mock TM2 data with {len(mock_data['concepts'])} concepts")
        return True
    
    async def _cache_tm2_data(self, data: Dict[str, Any]) -> None:
        """Cache TM2 data to local file"""
        try:
            # Ensure cache directory exists
            self.cache_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Write data to cache file
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            logger.debug(f"Cached TM2 data to {self.cache_file}")
            
        except Exception as e:
            logger.error(f"Failed to cache TM2 data: {e}")
    
    async def _use_cached_or_mock_data(self) -> bool:
        """Use cached data or create mock data if cache doesn't exist"""
        try:
            if self.cache_file.exists():
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    cached_data = json.load(f)
                    logger.info(f"Using cached TM2 data from {self.cache_file}")
                    return True
            else:
                return await self._create_mock_tm2_data()
                
        except Exception as e:
            logger.error(f"Failed to use cached data: {e}")
            return await self._create_mock_tm2_data()
    
    async def get_tm2_codesystem(self) -> Dict[str, Any]:
        """Get ICD-11 TM2 data as FHIR CodeSystem"""
        try:
            # Load cached data
            if not self.cache_file.exists():
                await self.sync_tm2_codes()
            
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                tm2_data = json.load(f)
            
            # Convert to FHIR CodeSystem format
            codesystem = {
                'resourceType': 'CodeSystem',
                'id': 'icd11-tm2',
                'url': 'http://id.who.int/icd/release/11/2019-04/mms/tm',
                'version': '2019-04',
                'name': 'ICD11TraditionalMedicine2',
                'title': 'ICD-11 Traditional Medicine Module 2',
                'status': 'active',
                'experimental': False,
                'date': tm2_data.get('last_updated', datetime.now().isoformat()),
                'publisher': 'World Health Organization',
                'contact': [
                    {
                        'name': 'WHO',
                        'telecom': [
                            {
                                'system': 'url',
                                'value': 'https://www.who.int'
                            }
                        ]
                    }
                ],
                'description': 'WHO ICD-11 Traditional Medicine Module 2 - Traditional medicine disorders and patterns',
                'copyright': 'Copyright © World Health Organization. All rights reserved.',
                'caseSensitive': True,
                'content': 'complete',
                'count': len(tm2_data.get('concepts', [])),
                'concept': []
            }
            
            # Add concepts
            for concept in tm2_data.get('concepts', []):
                fhir_concept = {
                    'code': concept.get('code', concept.get('id', '')),
                    'display': concept.get('title', ''),
                    'definition': concept.get('definition', '')
                }
                
                # Add properties
                properties = []
                if concept.get('category'):
                    properties.append({
                        'code': 'category',
                        'valueString': concept['category']
                    })
                
                if concept.get('synonyms'):
                    for synonym in concept['synonyms']:
                        properties.append({
                            'code': 'synonym',
                            'valueString': synonym
                        })
                
                if properties:
                    fhir_concept['property'] = properties
                
                codesystem['concept'].append(fhir_concept)
            
            return codesystem
            
        except Exception as e:
            logger.error(f"Failed to get TM2 CodeSystem: {e}")
            raise
    
    async def search_codes(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Search ICD-11 TM2 codes"""
        try:
            # Load cached data
            if not self.cache_file.exists():
                await self.sync_tm2_codes()
            
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                tm2_data = json.load(f)
            
            results = []
            query_lower = query.lower()
            
            for concept in tm2_data.get('concepts', []):
                # Search in title, definition, and synonyms
                title = concept.get('title', '').lower()
                definition = concept.get('definition', '').lower()
                synonyms = ' '.join(concept.get('synonyms', [])).lower()
                
                if (query_lower in title or 
                    query_lower in definition or 
                    query_lower in synonyms):
                    
                    result = {
                        'code': concept.get('code', concept.get('id', '')),
                        'display': concept.get('title', ''),
                        'definition': concept.get('definition', ''),
                        'category': concept.get('category', ''),
                        'synonyms': concept.get('synonyms', []),
                        'status': concept.get('status', 'active'),
                        'system': 'ICD-11 TM2'
                    }
                    results.append(result)
                    
                    if len(results) >= limit:
                        break
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to search TM2 codes: {e}")
            return []
    
    async def get_code_details(self, code: str) -> Optional[Dict[str, Any]]:
        """Get detailed information for a specific ICD-11 TM2 code"""
        try:
            if not self.cache_file.exists():
                await self.sync_tm2_codes()
            
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                tm2_data = json.load(f)
            
            for concept in tm2_data.get('concepts', []):
                if concept.get('code') == code or concept.get('id') == code:
                    return {
                        'code': concept.get('code', concept.get('id', '')),
                        'display': concept.get('title', ''),
                        'definition': concept.get('definition', ''),
                        'category': concept.get('category', ''),
                        'synonyms': concept.get('synonyms', []),
                        'status': concept.get('status', 'active'),
                        'system': 'ICD-11 TM2',
                        'url': f"http://id.who.int/icd/entity/{concept.get('id', '')}"
                    }
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get TM2 code details: {e}")
            return None
    
    async def get_sync_status(self) -> Dict[str, Any]:
        """Get synchronization status"""
        try:
            status = {
                'last_sync': None,
                'total_concepts': 0,
                'cache_exists': self.cache_file.exists(),
                'api_configured': bool(self.client_id and self.client_secret)
            }
            
            if self.cache_file.exists():
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    tm2_data = json.load(f)
                    status['last_sync'] = tm2_data.get('last_updated')
                    status['total_concepts'] = len(tm2_data.get('concepts', []))
                    status['data_source'] = tm2_data.get('source', 'Unknown')
            
            return status
            
        except Exception as e:
            logger.error(f"Failed to get sync status: {e}")
            return {
                'error': str(e),
                'cache_exists': False,
                'api_configured': False
            }
