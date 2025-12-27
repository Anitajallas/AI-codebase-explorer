# AI Codebase Explorer - MCP Foundation Project

## 🎯 What This Project Proves

✅ **Understanding of Resources** - Proper implementation of MCP resources for context provision  
✅ **Safe File Access** - Security-first approach with path validation and permission checks  
✅ **Context Retrieval vs Reasoning** - Clear separation between data access and data processing  

---

## 🏗️ Architecture Overview

### Key Concepts Demonstrated

#### 1. **Resources (Context Retrieval)**
Resources provide **raw data** to the LLM without transformation:
- File listings via `list_resources()`
- File contents via `read_resource()`
- Static, read-only access to codebase

#### 2. **Tools (Reasoning & Actions)**
Tools **process and transform** data:
- `list_files` - Filtered directory traversal
- `read_file` - Content retrieval with metadata
- `search_code` - Pattern matching across files
- `summarize_file` - Analysis and statistics
- `explain_function` - Code extraction and explanation

#### 3. **Security Model**
- Path validation prevents directory traversal
- File size limits prevent resource exhaustion
- Extension allowlist prevents binary execution
- UTF-8 validation ensures text handling

---

## 📦 Installation

```bash
# Clone or navigate to project
cd codebase-explorer-fastapi

# Install dependencies
pip install -r requirements.txt

# Make server executable
chmod +x server.py
```

---

## 🚀 Usage

### Option 1: Claude Desktop Integration

1. Edit `claude_desktop_config.json` with your paths
2. Copy to Claude Desktop config location:
   - macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
   - Windows: `%APPDATA%\Claude\claude_desktop_config.json`
3. Restart Claude Desktop

### Option 2: Direct Execution

```bash
# Set workspace root
export WORKSPACE_ROOT=/path/to/your/project

# Run server
python server.py
```

### Option 3: Development Mode

```bash
# For testing with MCP Inspector
npx @modelcontextprotocol/inspector python server.py
```

---

## 🔍 Understanding Resources vs Tools

### Resources (Read-Only Context)

**Purpose**: Provide data to the LLM's context window

```python
@server.list_resources()
async def list_resources() -> list[types.Resource]:
    """Returns available files as resources"""
    # Returns metadata about available files
    # LLM can then request specific resources
```

**When to use**: 
- Static data that doesn't need processing
- Content that should be available for LLM reasoning
- File contents, documentation, reference data

### Tools (Active Processing)

**Purpose**: Perform actions and transformations

```python
@server.call_tool()
async def call_tool(name: str, arguments: Any):
    """Executes operations on data"""
    # Searches, filters, analyzes, transforms
    # Returns processed results
```

**When to use**:
- Search operations
- Data filtering or aggregation
- File analysis and summarization
- Any operation requiring logic

---

## 🛡️ Security Features

### 1. Path Validation
```python
def is_path_safe(requested_path: str) -> bool:
    """Prevents directory traversal attacks"""
    resolved = (WORKSPACE_ROOT / requested_path).resolve()
    return resolved.is_relative_to(WORKSPACE_ROOT)
```

**Why**: Prevents access to files outside the workspace (e.g., `/etc/passwd`)

### 2. File Size Limits
```python
MAX_FILE_SIZE = 1024 * 1024  # 1MB
```

**Why**: Prevents memory exhaustion from large files

### 3. Extension Allowlist
```python
ALLOWED_EXTENSIONS = {".py", ".js", ".md", ...}
```

**Why**: Prevents reading binary files or executables

### 4. UTF-8 Validation
```python
content = full_path.read_text(encoding="utf-8")
```

**Why**: Ensures text content, handles encoding errors gracefully

---

## 📊 Feature Matrix

| Feature | Type | Purpose | Example Use |
|---------|------|---------|-------------|
| `list_resources()` | Resource | Enumerate files | Show available files to LLM |
| `read_resource()` | Resource | Read file content | Provide code context |
| `list_files` | Tool | Filtered listing | "Show all Python files" |
| `read_file` | Tool | Read with metadata | "Get main.py with stats" |
| `search_code` | Tool | Pattern search | "Find all TODO comments" |
| `summarize_file` | Tool | File analysis | "What functions are in this?" |
| `explain_function` | Tool | Code extraction | "Show the login() function" |

---

## 🧪 Testing the Server

### Test 1: List All Files
```
Use the list_files tool to show all Python files
```

### Test 2: Search Code
```
Search for "TODO" in all files
```

### Test 3: Summarize File
```
Summarize the server.py file
```

### Test 4: Read Specific Function
```
Explain the is_path_safe function in server.py
```

---

## 🎓 Learning Outcomes

After building this project, you understand:

1. **Resource Pattern**
   - How to expose data to LLMs
   - URI-based resource addressing
   - Metadata vs content separation

2. **Tool Pattern**
   - When to use tools vs resources
   - Input schema validation
   - Error handling and user feedback

3. **Security Patterns**
   - Path validation techniques
   - Resource limitation strategies
   - Safe file handling

4. **MCP Protocol**
   - Server lifecycle
   - Request/response flow
   - Schema definitions

---

## 🔧 Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `WORKSPACE_ROOT` | `cwd()` | Root directory for file access |

### Customization

Edit these constants in `server.py`:

```python
MAX_FILE_SIZE = 1024 * 1024  # Adjust file size limit
ALLOWED_EXTENSIONS = {...}   # Add/remove file types
IGNORE_PATTERNS = {...}      # Add directories to skip
```

---

## 🐛 Troubleshooting

### "Access denied" Error
- Ensure `WORKSPACE_ROOT` is set correctly
- Check file is within workspace directory

### "File too large" Error
- File exceeds 1MB limit
- Increase `MAX_FILE_SIZE` if needed

### "File type not allowed" Error
- Extension not in `ALLOWED_EXTENSIONS`
- Add extension to the set

### No files listed
- Check `IGNORE_PATTERNS` isn't excluding your files
- Verify `WORKSPACE_ROOT` points to correct directory

---

## 📚 Next Steps

1. **Add Language-Specific Analysis**
   - Better function extraction for each language
   - Class and import detection
   - Dependency analysis

2. **Add Caching**
   - Cache file listings
   - Cache search results
   - Invalidate on file changes

3. **Add Git Integration**
   - Show file history
   - Compare versions
   - Track changes

4. **Add Documentation Generation**
   - Auto-generate API docs
   - Create README from code
   - Generate architecture diagrams

---

## 📄 License

MIT

---

## 🤝 Contributing

This is a learning project. Feel free to:
- Add new tools
- Improve security
- Add language support
- Enhance analysis capabilities

---

## 📖 Additional Resources

- [MCP Documentation](https://modelcontextprotocol.io)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [Security Best Practices](https://owasp.org/www-project-secure-coding-practices-quick-reference-guide/)

