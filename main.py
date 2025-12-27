from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from mcp.server import Server
from mcp import types
from pathlib import Path
import re, os


app = FastAPI(title="AI codebase explorer", version="1.0.0")
templates = Jinja2Templates(directory="templates")

server = Server(app)

# Configuration
WORKSPACE_ROOT = Path(os.getenv("WORKSPACE_ROOT", os.getcwd()))
MAX_FILE_SIZE = 1024 * 1024  # 1MB
ALLOWED_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".cpp", ".c", ".h",
    ".go", ".rs", ".rb", ".php", ".cs", ".swift", ".kt", ".scala",
    ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".xml", ".html", ".css"
}

IGNORE_PATTERNS = {
    "node_modules", "__pycache__", ".git", "dist", "build", 
    ".venv", "venv", ".pytest_cache", ".mypy_cache", "target"
}

# ============================================================================
# SECURITY: Safe Path Validation
# ============================================================================

def is_path_safe(requested_path: str) -> bool:
    """
    Validates that a path is within the workspace.
    Prevents directory traversal attacks.
    """
    try:
        resolved = (WORKSPACE_ROOT / requested_path).resolve()
        return resolved.is_relative_to(WORKSPACE_ROOT)
    except (ValueError, RuntimeError):
        return False


def is_allowed_extension(file_path: Path) -> bool:
    """Checks if file extension is allowed."""
    return file_path.suffix.lower() in ALLOWED_EXTENSIONS


async def safe_read_file(file_path: str) -> tuple[str, dict]:
    """
    Safely reads a file with security and size checks.
    Returns: (content, metadata)
    """
    # Security check
    if not is_path_safe(file_path):
        raise ValueError(f"Access denied: {file_path} is outside workspace")
    
    full_path = WORKSPACE_ROOT / file_path
    
    # Existence check
    if not full_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    if not full_path.is_file():
        raise ValueError(f"Not a file: {file_path}")
    
    # Size check
    size = full_path.stat().st_size
    if size > MAX_FILE_SIZE:
        raise ValueError(
            f"File too large: {size} bytes (max: {MAX_FILE_SIZE})"
        )
    
    # Extension check
    if not is_allowed_extension(full_path):
        raise ValueError(f"File type not allowed: {full_path.suffix}")
    
    # Read file
    try:
        content = full_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise ValueError(f"File is not valid UTF-8: {file_path}")
    
    metadata = {
        "size": size,
        "extension": full_path.suffix,
        "lines": len(content.splitlines()),
        "path": str(file_path)
    }
    
    return content, metadata


async def list_files_recursive(
    directory: str = ".",
    max_depth: int = 5,
    current_depth: int = 0
) -> list[str]:
    """
    Recursively lists files in directory with filtering.
    Returns relative paths from workspace root.
    """
    if current_depth > max_depth:
        return []
    
    if not is_path_safe(directory):
        return []
    
    dir_path = WORKSPACE_ROOT / directory
    if not dir_path.exists() or not dir_path.is_dir():
        return []
    
    files = []
    
    try:
        for entry in dir_path.iterdir():
            # Skip hidden and ignored patterns
            if entry.name.startswith(".") or entry.name in IGNORE_PATTERNS:
                continue
            
            relative_path = entry.relative_to(WORKSPACE_ROOT)
            
            if entry.is_dir():
                # Recurse into subdirectory
                sub_files = await list_files_recursive(
                    str(relative_path),
                    max_depth,
                    current_depth + 1
                )
                files.extend(sub_files)
            elif entry.is_file() and is_allowed_extension(entry):
                files.append(str(relative_path))
    except PermissionError:
        # Skip directories we can't read
        pass
    
    return sorted(files)


# ============================================================================
# SEARCH: Code Pattern Matching
# ============================================================================

