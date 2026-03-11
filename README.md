# GitHub API Extractor

An autonomous AI agent that takes a GitHub repository link as input and extracts its structural data, including API endpoints and their associated request/response schemas.

## 🚀 Features

- **Repository Cloning**: Automatically clone GitHub repositories
- **API Endpoint Detection**: Extract all API endpoints from JavaScript/TypeScript source files
- **Schema Generation**: Generate JSON Schema for request/response payloads
- **OpenAPI/Swagger Export**: Generates OpenAPI 3.0 specification for interactive API documentation
- **Multiple Output Formats**: Export to JSON, YAML, and OpenAPI formats
- **Statistics**: Detailed statistics about extracted endpoints

## 🧠 Architecture

The AI agent follows the pipeline below:

```
GitHub Repository URL
        ↓
Repository Cloning
        ↓
Source Code Scanner
        ↓
API Endpoint Extractor
        ↓
Schema Generator
        ↓
Output Generator (JSON / YAML / OpenAPI)
```

### Modules

| Module | Description |
|--------|-------------|
| `clone_repo.py` | Clones the repository from GitHub |
| `api_extractor.py` | Scans source files and extracts API endpoints |
| `schema_parser.py` | Extracts request and response schemas |
| `output_generator.py` | Generates JSON / YAML / OpenAPI output |

## 📋 Requirements

- Python 3.8 or higher
- Git installed on system

## 🛠️ Installation

1. Clone this repository:
```bash
git clone <this-repo-url>
cd github-api-extractor
```

2. Create a virtual environment (optional but recommended):
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## 🎯 Usage

### Basic Usage

Extract APIs from OWASP Juice Shop:
```bash
python src/main.py https://github.com/juice-shop/juice-shop
```

### With Custom Repository Name

```bash
python src/main.py https://github.com/juice-shop/juice-shop -n juice-shop
```

### With GitHub Token (for private repositories)

```bash
python src/main.py https://github.com/private/repo -t YOUR_GITHUB_TOKEN
```

### Using Configuration File

```bash
python src/main.py https://github.com/juice-shop/juice-shop -c config/config.yaml
```

## 📖 Command Line Options

| Option | Description |
|--------|-------------|
| `github_url` | GitHub repository URL (required) |
| `-c, --config` | Path to configuration file |
| `-n, --name` | Repository name for output files |
| `-t, --token` | GitHub Personal Access Token |

## 📁 Output Files

The tool generates the following files in the `output/` directory:

| File | Description |
|------|-------------|
| `api_extraction_result.json` | Complete API data in JSON format |
| `api_extraction_result.yaml` | Complete API data in YAML format |
| `openapi_spec.json` | OpenAPI/Swagger 3.0 specification |

The OpenAPI specification can be imported into **Swagger UI** for interactive API documentation.

## 🔧 Configuration

Edit `config/config.yaml` to customize extraction behavior:

```yaml
github:
  token: ""  # Optional: for private repos
  default_branch: "master"

extraction:
  route_patterns:
    - "*.js"
    - "*.ts"
  exclude_dirs:
    - "node_modules"
    - ".git"
    - "dist"

output:
  format: "json"
  directory: "output"
```

## 📊 Sample Extracted API (OWASP Juice Shop)

### Example Endpoints Detected

**GET /api/products/:id**
```json
{
  "method": "GET",
  "path": "/api/products/:id",
  "handler": "getProduct",
  "file": "server.ts",
  "line_number": 370,
  "middleware": ["auth"],
  "parameters": [
    {
      "name": "id",
      "in": "path",
      "required": true,
      "type": "integer"
    }
  ],
  "tags": ["Products", "API"]
}
```

**POST /rest/user/login**
```json
{
  "method": "POST",
  "path": "/rest/user/login",
  "handler": "login",
  "file": "server.ts",
  "line_number": 594,
  "middleware": ["login"],
  "parameters": [],
  "tags": ["Authentication", "API"]
}
```

### Statistics from OWASP Juice Shop

```
--- By HTTP Method ---
  GET: 102
  POST: 84
  PUT: 34
  DELETE: 24
  PATCH: 1

--- By Category ---
  Challenges: 273
  Products: 196
```

## 🏗️ Project Structure

```
github-api-extractor/
├── src/
│   ├── __init__.py
│   ├── main.py              # Main entry point
│   ├── clone_repo.py        # Repository cloning
│   ├── api_extractor.py     # API endpoint detection
│   ├── schema_parser.py     # Schema extraction
│   └── output_generator.py  # Output formatting
├── config/
│   └── config.yaml          # Configuration
├── output/                  # Generated output
├── tests/
├── requirements.txt          # Dependencies
├── run.py                   # CLI runner
├── README.md                # This file
└── SPEC.md                  # Specification
```

## 🧪 Testing

Run a quick test:
```bash
python src/main.py https://github.com/juice-shop/juice-shop
```

## 📝 Limitations

- Currently optimized for Node.js Express applications
- Static analysis may miss dynamically generated routes
- Schema extraction is based on pattern detection and may not cover all cases

## 🔮 Future Improvements

- Support for additional frameworks (Django, Spring Boot)
- Use AST parsing instead of regex for improved accuracy
- Use LLMs to improve schema extraction
- Add code embeddings for semantic API detection
- Build a web UI for repository analysis

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

MIT License

