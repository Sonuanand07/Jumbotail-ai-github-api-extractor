"""
Schema Parser Module
Extracts and generates request/response schemas from source code.
"""

import os
import re
import json
from typing import Dict, Any, List, Optional
from pathlib import Path


class SchemaParser:
    """Parses source code to extract request/response schemas."""
    
    def __init__(self, config: dict):
        self.config = config
        self.schema_definitions = {}
        
    def parse_schemas(self, repo_path: str, endpoints: List) -> Dict[str, Any]:
        """
        Parse and generate schemas for all endpoints.
        
        Args:
            repo_path: Path to repository
            endpoints: List of extracted API endpoints
            
        Returns:
            Dict containing schemas for all endpoints
        """
        schemas = {
            'components': {
                'schemas': {},
                'parameters': {},
                'requestBodies': {},
                'responses': {}
            },
            'paths': {}
        }
        
        # Collect all schema definitions from source files
        self._collect_schema_definitions(repo_path)
        
        # Generate schemas for each endpoint
        for endpoint in endpoints:
            path_key = f"{endpoint.method.lower()}{endpoint.path}"
            
            schemas['paths'][path_key] = {
                'endpoint': {
                    'method': endpoint.method,
                    'path': endpoint.path,
                    'handler': endpoint.handler,
                    'file': endpoint.file,
                    'line': endpoint.line_number
                },
                'parameters': self._generate_parameters(endpoint),
                'requestBody': self._generate_request_body(endpoint),
                'responses': self._generate_responses(endpoint)
            }
        
        return schemas
    
    def _collect_schema_definitions(self, repo_path: str):
        """Collect schema definitions from the source code."""
        
        # Common schema files to look for
        schema_files = [
            'schemas.js', 'schemas.ts', 'models.js', 'models.ts',
            'dto.js', 'dto.ts', 'types.js', 'types.ts'
        ]
        
        for root, dirs, files in os.walk(repo_path):
            # Skip excluded directories
            dirs[:] = [d for d in dirs if d not in ['node_modules', '.git', 'dist']]
            
            for file in files:
                if file in schema_files or any(pattern in file.lower() for pattern in ['schema', 'model', 'type', 'dto']):
                    file_path = os.path.join(root, file)
                    self._parse_schema_file(file_path)
    
    def _parse_schema_file(self, file_path: str):
        """Parse a schema file to extract definitions."""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                
            # Look for TypeScript interfaces
            interfaces = re.findall(
                r'interface\s+(\w+)\s*\{([^}]+)\}',
                content,
                re.MULTILINE | re.DOTALL
            )
            
            for name, body in interfaces:
                schema = self._parse_interface_body(body)
                self.schema_definitions[name] = schema
            
            # Look for class definitions
            classes = re.findall(
                r'class\s+(\w+)(?:\s+extends\s+\w+)?(?:\s+implements\s+[\w,\s]+)?\s*\{([^}]+(?:\{[^}]+\}[^}]*)*)\}',
                content,
                re.MULTILINE | re.DOTALL
            )
            
            for name, body in classes:
                schema = self._parse_class_body(body)
                self.schema_definitions[name] = schema
                
            # Look for JSDoc comments with @typedef
            typedefs = re.findall(
                r'/\*\*\s*\n\s*\*\s*@typedef\s+\{([^}]+)\}\s*(\w+)\s*\n\s*\*/\s*\n(?:type\s+(\w+)\s*=\s*\{([^}]+)\})?',
                content,
                re.MULTILINE
            )
            
            for type_def in typedefs:
                if len(type_def) >= 2:
                    self.schema_definitions[type_def[1]] = {
                        'type': type_def[0],
                        'description': f"Defined in {os.path.basename(file_path)}"
                    }
                    
        except Exception as e:
            pass  # Silently handle errors for optional schema collection
    
    def _parse_interface_body(self, body: str) -> Dict[str, Any]:
        """Parse TypeScript interface body."""
        properties = {}
        
        # Match property definitions
        prop_pattern = re.compile(r'(\w+)(?:\?)?:\s*([^;]+);')
        
        for match in prop_pattern.finditer(body):
            prop_name = match.group(1)
            prop_type = match.group(2).strip()
            
            properties[prop_name] = self._map_type(prop_type)
        
        return {
            'type': 'object',
            'properties': properties
        }
    
    def _parse_class_body(self, body: str) -> Dict[str, Any]:
        """Parse class body to extract properties."""
        properties = {}
        
        # Match constructor parameters
        constructor = re.search(r'constructor\s*\(([^)]*)\)', body)
        if constructor:
            params = constructor.group(1)
            param_pattern = re.compile(r'(\w+)(?:\?)?:\s*([^,]+)')
            
            for match in param_pattern.finditer(params):
                prop_name = match.group(1)
                prop_type = match.group(2).strip()
                
                properties[prop_name] = self._map_type(prop_type)
        
        # Match property declarations
        prop_pattern = re.compile(r'(private|public|protected)?\s*(\w+)(?:\?)?:\s*([^;=]+)')
        
        for match in prop_pattern.finditer(body):
            prop_name = match.group(2)
            prop_type = match.group(3).strip()
            
            if prop_name not in properties:
                properties[prop_name] = self._map_type(prop_type)
        
        return {
            'type': 'object',
            'properties': properties
        }
    
    def _map_type(self, type_str: str) -> Dict[str, Any]:
        """Map TypeScript type to JSON Schema type."""
        type_str = type_str.strip()
        
        # Handle array types
        if '[]' in type_str:
            return {
                'type': 'array',
                'items': self._map_type(type_str.replace('[]', ''))
            }
        
        # Handle union types
        if '|' in type_str:
            types = [self._map_type(t.strip()) for t in type_str.split('|')]
            return {
                'oneOf': types
            }
        
        # Handle generic types (e.g., Array<string>)
        if type_str.startswith('Array<'):
            inner_type = type_str.replace('Array<', '').replace('>', '')
            return {
                'type': 'array',
                'items': self._map_type(inner_type)
            }
        
        # Handle Promise<T>
        if type_str.startswith('Promise<'):
            inner_type = type_str.replace('Promise<', '').replace('>', '')
            return self._map_type(inner_type)
        
        # Handle Map<K, V>
        if type_str.startswith('Map<'):
            return {
                'type': 'object',
                'additionalProperties': True
            }
        
        # Simple type mapping
        type_mappings = {
            'string': 'string',
            'number': 'number',
            'boolean': 'boolean',
            'object': 'object',
            'any': {},
            'void': {},
            'null': {'type': 'null'},
            'undefined': {},
            'Date': {'type': 'string', 'format': 'date-time'},
            'Buffer': {'type': 'string', 'format': 'binary'},
            'any[]': {'type': 'array'},
            'object[]': {'type': 'array', 'items': {'type': 'object'}},
            'string[]': {'type': 'array', 'items': {'type': 'string'}},
            'number[]': {'type': 'array', 'items': {'type': 'number'}},
            'boolean[]': {'type': 'array', 'items': {'type': 'boolean'}},
        }
        
        if type_str.lower() in type_mappings:
            return type_mappings[type_str.lower()]
        
        # Check if it's a known schema definition
        if type_str in self.schema_definitions:
            return {'$ref': f'#/components/schemas/{type_str}'}
        
        # Default to string with description
        return {
            'type': 'string',
            'description': f'Unknown type: {type_str}'
        }
    
    def _generate_parameters(self, endpoint) -> List[Dict[str, Any]]:
        """Generate parameter definitions for an endpoint."""
        parameters = []
        
        for param in endpoint.parameters:
            param_def = {
                'name': param.get('name', 'param'),
                'in': param.get('in', 'path'),
                'required': param.get('required', True),
                'schema': {
                    'type': param.get('type', 'string')
                }
            }
            
            parameters.append(param_def)
        
        # Add common parameters if not present
        has_pagination = any(p.get('name') in ['page', 'limit', 'offset'] for p in parameters)
        
        if not has_pagination and any(tag in endpoint.tags for tag in ['API', 'Products']):
            parameters.extend([
                {
                    'name': 'page',
                    'in': 'query',
                    'required': False,
                    'schema': {'type': 'integer', 'default': 1}
                },
                {
                    'name': 'limit',
                    'in': 'query',
                    'required': False,
                    'schema': {'type': 'integer', 'default': 10}
                }
            ])
        
        return parameters
    
    def _generate_request_body(self, endpoint) -> Optional[Dict[str, Any]]:
        """Generate request body schema for an endpoint."""
        
        # Check for body parameter
        body_param = next((p for p in endpoint.parameters if p.get('in') == 'body'), None)
        
        if body_param:
            # Try to infer schema from handler or file
            return {
                'description': f'Request body for {endpoint.method} {endpoint.path}',
                'required': body_param.get('required', False),
                'content': {
                    'application/json': {
                        'schema': self._infer_schema_from_path(endpoint.file, endpoint.handler)
                    }
                }
            }
        
        # POST, PUT, PATCH typically have request bodies
        if endpoint.method.upper() in ['POST', 'PUT', 'PATCH']:
            # Generate a generic schema based on path
            return {
                'description': f'Request body for {endpoint.method} {endpoint.path}',
                'required': True,
                'content': {
                    'application/json': {
                        'schema': self._generate_generic_schema(endpoint.path)
                    }
                }
            }
        
        return None
    
    def _infer_schema_from_path(self, file_path: str, handler: str) -> Dict[str, Any]:
        """Try to infer schema from file path and handler name."""
        
        # Look up known schemas based on handler name
        handler_schema_map = {
            'create': {'type': 'object', 'properties': {}},
            'update': {'type': 'object', 'properties': {}},
            'login': {
                'type': 'object',
                'properties': {
                    'email': {'type': 'string', 'format': 'email'},
                    'password': {'type': 'string', 'format': 'password'}
                },
                'required': ['email', 'password']
            },
            'register': {
                'type': 'object',
                'properties': {
                    'email': {'type': 'string', 'format': 'email'},
                    'password': {'type': 'string', 'format': 'password'},
                    'passwordRepeat': {'type': 'string', 'format': 'password'}
                },
                'required': ['email', 'password', 'passwordRepeat']
            }
        }
        
        for key, schema in handler_schema_map.items():
            if key in handler.lower():
                return schema
        
        # Check for matching schema in definitions
        for name, schema in self.schema_definitions.items():
            if name.lower() in handler.lower() or handler.lower() in name.lower():
                return {'$ref': f'#/components/schemas/{name}'}
        
        return {'type': 'object', 'properties': {}}
    
    def _generate_generic_schema(self, path: str) -> Dict[str, Any]:
        """Generate a generic schema based on path."""
        
        # Parse path to guess data model
        path_parts = [p for p in path.split('/') if p]
        
        schema = {
            'type': 'object',
            'properties': {}
        }
        
        # Common field patterns based on path
        for part in path_parts:
            if part.lower() in ['user', 'customer', 'profile']:
                schema['properties'].update({
                    'email': {'type': 'string', 'format': 'email'},
                    'password': {'type': 'string', 'format': 'password'}
                })
                schema['required'] = ['email', 'password']
                break
            elif part.lower() in ['product', 'item']:
                schema['properties'].update({
                    'name': {'type': 'string'},
                    'price': {'type': 'number'},
                    'description': {'type': 'string'}
                })
                break
            elif part.lower() in ['basket', 'cart']:
                schema['properties'].update({
                    'productId': {'type': 'integer'},
                    'quantity': {'type': 'integer', 'minimum': 1}
                })
                schema['required'] = ['productId', 'quantity']
                break
        
        return schema
    
    def _generate_responses(self, endpoint) -> Dict[str, Any]:
        """Generate response schemas for an endpoint."""
        
        responses = {}
        
        # Success response (200/201)
        if endpoint.method.upper() == 'POST':
            responses['201'] = {
                'description': 'Created',
                'content': {
                    'application/json': {
                        'schema': self._generate_success_schema(endpoint, 'created')
                    }
                }
            }
        else:
            responses['200'] = {
                'description': 'Success',
                'content': {
                    'application/json': {
                        'schema': self._generate_success_schema(endpoint, 'data')
                    }
                }
            }
        
        # Common error responses
        responses['400'] = {
            'description': 'Bad Request - Invalid input parameters',
            'content': {
                'application/json': {
                    'schema': {
                        'type': 'object',
                        'properties': {
                            'error': {'type': 'string'},
                            'message': {'type': 'string'}
                        }
                    }
                }
            }
        }
        
        responses['401'] = {
            'description': 'Unauthorized - Authentication required',
            'content': {
                'application/json': {
                    'schema': {
                        'type': 'object',
                        'properties': {
                            'error': {'type': 'string'},
                            'message': {'type': 'string'}
                        }
                    }
                }
            }
        }
        
        responses['403'] = {
            'description': 'Forbidden - Insufficient permissions',
            'content': {
                'application/json': {
                    'schema': {
                        'type': 'object',
                        'properties': {
                            'error': {'type': 'string'},
                            'message': {'type': 'string'}
                        }
                    }
                }
            }
        }
        
        responses['404'] = {
            'description': 'Not Found - Resource does not exist',
            'content': {
                'application/json': {
                    'schema': {
                        'type': 'object',
                        'properties': {
                            'error': {'type': 'string'},
                            'message': {'type': 'string'}
                        }
                    }
                }
            }
        }
        
        responses['500'] = {
            'description': 'Internal Server Error',
            'content': {
                'application/json': {
                    'schema': {
                        'type': 'object',
                        'properties': {
                            'error': {'type': 'string'},
                            'message': {'type': 'string'}
                        }
                    }
                }
            }
        }
        
        return responses
    
    def _generate_success_schema(self, endpoint, data_type: str) -> Dict[str, Any]:
        """Generate success response schema."""
        
        # Check path for data type hints
        path = endpoint.path.lower()
        
        if 'user' in path or 'auth' in path:
            return {
                'type': 'object',
                'properties': {
                    'status': {'type': 'string'},
                    'data': {
                        'type': 'object',
                        'properties': {
                            'id': {'type': 'integer'},
                            'email': {'type': 'string', 'format': 'email'},
                            'role': {'type': 'string'}
                        }
                    }
                }
            }
        elif 'product' in path or 'item' in path:
            return {
                'type': 'object',
                'properties': {
                    'status': {'type': 'string'},
                    'data': {
                        'type': 'array',
                        'items': {
                            'type': 'object',
                            'properties': {
                                'id': {'type': 'integer'},
                                'name': {'type': 'string'},
                                'price': {'type': 'number'}
                            }
                        }
                    }
                }
            }
        elif 'basket' in path or 'cart' in path:
            return {
                'type': 'object',
                'properties': {
                    'status': {'type': 'string'},
                    'data': {
                        'type': 'object',
                        'properties': {
                            'id': {'type': 'integer'},
                            'products': {'type': 'array'},
                            'total': {'type': 'number'}
                        }
                    }
                }
            }
        else:
            # Generic success response
            return {
                'type': 'object',
                'properties': {
                    'status': {'type': 'string'},
                    'data': {'type': 'object'}
                }
            }

