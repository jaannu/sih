#!/usr/bin/env python3
"""
AYUSH CLI - Command Line Interface for NAMASTE + ICD-11 TM2 Service
Provides search, mapping, and FHIR bundle generation capabilities
"""

import click
import asyncio
import json
import sys
import os
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.progress import Progress
from rich.panel import Panel
from typing import List, Dict, Any, Optional
import httpx

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from app.config import get_settings
from app.namaste_ingest import NAMASTEProcessor
from app.icd11_sync import ICD11Synchronizer
from app.fhir_utils import FHIRGenerator

console = Console()
settings = get_settings()


def print_banner():
    """Print CLI banner"""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║                    AYUSH TERMINOLOGY CLI                    ║
║         NAMASTE + ICD-11 TM2 Integration Service           ║
╚══════════════════════════════════════════════════════════════╝
    """
    console.print(banner, style="bold blue")


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """AYUSH Terminology CLI - Search and map traditional medicine codes"""
    print_banner()


@cli.command()
@click.option('--term', '-t', required=True, help='Search term')
@click.option('--system', '-s', type=click.Choice(['namaste', 'icd11', 'all']), 
              default='all', help='Terminology system to search')
@click.option('--limit', '-l', default=10, help='Maximum results to return')
@click.option('--format', '-f', type=click.Choice(['table', 'json']), 
              default='table', help='Output format')
def search(term: str, system: str, limit: int, format: str):
    """Search terminology codes across systems"""
    async def search_async():
        results = []
        
        with Progress() as progress:
            task = progress.add_task("Searching...", total=100)
            
            # Initialize processors
            namaste_proc = NAMASTEProcessor(settings)
            icd11_sync = ICD11Synchronizer(settings)
            
            progress.update(task, advance=25)
            
            # Search NAMASTE if requested
            if system in ['namaste', 'all']:
                namaste_results = await namaste_proc.search_codes(term, limit // 2 if system == 'all' else limit)
                results.extend(namaste_results)
                progress.update(task, advance=35)
            
            # Search ICD-11 if requested  
            if system in ['icd11', 'all']:
                icd11_results = await icd11_sync.search_codes(term, limit // 2 if system == 'all' else limit)
                results.extend(icd11_results)
                progress.update(task, advance=40)
        
        # Display results
        if format == 'json':
            console.print_json(json.dumps(results, indent=2))
        else:
            display_search_results(results, term)
    
    try:
        asyncio.run(search_async())
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


def display_search_results(results: List[Dict[str, Any]], term: str):
    """Display search results in table format"""
    if not results:
        console.print(f"[yellow]No results found for '{term}'[/yellow]")
        return
    
    table = Table(title=f"Search Results for '{term}'")
    table.add_column("System", style="cyan")
    table.add_column("Code", style="green")
    table.add_column("Display", style="white")
    table.add_column("Category", style="magenta")
    
    for result in results:
        table.add_row(
            result.get('system', 'Unknown'),
            result.get('code', ''),
            result.get('display', '')[:50] + "..." if len(result.get('display', '')) > 50 else result.get('display', ''),
            result.get('category', '')
        )
    
    console.print(table)
    console.print(f"\n[green]Found {len(results)} results[/green]")


@cli.command()
@click.option('--from-system', required=True, type=click.Choice(['namaste', 'icd11']),
              help='Source terminology system')
@click.option('--to-system', required=True, type=click.Choice(['namaste', 'icd11']),
              help='Target terminology system')
@click.option('--code', '-c', required=True, help='Code to map')
@click.option('--format', '-f', type=click.Choice(['table', 'json']), 
              default='table', help='Output format')
def map(from_system: str, to_system: str, code: str, format: str):
    """Map codes between terminology systems"""
    async def map_async():
        # Initialize processors
        namaste_proc = NAMASTEProcessor(settings)
        icd11_sync = ICD11Synchronizer(settings)
        
        # Get source code details
        if from_system == 'namaste':
            source_details = await namaste_proc.get_code_details(code)
        else:
            source_details = await icd11_sync.get_code_details(code)
        
        if not source_details:
            console.print(f"[red]Code '{code}' not found in {from_system} system[/red]")
            return
        
        # For demo, show basic mapping logic
        # In production, this would use the FHIR ConceptMap
        mapping_result = {
            'source': source_details,
            'target': None,
            'equivalence': 'unmatched'
        }
        
        # Simple mapping examples
        sample_mappings = {
            'NAM001': {'code': 'TM-5Y00', 'display': 'Traditional medicine patterns related to diabetes mellitus', 'system': 'ICD-11 TM2'},
            'NAM002': {'code': 'TM-8B00', 'display': 'Traditional medicine patterns related to nervous system disorders', 'system': 'ICD-11 TM2'},
            'NAM003': {'code': 'TM-FB00', 'display': 'Traditional medicine patterns related to musculoskeletal disorders', 'system': 'ICD-11 TM2'},
            'TM-5Y00': {'code': 'NAM001', 'display': 'Madhumeha (Diabetes Mellitus)', 'system': 'NAMASTE'},
            'TM-8B00': {'code': 'NAM002', 'display': 'Vataroga (Neurological Disorders)', 'system': 'NAMASTE'},
            'TM-FB00': {'code': 'NAM003', 'display': 'Amavata (Rheumatoid Arthritis)', 'system': 'NAMASTE'}
        }
        
        if code in sample_mappings:
            mapping_result['target'] = sample_mappings[code]
            mapping_result['equivalence'] = 'equivalent'
        
        if format == 'json':
            console.print_json(json.dumps(mapping_result, indent=2))
        else:
            display_mapping_result(mapping_result)
    
    try:
        asyncio.run(map_async())
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


def display_mapping_result(result: Dict[str, Any]):
    """Display code mapping result"""
    source = result['source']
    target = result['target']
    equivalence = result['equivalence']
    
    # Source panel
    source_content = f"""
