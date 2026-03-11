"""
Main entry point for GitHub API Extractor.
Coordinates all modules to extract API endpoints and schemas from GitHub repositories.
"""

import os
import sys
import yaml
from pathlib import Path

# Import modules
from clone_repo import RepoCloner
from api_extractor import APIExtractor
from schema_parser import SchemaParser
from output_generator import OutputGenerator


class GitHubAPIExtractor:
    """Main class that orchestrates the API extraction process."""
    
    def __init__(self, config_path: str = None):
        """Initialize the extractor with configuration."""
        
        # Load configuration
        if config_path is None:
            config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'config.yaml')
        
        self.config = self._load_config(config_path)
        
        # Initialize modules
        self.cloner = RepoCloner(self.config)
        self.extractor = APIExtractor(self.config)
        self.parser = SchemaParser(self.config)
        self.generator = OutputGenerator(self.config)
        
    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file."""
        
        config_path = os.path.abspath(config_path)
        
        if not os.path.exists(config_path):
            print(f"Warning: Config file not found at {config_path}, using defaults")
            return self._get_default_config()
        
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        return config
    
    def _get_default_config(self) -> dict:
        """Return default configuration."""
        
        return {
            'github': {
                'token': '',
                'default_branch': 'master'
            },
            'extraction': {
                'route_patterns': ['*.js', '*.ts'],
                'exclude_dirs': ['node_modules', '.git', 'dist', 'build'],
                'route_keywords': ['app.get', 'app.post', 'router.get', 'router.post']
            },
            'output': {
                'format': 'json',
                'directory': 'output',
                'include_stats': True
            },
            'clone': {
                'repo_dir': 'juice-shop-repo',
                'shallow': True
            }
        }
    
    def extract(self, github_url: str, repo_name: str = None) -> dict:
        """
        Main method to extract APIs and schemas from a GitHub repository.
        
        Args:
            github_url: URL of the GitHub repository
            repo_name: Optional name for the repository
            
        Returns:
            Dictionary containing extracted API data
        """
        
        print("="*60)
        print("GitHub API Extractor")
        print("="*60)
        
        # Step 1: Clone repository
        print("\n[1/4] Cloning repository...")
        try:
            repo_path = self.cloner.clone(github_url)
            print(f"✓ Repository cloned to: {repo_path}")
        except Exception as e:
            print(f"✗ Error cloning repository: {e}")
            sys.exit(1)
        
        # Extract repo name if not provided
        if repo_name is None:
            repo_name = github_url.split('/')[-1].replace('.git', '')
        
        # Step 2: Extract API endpoints
        print("\n[2/4] Extracting API endpoints...")
        try:
            endpoints = self.extractor.extract_endpoints(repo_path)
            print(f"✓ Found {len(endpoints)} API endpoints")
        except Exception as e:
            print(f"✗ Error extracting endpoints: {e}")
            sys.exit(1)
        
        # Step 3: Generate schemas
        print("\n[3/4] Generating schemas...")
        try:
            schemas = self.parser.parse_schemas(repo_path, endpoints)
            print(f"✓ Generated schemas for endpoints")
        except Exception as e:
            print(f"✗ Error generating schemas: {e}")
            schemas = {'components': {'schemas': {}, 'parameters': {}}}
        
        # Step 4: Generate output
        print("\n[4/4] Generating output...")
        try:
            output = self.generator.generate_output(endpoints, schemas, repo_name)
            
            # Save JSON
            json_path = self.generator.save_json(output)
            print(f"✓ Saved JSON to: {json_path}")
            
            # Save YAML
            yaml_path = self.generator.save_yaml(output)
            print(f"✓ Saved YAML to: {yaml_path}")
            
            # Save OpenAPI spec
            openapi_path = self.generator.save_openapi(endpoints, schemas, repo_name)
            print(f"✓ Saved OpenAPI spec to: {openapi_path}")
            
        except Exception as e:
            print(f"✗ Error generating output: {e}")
            sys.exit(1)
        
        # Print summary
        self.generator.print_summary(output)
        
        return output


def main():
    """CLI entry point."""
    
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Extract API endpoints and schemas from GitHub repositories'
    )
    
    parser.add_argument(
        'github_url',
        help='GitHub repository URL (e.g., https://github.com/juice-shop/juice-shop)'
    )
    
    parser.add_argument(
        '-c', '--config',
        help='Path to configuration file',
        default=None
    )
    
    parser.add_argument(
        '-n', '--name',
        help='Repository name for output',
        default=None
    )
    
    parser.add_argument(
        '-t', '--token',
        help='GitHub Personal Access Token (for private repos)',
        default=None
    )
    
    args = parser.parse_args()
    
    # Create extractor
    extractor = GitHubAPIExtractor(config_path=args.config)
    
    # Override token if provided
    if args.token:
        extractor.config['github']['token'] = args.token
    
    # Run extraction
    result = extractor.extract(args.github_url, repo_name=args.name)
    
    return result


if __name__ == '__main__':
    main()

