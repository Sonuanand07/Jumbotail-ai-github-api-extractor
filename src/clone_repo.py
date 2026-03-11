"""
Repository cloning module for GitHub API Extractor.
Handles cloning GitHub repositories to local directory.
"""

import os
import re
import shutil
from pathlib import Path
from urllib.parse import urlparse
import requests
from tqdm import tqdm


class RepoCloner:
    """Handles GitHub repository cloning operations."""
    
    def __init__(self, config: dict):
        self.config = config
        self.token = config.get('github', {}).get('token', '')
        self.repo_dir = config.get('clone', {}).get('repo_dir', 'juice-shop-repo')
        self.shallow = config.get('clone', {}).get('shallow', True)
        self.output_dir = config.get('output', {}).get('directory', 'output')
        
    def parse_github_url(self, url: str) -> dict:
        """
        Parse GitHub URL to extract owner and repo name.
        
        Args:
            url: GitHub repository URL
            
        Returns:
            dict: owner and repo name
        """
        # Handle various GitHub URL formats
        patterns = [
            r'github\.com[:/]([^/]+)/([^/.]+)(?:\.git)?/?$',
            r'github\.com/([^/]+)/([^/.]+)(?:\.git)?/?$',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return {
                    'owner': match.group(1),
                    'repo': match.group(2).replace('.git', '')
                }
        
        raise ValueError(f"Invalid GitHub URL: {url}")
    
    def get_default_branch(self, owner: str, repo: str) -> str:
        """
        Get the default branch of a repository using GitHub API.
        
        Args:
            owner: Repository owner
            repo: Repository name
            
        Returns:
            str: Default branch name
        """
        url = f"https://api.github.com/repos/{owner}/{repo}"
        headers = {}
        
        if self.token:
            headers['Authorization'] = f'token {self.token}'
            
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            return response.json().get('default_branch', 'master')
        else:
            print(f"Warning: Could not fetch default branch, using 'master'")
            return 'master'
    
    def clone(self, github_url: str, target_dir: str = None) -> str:
        """
        Clone a GitHub repository.
        
        Args:
            github_url: GitHub repository URL
            target_dir: Optional target directory for cloning
            
        Returns:
            str: Path to cloned repository
        """
        parsed = self.parse_github_url(github_url)
        owner = parsed['owner']
        repo = parsed['repo']
        
        # Determine output directory
        if target_dir:
            clone_path = target_dir
        else:
            clone_path = os.path.join(self.output_dir, self.repo_dir)
        
        # Remove existing directory if it exists
        if os.path.exists(clone_path):
            print(f"Removing existing directory: {clone_path}")
            shutil.rmtree(clone_path)
        
        # Create output directory
        os.makedirs(clone_path, exist_ok=True)
        
        # Build git clone command
        repo_url = f"https://github.com/{owner}/{repo}.git"
        
        if self.token:
            repo_url = f"https://{self.token}@github.com/{owner}/{repo}.git"
        
        # Clone with depth=1 for shallow clone (faster)
        if self.shallow:
            cmd = f'git clone --depth 1 {repo_url} "{clone_path}"'
        else:
            cmd = f'git clone {repo_url} "{clone_path}"'
        
        print(f"Cloning repository: {owner}/{repo}")
        print(f"Clone command: {cmd}")
        
        # Execute git clone
        import subprocess
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            print(f"Error cloning repository: {result.stderr}")
            raise Exception(f"Failed to clone repository: {result.stderr}")
        
        print(f"Successfully cloned to: {clone_path}")
        return clone_path
    
    def download_zip(self, github_url: str, target_dir: str = None) -> str:
        """
        Alternative method: Download repository as ZIP file.
        
        Args:
            github_url: GitHub repository URL
            target_dir: Optional target directory
            
        Returns:
            str: Path to extracted repository
        """
        parsed = self.parse_github_url(github_url)
        owner = parsed['owner']
        repo = parsed['repo']
        
        # Get default branch
        default_branch = self.get_default_branch(owner, repo)
        
        # Determine output directory
        if target_dir:
            extract_path = target_dir
        else:
            extract_path = os.path.join(self.output_dir, self.repo_dir)
        
        # Create output directory
        os.makedirs(extract_path, exist_ok=True)
        
        # Download ZIP from GitHub
        zip_url = f"https://github.com/{owner}/{repo}/archive/refs/heads/{default_branch}.zip"
        
        headers = {}
        if self.token:
            headers['Authorization'] = f'token {self.token}'
        
        print(f"Downloading from: {zip_url}")
        
        response = requests.get(zip_url, headers=headers, stream=True)
        
        if response.status_code != 200:
            raise Exception(f"Failed to download: {response.status_code}")
        
        # Save and extract zip
        zip_path = os.path.join(self.output_dir, f"{repo}.zip")
        
        total_size = int(response.headers.get('content-length', 0))
        
        with open(zip_path, 'wb') as f, tqdm(
            desc="Downloading",
            total=total_size,
            unit='B',
            unit_scale=True
        ) as pbar:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    pbar.update(len(chunk))
        
        # Extract zip
        import zipfile
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(self.output_dir)
        
        # Move contents to target directory
        extracted_folder = os.path.join(self.output_dir, f"{repo}-{default_branch}")
        
        if os.path.exists(extract_path):
            shutil.rmtree(extract_path)
        
        shutil.move(extracted_folder, extract_path)
        
        # Clean up zip file
        os.remove(zip_path)
        
        print(f"Successfully extracted to: {extract_path}")
        return extract_path