[bold]Code:[/bold] {source.get('code', '')}
[bold]Display:[/bold] {source.get('display', '')}
[bold]System:[/bold] {source.get('system', '')}
[bold]Definition:[/bold] {source.get('definition', '')[:200]}...
    """
    console.print(Panel(source_content.strip(), title="Source Code", border_style="green"))
    
    # Mapping arrow
    equivalence_style = {
        'equivalent': 'green',
        'wider': 'yellow', 
        'narrower': 'yellow',
        'unmatched': 'red'
    }
    arrow_style = equivalence_style.get(equivalence, 'white')
    console.print(f"\n{'':>20} [{arrow_style}]↓ {equivalence.upper()} ↓[/{arrow_style}]\n")
    
    # Target panel
    if target:
        target_content = f"""
[bold]Code:[/bold] {target.get('code', '')}
[bold]Display:[/bold] {target.get('display', '')}
[bold]System:[/bold] {target.get('system', '')}
        """
        console.print(Panel(target_content.strip(), title="Target Code", border_style="blue"))
    else:
        console.print(Panel("[red]No mapping found[/red]", title="Target Code", border_style="red"))


@cli.command()
@click.option('--patient-id', '-p', required=True, help='Patient ID')
@click.option('--codes', '-c', required=True, help='Comma-separated list of codes')
@click.option('--encounter-id', help='Encounter ID (auto-generated if not provided)')
@click.option('--output', '-o', help='Output file path')
@click.option('--format', '-f', type=click.Choice(['json', 'xml']), 
              default='json', help='Bundle format')
def bundle(patient_id: str, codes: str, encounter_id: Optional[str], output: Optional[str], format: str):
    """Generate FHIR Bundle with dual-coded conditions"""
    async def bundle_async():
        # Initialize FHIR generator
        fhir_gen = FHIRGenerator(settings)
        
        # Parse codes
        code_list = [code.strip() for code in codes.split(',')]
        
        with Progress() as progress:
            task = progress.add_task("Generating FHIR Bundle...", total=100)
            
            # Create mock bundle data
            bundle_data = {
                'resourceType': 'Bundle',
                'type': 'transaction',
                'entry': []
            }
            
            progress.update(task, advance=50)
            
            # Add Patient resource
            patient_resource = {
                'resourceType': 'Patient',
                'id': patient_id,
                'meta': {
                    'lastUpdated': '2024-01-01T12:00:00Z'
                }
            }
            bundle_data['entry'].append({
                'resource': patient_resource,
                'request': {
                    'method': 'POST',
                    'url': 'Patient'
                }
            })
            
            # Add Condition resources for each code
            for i, code in enumerate(code_list):
                condition = {
                    'resourceType': 'Condition',
                    'id': f'condition-{i+1}',
                    'subject': {
                        'reference': f'Patient/{patient_id}'
                    },
                    'code': {
                        'coding': [
                            {
                                'system': 'http://terminology.hl7.org/CodeSystem/namaste-disorders',
                                'code': code,
                                'display': f'Condition {code}'
                            }
                        ]
                    },
                    'clinicalStatus': {
                        'coding': [
                            {
                                'system': 'http://terminology.hl7.org/CodeSystem/condition-clinical',
                                'code': 'active'
                            }
                        ]
                    }
                }
                
                bundle_data['entry'].append({
                    'resource': condition,
                    'request': {
                        'method': 'POST',
                        'url': 'Condition'
                    }
                })
            
            progress.update(task, advance=50)
        
        # Output bundle
        if output:
            output_path = Path(output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(bundle_data, f, indent=2)
            
            console.print(f"[green]Bundle saved to {output_path}[/green]")
        else:
            console.print_json(json.dumps(bundle_data, indent=2))
    
    try:
        asyncio.run(bundle_async())
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.option('--system', type=click.Choice(['namaste', 'icd11']), 
              default='namaste', help='System to show statistics for')
def stats(system: str):
    """Show terminology statistics"""
    async def stats_async():
        if system == 'namaste':
            proc = NAMASTEProcessor(settings)
            categories = await proc.get_categories()
            
            table = Table(title="NAMASTE Categories")
            table.add_column("Category", style="cyan")
            table.add_column("System", style="green") 
            table.add_column("Code Count", justify="right", style="magenta")
            
            total_codes = 0
            for cat in categories:
                table.add_row(cat['category'], cat['system'], str(cat['code_count']))
                total_codes += cat['code_count']
            
            console.print(table)
            console.print(f"\n[green]Total NAMASTE codes: {total_codes}[/green]")
            
        else:
            sync = ICD11Synchronizer(settings)
            status = await sync.get_sync_status()
            
            table = Table(title="ICD-11 TM2 Status")
            table.add_column("Property", style="cyan")
            table.add_column("Value", style="white")
            
            table.add_row("Cache Exists", "✓" if status.get('cache_exists') else "✗")
            table.add_row("API Configured", "✓" if status.get('api_configured') else "✗") 
            table.add_row("Total Concepts", str(status.get('total_concepts', 0)))
            table.add_row("Last Sync", status.get('last_sync', 'Never'))
            table.add_row("Data Source", status.get('data_source', 'Unknown'))
            
            console.print(table)
    
    try:
        asyncio.run(stats_async())
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
def sync():
    """Synchronize ICD-11 TM2 data"""
    async def sync_async():
        console.print("[yellow]Starting ICD-11 TM2 synchronization...[/yellow]")
        
        with Progress() as progress:
            task = progress.add_task("Syncing...", total=100)
            
            sync = ICD11Synchronizer(settings)
            success = await sync.sync_tm2_codes()
            
            progress.update(task, advance=100)
        
        if success:
            console.print("[green]✓ ICD-11 TM2 synchronization completed successfully[/green]")
        else:
            console.print("[red]✗ ICD-11 TM2 synchronization failed[/red]")
    
    try:
        asyncio.run(sync_async())
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.option('--url', default='http://localhost:8000', help='Service URL')
@click.option('--username', prompt=True, help='Username')
@click.option('--password', prompt=True, hide_input=True, help='Password')
def test(url: str, username: str, password: str):
    """Test connection to the terminology service"""
    async def test_async():
        try:
            async with httpx.AsyncClient() as client:
                # Test health endpoint
                console.print("[yellow]Testing health endpoint...[/yellow]")
                health_response = await client.get(f"{url}/health")
                
                if health_response.status_code == 200:
                    console.print("[green]✓ Health check passed[/green]")
                    console.print_json(health_response.text)
                else:
                    console.print(f"[red]✗ Health check failed: {health_response.status_code}[/red]")
                    return
                
                # Test authentication
                console.print("[yellow]Testing authentication...[/yellow]")
                auth_data = {
                    'username': username,
                    'password': password
                }
                
                auth_response = await client.post(f"{url}/auth/token", data=auth_data)
                
                if auth_response.status_code == 200:
                    console.print("[green]✓ Authentication successful[/green]")
                    token_data = auth_response.json()
                    console.print(f"Access token: {token_data.get('access_token', '')[:20]}...")
                else:
                    console.print(f"[red]✗ Authentication failed: {auth_response.status_code}[/red]")
                    console.print(auth_response.text)
                
        except Exception as e:
            console.print(f"[red]Connection error: {e}[/red]")
    
    try:
        asyncio.run(test_async())
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


if __name__ == '__main__':
    cli()