async def search_code(pattern: str, directory: str = ".") -> list[dict]:
    """
    Searches for pattern in code files.
    Returns list of matches with file, line number, and content.
    """
    files = await list_files_recursive(directory)
    results = []
    
    try:
        regex = re.compile(pattern, re.IGNORECASE)
    except re.error as e:
        raise ValueError(f"Invalid regex pattern: {e}")
    
    for file_path in files:
        try:
            content, _ = await safe_read_file(file_path)
            lines = content.splitlines()
            
            for line_num, line in enumerate(lines, 1):
                if regex.search(line):
                    results.append({
                        "file": file_path,
                        "line": line_num,
                        "content": line.strip()
                    })
        except (ValueError, FileNotFoundError, UnicodeDecodeError):
            # Skip files we can't read
            continue
    
    return results


# ============================================================================
# ANALYSIS: Function Extraction (Simple Heuristic)
# ============================================================================

def extract_functions(content: str, file_ext: str) -> list[dict]:
    """
    Extracts function definitions from code.
    Simple pattern-based approach for common languages.
    """
    functions = []
    lines = content.splitlines()
    
    # Language-specific patterns
    patterns = {
        ".py": r"^\s*def\s+(\w+)\s*\(",
        ".js": r"(?:function\s+(\w+)|const\s+(\w+)\s*=\s*(?:async\s*)?\()",
        ".ts": r"(?:function\s+(\w+)|const\s+(\w+)\s*=\s*(?:async\s*)?\()",
        ".java": r"^\s*(?:public|private|protected)?\s*(?:static\s+)?[\w<>\[\]]+\s+(\w+)\s*\(",
        ".go": r"^\s*func\s+(?:\(\w+\s+\*?\w+\)\s+)?(\w+)\s*\(",
        ".rs": r"^\s*(?:pub\s+)?fn\s+(\w+)\s*[<\(]",
    }
    
    pattern = patterns.get(file_ext)
    if not pattern:
        return functions
    
    regex = re.compile(pattern)
    
    for line_num, line in enumerate(lines, 1):
        match = regex.search(line)
        if match:
            # Get first non-None group
            func_name = next((g for g in match.groups() if g), None)
            if func_name:
                functions.append({
                    "name": func_name,
                    "line": line_num,
                    "signature": line.strip()
                })
    
    return functions


@server.list_resources()
async def list_resources() -> list[types.Resource]:
    """
    RESOURCES: Provide context to the LLM.
    These are data sources that can be read but not executed.
    """
    files = await list_files_recursive()
    
    resources = []
    for file_path in files[:100]:  # Limit for performance
        resources.append(
            types.Resource(
                uri=f"file:///{file_path}",
                name=f"File: {file_path}",
                mimeType="text/plain",
                description=f"Source code file: {Path(file_path).name}"
            )
        )
    
    return resources


@server.read_resource()
async def read_resource(uri: str) -> str:
    """
    Read a specific resource by URI.
    This is CONTEXT RETRIEVAL - just providing data to the LLM.
    """
    # Extract file path from URI
    if not uri.startswith("file:///"):
        raise ValueError(f"Invalid URI scheme: {uri}")
    
    file_path = uri[8:]  # Remove "file:///"
    
    content, metadata = await safe_read_file(file_path)
    
    # Return formatted content with metadata
    return f"""File: {metadata['path']}
Size: {metadata['size']} bytes
Lines: {metadata['lines']}
Extension: {metadata['extension']}

{content}"""



@app.get("/")
async def read_root():
    return {"message": "Welcome to the AI codebase explorer!"}

@app.get("/health", response_class=HTMLResponse)
async def health_check():
    return templates.TemplateResponse("health.html", {"request": {}, "avg_response_time": 120, "errors": 0.01, "uptime": "99.9%", })
    # return {"status": "healthy"}

@app.get("/initialize", response_class=HTMLResponse)
async def initialize(request: Request):
    print("Initializing AI codebase explorer...")
    """Here, the text is picked and the folder as well"""

    return templates.TemplateResponse("initialize.html", {"request": request, "message": "Initialization complete."})
  

