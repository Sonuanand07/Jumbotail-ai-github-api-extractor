"""
API Endpoint Extraction Module
Analyzes source code to extract API endpoints and their definitions.
"""

import os
import re
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class APIEndpoint:
    """Represents a single API endpoint."""
    method: str
    path: str
    handler: str
    file: str
    line_number: int
    middleware: List[str]
    parameters: List[Dict[str, Any]]
    request_body: Optional[Dict[str, Any]] = None
    response: Optional[Dict[str, Any]] = None
    description: str = ""
    tags: List[str] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


class APIExtractor:
    """Extracts API endpoints from source code files."""
    
    def __init__(self, config: dict):
        self.config = config
        self.extraction_config = config.get('extraction', {})
        self.route_patterns = self.extraction_config.get('route_patterns', ['*.js', '*.ts'])
        self.exclude_dirs = self.extraction_config.get('exclude_dirs', ['node_modules', '.git'])
        self.route_keywords = self.extraction_config.get('route_keywords', [])
        
        # Compiled regex patterns for route detection
        self._compile_patterns()
        
    def _compile_patterns(self):
        """Compile regex patterns for API endpoint detection."""
        
        # Express.js route patterns
        self.express_patterns = [
            # app.get/path/... or router.get/path/...
            re.compile(r'''(?:app|router)\.(get|post|put|delete|patch|options|head)\s*\(\s*['"`]([^'"`]+)['"`]'''),
            
            # router.route('/path').get/post/...
            re.compile(r'''router\.route\s*\(\s*['"`]([^'"`]+)['"`]\s*\)\.(get|post|put|delete|patch)'''),
            
            # @Get('/path'), @Post('/path') annotations
            re.compile(r'''@(Get|Post|Put|Delete|Patch|Options)\s*\(\s*['"`]([^'"`]+)['"`]'''),
            
            # app.use('/path', router)
            re.compile(r'''app\.use\s*\(\s*['"`]([^'"`]+)['"`]\s*,\s*(\w+)'''),
            
            # router.use('/path', ...)
            re.compile(r'''router\.use\s*\(\s*['"`]([^'"`]+)['"`]'''),
        ]
        
        # Parameter extraction patterns
        self.param_patterns = [
            # :param or {param} in path
            re.compile(r'''[:{](\w+)[}]'''),
            
            # req.params, req.query, req.body
            re.compile(r'''req\.(params|query|body|headers|cookies)\.(\w+)'''),
            
            # @Param in TypeScript
            re.compile(r'''@Param\s*\(\s*['"`]([^'"`]+)['"`]'''),
            
            # @RequestBody
            re.compile(r'''@RequestBody\s*(?:\{([^}]+)\})?'''),
            
            # @QueryParam
            re.compile(r'''@QueryParam\s*\(\s*['"`]([^'"`]+)['"`]'''),
        ]
        
        # Middleware patterns
        self.middleware_patterns = [
            # app.get('/path', middleware, handler)
            re.compile(r'''(?:app|router)\.(?:get|post|put|delete|patch)\s*\(\s*['"`]([^'"`]+)['"`]\s*,\s*([^\s,]+)'''),
            
            # express.json(), express.urlencoded(), etc.
            re.compile(r'''express\.(json|urlencoded|text|raw)\s*\(\s*\)'''),
        ]
        
    def should_scan_file(self, file_path: str) -> bool:
        """Check if file should be scanned."""
        # Check exclude directories
        for exclude_dir in self.exclude_dirs:
            if exclude_dir in file_path:
                return False
        
        # Check file extension
        _, ext = os.path.splitext(file_path)
        allowed_exts = ['.js', '.ts', '.jsx', '.tsx', '.mjs', '.cjs']
        
        if ext not in allowed_exts:
            return False
        
        return True
    
    def extract_endpoints(self, repo_path: str) -> List[APIEndpoint]:
        """
        Extract all API endpoints from repository.
        
        Args:
            repo_path: Path to cloned repository
            
        Returns:
            List of APIEndpoint objects
        """
        endpoints = []
        
        # Walk through all files
        for root, dirs, files in os.walk(repo_path):
            # Skip excluded directories
            dirs[:] = [d for d in dirs if d not in self.exclude_dirs]
            
            for file in files:
                file_path = os.path.join(root, file)
                
                if not self.should_scan_file(file_path):
                    continue
                
                # Extract endpoints from file
                file_endpoints = self._extract_from_file(file_path, repo_path)
                endpoints.extend(file_endpoints)
        
        return endpoints
    
    def _extract_from_file(self, file_path: str, repo_path: str) -> List[APIEndpoint]:
        """Extract endpoints from a single file."""
        endpoints = []
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                lines = content.split('\n')
        except Exception as e:
            print(f"Error reading file {file_path}: {e}")
            return endpoints
        
        # Get relative path for reporting
        rel_path = os.path.relpath(file_path, repo_path)
        
        # Extract Express.js routes
        for line_num, line in enumerate(lines, start=1):
            # Skip comments
            if line.strip().startswith('//') or line.strip().startswith('*'):
                continue
            
            # Try each pattern
            for pattern in self.express_patterns:
                matches = pattern.findall(line)
                for match in matches:
                    if isinstance(match, tuple):
                        if len(match) >= 2:
                            method = match[0].lower() if len(match) == 2 else match[1].lower()
                            path = match[1] if len(match) == 2 else match[0]
                        else:
                            continue
                    else:
                        continue
                    
                    # Extract handler function
                    handler = self._extract_handler(line, line_num)
                    
                    # Extract middleware
                    middleware = self._extract_middleware(line)
                    
                    # Extract parameters
                    parameters = self._extract_parameters(line)
                    
                    # Create endpoint object
                    endpoint = APIEndpoint(
                        method=method.upper(),
                        path=self._normalize_path(path),
                        handler=handler,
                        file=rel_path,
                        line_number=line_num,
                        middleware=middleware,
                        parameters=parameters,
                        tags=self._detect_tags(rel_path)
                    )
                    
                    endpoints.append(endpoint)
        
        return endpoints
    
    def _extract_handler(self, line: str, line_num: int) -> str:
        """Extract handler function name from route line."""
        # Look for function name after route definition
        patterns = [
            re.compile(r'''\)\s*,\s*(\w+)\s*(?:\(|;)'''),
            re.compile(r'''(?:app|router)\.(?:get|post|put|delete|patch)\s*\([^,]+,\s*(\w+)'''),
        ]
        
        for pattern in patterns:
            match = pattern.search(line)
            if match:
                return match.group(1)
        
        return f"handler_{line_num}"
    
    def _extract_middleware(self, line: str) -> List[str]:
        """Extract middleware from route line."""
        middleware = []
        
        # Common middleware patterns
        middleware_names = [
            'auth', 'authenticate', 'login', 'admin', 'jwt', 
            'bodyParser', 'json', 'urlencoded', 'cors',
            'validate', 'sanitize', 'rateLimit', 'logger'
        ]
        
        for mw in middleware_names:
            if mw.lower() in line.lower():
                middleware.append(mw)
        
        return middleware
    
    def _extract_parameters(self, line: str) -> List[Dict[str, Any]]:
        """Extract parameters from route line."""
        parameters = []
        
        # Extract path parameters
        path_params = re.findall(r'[:{](\w+)[}]', line)
        for param in path_params:
            parameters.append({
                'name': param,
                'in': 'path',
                'required': True,
                'type': 'string'
            })
        
        # Extract query parameters
        if 'query' in line.lower() or 'req.query' in line.lower():
            parameters.append({
                'name': 'query',
                'in': 'query',
                'required': False,
                'type': 'object'
            })
        
        # Extract body
        if 'body' in line.lower() or 'req.body' in line.lower():
            parameters.append({
                'name': 'body',
                'in': 'body',
                'required': False,
                'type': 'object'
            })
        
        return parameters
    
    def _normalize_path(self, path: str) -> str:
        """Normalize API path."""
        # Remove quotes
        path = path.strip('\'"`')
        
        # Add leading slash if missing
        if not path.startswith('/'):
            path = '/' + path
        
        return path
    
    def _detect_tags(self, file_path: str) -> List[str]:
        """Detect tags based on file path."""
        tags = []
        
        path_lower = file_path.lower()
        
        # Detect API category from path
        if 'api' in path_lower:
            tags.append('API')
        if 'rest' in path_lower:
            tags.append('REST')
        if 'user' in path_lower or 'auth' in path_lower:
            tags.append('Authentication')
        if 'admin' in path_lower:
            tags.append('Admin')
        if 'product' in path_lower or 'item' in path_lower:
            tags.append('Products')
        if 'basket' in path_lower or 'cart' in path_lower:
            tags.append('Basket')
        if 'order' in path_lower:
            tags.append('Orders')
        if 'feedback' in path_lower or 'review' in path_lower:
            tags.append('Feedback')
        if 'challenge' in path_lower:
            tags.append('Challenges')
        if 'file' in path_lower:
            tags.append('File')
            
        return tags
    
    def get_unique_endpoints(self, endpoints: List[APIEndpoint]) -> List[APIEndpoint]:
        """Remove duplicate endpoints."""
        seen = set()
        unique_endpoints = []
        
        for endpoint in endpoints:
            key = (endpoint.method, endpoint.path)
            if key not in seen:
                seen.add(key)
                unique_endpoints.append(endpoint)
        
        return unique_endpoints

