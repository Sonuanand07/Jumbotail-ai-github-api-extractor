# GitHub API Extractor - Specification Document

## Project Overview

**Project Name:** GitHub API Extractor  
**Project Type:** Autonomous AI Agent / CLI Tool  
**Core Functionality:** An autonomous AI agent that takes a GitHub repository link as input and extracts its structural data, specifically API endpoints and their associated request/response schemas.  
**Target Users:** Developers, Security Researchers, API Documentation Engineers

---

## Objective

Extract APIs and Define Schemas from the OWASP Juice Shop repository (https://github.com/juice-shop/juice-shop):

1. **Extract APIs**: Identify and extract all API endpoints found within the repository
2. **Define Schemas**: For each identified API, create the associated request/response schema

---

## Technical Approach

### Technology Stack
- **Language**: Python 3.x
- **Dependencies**:
  - `requests` - For GitHub API interactions
  - `GitPython` - For cloning and analyzing repositories
  - `jsonschema` - For schema generation and validation
  - `PyYAML` - For configuration management

### Core Features

1. **Repository Cloning/Fetching**
   - Clone GitHub repository to local directory
   - Support for both public and private repos (via token)

2. **API Endpoint Detection**
   - Analyze JavaScript/TypeScript source files
   - Detect Express.js route definitions
   - Identify HTTP methods (GET, POST, PUT, DELETE, PATCH)
   - Extract route paths and parameters

3. **Schema Extraction**
   - Parse request body schemas (JSON schema)
   - Extract response schemas
   - Identify parameter types and validation

4. **Output Generation**
   - Export to JSON format
   - Generate OpenAPI/Swagger compatible documentation

---

## Project Structure

```
github-api-extractor/
├── src/
│   ├── __init__.py
│   ├── main.py              # Main entry point
│   ├── clone_repo.py        # Repository cloning module
│   ├── api_extractor.py     # API endpoint detection
│   ├── schema_parser.py     # Schema extraction
│   └── output_generator.py  # Output formatting
├── config/
│   └── config.yaml          # Configuration file
├── output/                   # Extracted API data
├── tests/                   # Unit tests
├── requirements.txt         # Python dependencies
├── README.md               # Documentation
└── run.py                  # CLI runner
```

---

## Functionality Specification

### Core Features

1. **GitHub Repository Input**
   - Accept GitHub URL as CLI argument
   - Support branch/tag specification
   - Handle authentication via GitHub token

2. **API Endpoint Extraction**
   - Scan for Express.js route files
   - Parse route decorators/definitions
   - Extract: Method, Path, Handler, Middleware

3. **Schema Generation**
   - Parse request bodies from route handlers
   - Extract response models
   - Generate JSON Schema for each endpoint

4. **Output**
   - JSON output with all endpoints and schemas
   - Summary statistics
   - Optional: OpenAPI/Swagger format

---

## Acceptance Criteria

1. ✅ Successfully clone OWASP Juice Shop repository
2. ✅ Extract all API endpoints (minimum 50+ endpoints)
3. ✅ Generate request/response schemas for each endpoint
4. ✅ Output in structured JSON format
5. ✅ Provide clear README with usage instructions
6. ✅ Handle edge cases (error routes, authentication routes)

---

## Implementation Plan

### Phase 1: Project Setup
- Create project structure
- Set up virtual environment
- Install dependencies

### Phase 2: Core Functionality
- Implement repository cloning
- Implement API endpoint detection
- Implement schema extraction

### Phase 3: Output & Documentation
- Generate JSON output
- Create README documentation
- Test and validate results

