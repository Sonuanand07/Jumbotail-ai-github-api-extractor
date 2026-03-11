"""
Output Generator Module
Generates output files in various formats (JSON, YAML, OpenAPI).
"""

import os
import json
import yaml
from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path


class OutputGenerator:
    """Generates output files from extracted API data."""
    
    def __init__(self, config: dict):
        self.config = config
        self.output_config = config.get('output', {})
        self.output_dir = self.output_config.get('directory', 'output')
        
    def generate_output(
        self, 
        endpoints: List, 
        schemas: Dict[str, Any],
        repo_name: str = "repository"
    ) -> Dict[str, Any]:
        """
        Generate complete output with endpoints and schemas.
        
        Args:
            endpoints: List of extracted API endpoints
            schemas: Generated schemas
            repo_name: Name of the repository
            
        Returns:
            Complete output data
        """
        
        # Generate summary statistics
        stats = self._generate_statistics(endpoints)
        
        # Build output structure
        output = {
            'metadata': {
                'repository': repo_name,
                'generated_at': datetime.now().isoformat(),
                'total_endpoints': stats['total'],
                'statistics': stats
            },
            'endpoints': [ep.to_dict() for ep in endpoints],
            'schemas': schemas
        }
        
        return output
    
    def _generate_statistics(self, endpoints: List) -> Dict[str, Any]:
        """Generate statistics about extracted endpoints."""
        
        stats = {
            'total': len(endpoints),
            'by_method': {},
            'by_tag': {},
            'by_file': {}
        }
        
        # Count by HTTP method
        for ep in endpoints:
            method = ep.method.upper()
            stats['by_method'][method] = stats['by_method'].get(method, 0) + 1
            
            # Count by tag
            for tag in ep.tags:
                stats['by_tag'][tag] = stats['by_tag'].get(tag, 0) + 1
                
            # Count by file
            stats['by_file'][ep.file] = stats['by_file'].get(ep.file, 0) + 1
        
        # Sort by count
        stats['by_method'] = dict(sorted(stats['by_method'].items(), key=lambda x: x[1], reverse=True))
        stats['by_tag'] = dict(sorted(stats['by_tag'].items(), key=lambda x: x[1], reverse=True))
        stats['by_file'] = dict(sorted(stats['by_file'].items(), key=lambda x: x[1], reverse=True))
        
        return stats
    
    def save_json(self, data: Dict[str, Any], filename: str = None) -> str:
        """
        Save data as JSON file.
        
        Args:
            data: Data to save
            filename: Optional custom filename
            
        Returns:
            Path to saved file
        """
        
        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)
        
        if filename is None:
            filename = 'api_extraction_result.json'
        
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        return filepath
    
    def save_yaml(self, data: Dict[str, Any], filename: str = None) -> str:
        """
        Save data as YAML file.
        
        Args:
            data: Data to save
            filename: Optional custom filename
            
        Returns:
            Path to saved file
        """
        
        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)
        
        if filename is None:
            filename = 'api_extraction_result.yaml'
        
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, default_flow_style=False, allow_unicode=True)
        
        return filepath
    
    def save_openapi(self, endpoints: List, schemas: Dict[str, Any], repo_name: str = "API") -> str:
        """
        Generate OpenAPI/Swagger specification.
        
        Args:
            endpoints: List of API endpoints
            schemas: Generated schemas
            repo_name: API name
            
        Returns:
            Path to saved OpenAPI file
        """
        
        # Build OpenAPI specification
        openapi_spec = {
            'openapi': '3.0.0',
            'info': {
                'title': f'{repo_name} API',
                'description': f'Auto-generated API documentation for {repo_name}',
                'version': '1.0.0',
                'generated': datetime.now().isoformat()
            },
            'servers': [
                {
                    'url': 'http://localhost:3000',
                    'description': 'Local development server'
                }
            ],
            'paths': {},
            'components': {
                'schemas': schemas.get('components', {}).get('schemas', {}),
                'parameters': schemas.get('components', {}).get('parameters', {}),
                'securitySchemes': {
                    'bearerAuth': {
                        'type': 'http',
                        'scheme': 'bearer',
                        'bearerFormat': 'JWT'
                    },
                    'apiKey': {
                        'type': 'apiKey',
                        'in': 'header',
                        'name': 'Authorization'
                    }
                }
            }
        }
        
        # Convert endpoints to OpenAPI paths
        for ep in endpoints:
            path_key = ep.path
            
            # Ensure path starts with /
            if not path_key.startswith('/'):
                path_key = '/' + path_key
            
            # Replace path parameters {param} with OpenAPI format {param}
            import re
            path_key = re.sub(r':(\w+)', r'{\1}', path_key)
            
            if path_key not in openapi_spec['paths']:
                openapi_spec['paths'][path_key] = {}
            
            # Add operation
            operation = {
                'summary': f'{ep.method} {ep.path}',
                'tags': ep.tags if ep.tags else ['General'],
                'parameters': [],
                'responses': {
                    '200': {
                        'description': 'Successful response'
                    }
                }
            }
            
            # Add parameters
            for param in ep.parameters:
                operation['parameters'].append({
                    'name': param.get('name', 'param'),
                    'in': param.get('in', 'path'),
                    'required': param.get('required', True),
                    'schema': {
                        'type': param.get('type', 'string')
                    }
                })
            
            # Add middleware as security (if detected)
            if ep.middleware:
                auth_middleware = [m for m in ep.middleware if m.lower() in ['auth', 'jwt', 'login']]
                if auth_middleware:
                    operation['security'] = [{'bearerAuth': []}]
            
            openapi_spec['paths'][path_key][ep.method.lower()] = operation
        
        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)
        
        filepath = os.path.join(self.output_dir, 'openapi_spec.json')
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(openapi_spec, f, indent=2, ensure_ascii=False)
        
        return filepath
    
    def print_summary(self, data: Dict[str, Any]):
        """Print summary to console."""
        
        print("\n" + "="*60)
        print("API EXTRACTION COMPLETE")
        print("="*60)
        
        stats = data.get('metadata', {}).get('statistics', {})
        
        print(f"\nRepository: {data.get('metadata', {}).get('repository', 'N/A')}")
        print(f"Generated at: {data.get('metadata', {}).get('generated_at', 'N/A')}")
        print(f"\nTotal Endpoints: {stats.get('total', 0)}")
        
        print("\n--- By HTTP Method ---")
        for method, count in stats.get('by_method', {}).items():
            print(f"  {method}: {count}")
        
        print("\n--- By Category ---")
        for tag, count in stats.get('by_tag', {}).items():
            print(f"  {tag}: {count}")
        
        print("\n--- By File (Top 10) ---")
        files = list(stats.get('by_file', {}).items())[:10]
        for file_path, count in files:
            print(f"  {file_path}: {count}")
        
        print("\n" + "="*60)

