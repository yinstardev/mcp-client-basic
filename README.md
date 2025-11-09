# MCP Server Collection

A collection of MCP (Model Context Protocol) servers and clients for AI assistants.

## 🌟 What's Included

### 1. **Weather MCP Server** (`weather.py`)
- Get weather alerts for US states
- Get forecasts for specific coordinates
- Real-time data from National Weather Service
- ✅ Production ready

### 2. **Enhanced Codebase MCP Server** (`codebase_server_enhanced.py`)
- **Semantic search** through your code (understands meaning!)
- **Vector embeddings** using local models (no API needed)
- Read files, list files, search text
- **Works 100% offline**
- ✅ Ready for local use and Modal deployment

### 3. **Chat Clients**
- `chat_with_ollama.py` - Chat with Ollama + Weather tools
- `chat_multi_mcp.py` - Chat with Ollama + Weather + Codebase tools

---

## 🚀 Quick Start

### Option 1: Interactive Setup

```bash
cd /Users/prashant.patil/weather-mcp-server
./quickstart.sh
```

### Option 2: Manual Setup

```bash
# 1. Activate virtual environment
source venv/bin/activate

# 2. Install enhanced requirements (for semantic search)
pip install -r requirements_enhanced.txt

# 3. Configure your codebase path
# Edit codebase_server_enhanced.py, line 31:
CODEBASE_PATH = "/Users/prashant.patil/mobile-embed"  # ← Your path here

# 4. Test it!
python test_codebase_enhanced.py

# 5. Chat with it!
python chat_multi_mcp.py
```

---

## 📚 What You Can Ask

### Weather Questions:
- "What are the weather alerts in California?"
- "Get forecast for San Francisco at 37.7749, -122.4194"
- "Any weather warnings in Texas?"

### Codebase Questions (After Indexing):
- "Index the codebase" (first time setup)
- "Search for authentication logic"
- "Find all API endpoints"
- "Show me configuration files"
- "Where is data validation done?"
- "List all TypeScript files"
- "Read the README.md file"

---

## 🎯 Key Features

### Semantic Search (The Magic!)

Traditional search: `grep "login"` → finds exactly "login"

Semantic search: `"authentication logic"` → finds:
- login functions
- authentication middleware  
- token validation
- session management
- password verification
- OAuth handlers

**It understands what you mean, not just what you say!**

### How It Works:

```
1. Indexing (one-time):
   Your Code → Split into chunks → Generate embeddings → Store in ChromaDB
   
2. Searching (real-time):
   Your Question → Generate embedding → Find similar code → Return results
```

### Local & Private:
- ✅ No API keys needed
- ✅ No cloud dependencies
- ✅ All processing happens locally
- ✅ Your code never leaves your machine

---

## 📁 File Overview

```
weather-mcp-server/
├── weather.py                    # Weather MCP server
├── codebase_server.py            # Simple codebase server (text search)
├── codebase_server_enhanced.py   # 🌟 Enhanced with embeddings
├── chat_with_ollama.py           # Weather + Ollama chat
├── chat_multi_mcp.py             # Weather + Codebase + Ollama
├── test_mcp_client.py            # Test weather server
├── test_codebase_enhanced.py     # Test codebase server
├── weather_api.py                # REST API wrapper (optional)
├── modal_deploy.py               # Modal.com deployment (optional)
├── quickstart.sh                 # Interactive setup script
├── SETUP_GUIDE.md                # Detailed setup instructions
└── requirements_enhanced.txt     # Dependencies for embeddings
```

---

## 🌩️ Deployment Options

### Local (Default)
- Works immediately
- Perfect for development
- No costs

### Modal (Cloud)
- Persistent embeddings
- Access from anywhere
- Auto-scaling
- Pay per use

### Your Own Server
- Full control
- One-time setup
- Run 24/7

See `SETUP_GUIDE.md` for detailed deployment instructions!

---

## 🔧 Configuration

### Change Codebase Path

Edit `codebase_server_enhanced.py`:
```python
CODEBASE_PATH = "/path/to/your/code"
CODEBASE_NAME = "your-project-name"
```

### Change LLM Model

Edit `chat_multi_mcp.py`:
```python
OLLAMA_MODEL = "llama3.2:3b"  # or "mistral", "codellama", etc.
```

### Adjust Embedding Model

Edit `codebase_server_enhanced.py`:
```python
EMBEDDING_MODEL = "all-MiniLM-L6-v2"  # Fast (default)
# EMBEDDING_MODEL = "all-mpnet-base-v2"  # Better quality
```

---

## 📊 Performance

### Small Codebase (< 1000 files):
- Indexing: 1-2 minutes
- Search: < 1 second
- RAM: ~500MB

### Medium Codebase (1000-10,000 files):
- Indexing: 5-10 minutes
- Search: 1-2 seconds
- RAM: ~2GB

### Large Codebase (> 10,000 files):
- Consider using Modal
- Or index incrementally
- RAM: ~4GB+

---

## 🐛 Troubleshooting

### "Import Error: chromadb"
```bash
pip install -r requirements_enhanced.txt
```

### "Codebase path not found"
Update `CODEBASE_PATH` in `codebase_server_enhanced.py`

### "Search returns no results"
1. Make sure you ran "Index the codebase" first
2. Check that files were actually indexed
3. Try: "Get codebase stats" to verify

### "Ollama not responding"
```bash
# Start Ollama
ollama serve

# Pull a model
ollama pull llama3.2:3b
```

---

## 🎓 Architecture

```
┌─────────────┐
│    You      │  "Search for auth in my code"
└──────┬──────┘
       │
       ▼
┌─────────────────────┐
│ chat_multi_mcp.py   │  Orchestrator
│  (MCP Client)       │
└──────┬──────┬───────┘
       │      │
       │      └──────────────────┐
       │                         │
       ▼                         ▼
┌─────────────┐         ┌──────────────────┐
│   Ollama    │         │ MCP Servers      │
│ (LLM Model) │         │ ├── Weather      │
└─────────────┘         │ └── Codebase     │
                        └────────┬─────────┘
                                 │
                                 ▼
                        ┌─────────────────┐
                        │ Your Codebase + │
                        │ Vector DB       │
                        └─────────────────┘
```

---

## 🆘 Need Help?

1. Check `SETUP_GUIDE.md` for detailed instructions
2. Run `./quickstart.sh` for interactive setup
3. Test with `test_codebase_enhanced.py`
4. Check logs (printed to stderr)

---

## 🚀 Next Steps

1. ✅ Test with weather: `python chat_with_ollama.py`
2. ✅ Configure your codebase path
3. ✅ Index your code: Run chat and say "index the codebase"
4. ✅ Try semantic search: "Find authentication logic"
5. 🌟 Deploy to Modal when ready for cloud access

---

## 📝 Examples

### Example 1: Find Related Code
```
You: "Show me how authentication works"
