# MCP Multi-Server Chat with Ollama

A powerful chat interface that connects Ollama LLM with multiple MCP (Model Context Protocol) servers for weather data and codebase analysis.

## Features

- 🌤️ **Weather Server**: Get real-time weather alerts and forecasts (US locations)
- 💻 **Codebase Server**: Semantic code search using vector embeddings (ChromaDB + sentence-transformers)
- 🤖 **Ollama Integration**: Local LLM with tool calling support
- 🔍 **Vector Search**: Offline semantic search through your codebase

## Requirements

- Python 3.10+
- Ollama (with llama3.2:3b or similar model)
- 4GB+ RAM (8GB+ recommended for codebase embeddings)

## Quick Start

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd weather-mcp-server
```

### 2. Create virtual environment

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
# Core dependencies
pip install -r requirements.txt

# For enhanced codebase search with embeddings
pip install -r requirements_enhanced.txt
```

### 4. Install Ollama

Download from [ollama.ai](https://ollama.ai) and install the model:

```bash
ollama pull llama3.2:3b
```

### 5. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and set your paths:

```env
CODEBASE_PATH=/path/to/your/codebase
OLLAMA_MODEL=llama3.2:3b
```

### 6. Run the chat

```bash
python chat_multi_mcp.py
```

## Usage Examples

### Weather Queries

```
💬 You: What are the weather alerts in California?
🤖 Assistant: [Calls weather API and returns alerts]

💬 You: Get the forecast for New York City
🤖 Assistant: [Returns 7-day forecast]
```

### Codebase Queries

```
💬 You: Search for authentication code in the codebase
🤖 Assistant: [Searches using semantic vectors and returns relevant code]

💬 You: List all files with "api" in the name
🤖 Assistant: [Lists matching files]

💬 You: Read the main config file
🤖 Assistant: [Returns file contents]
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `CODEBASE_PATH` | Path to analyze | `./` |
| `OLLAMA_BASE_URL` | Ollama API URL | `http://localhost:11434` |
| `OLLAMA_MODEL` | Model to use | `llama3.2:3b` |
| `CHROMA_DB_PATH` | Vector DB path | `./chroma_db` |
| `EMBEDDING_MODEL` | Sentence transformer model | `all-MiniLM-L6-v2` |

### Supported Models

Best for tool calling:
- ✅ **llama3.2:3b** (Recommended - fast, excellent tool calling)
- ⚠️ mistral:7b (Works but slower, may explain instead of execute)
- ❌ deepseek-r1:7b (Doesn't support tool calling)

## Project Structure

```
weather-mcp-server/
├── weather.py                      # Weather MCP server
├── codebase_server_enhanced.py     # Enhanced codebase MCP server
├── chat_multi_mcp.py              # Main chat interface
├── requirements.txt               # Core dependencies
├── requirements_enhanced.txt      # Enhanced features (embeddings)
├── .env.example                   # Configuration template
└── .gitignore                     # Git ignore rules
```

## MCP Servers

### Weather Server

Tools:
- `get_weather_alerts`: Get active weather alerts for a US state
- `get_weather_forecast`: Get 7-day forecast for a location
- `get_location_weather`: Get current weather for coordinates

### Codebase Server

Tools:
- `semantic_search_code`: Search code using natural language
- `read_file`: Read file contents
- `list_files`: List files matching a pattern
- `index_codebase`: Re-index the codebase
- `get_codebase_stats`: Get statistics

## Troubleshooting

### Ollama 400 Error
Make sure your model supports tool calling. Use `llama3.2:3b` for best results.

### ChromaDB Issues
Delete the `chroma_db` folder and re-index:
```bash
rm -rf chroma_db
# Then use the tool: "Index the codebase"
```

### Import Errors
Make sure you installed both requirements files:
```bash
pip install -r requirements.txt requirements_enhanced.txt
```

## Development

### Adding New MCP Servers

Edit `chat_multi_mcp.py`:

```python
MCP_SERVERS = {
    "weather": {...},
    "codebase": {...},
    "your_server": {
        "command": VENV_PYTHON,
        "args": [str(PROJECT_ROOT / "your_server.py")]
    }
}
```

## License

MIT

## Contributing

Contributions welcome! Please open an issue or PR.

## Credits

- [Ollama](https://ollama.ai) - Local LLM runtime
- [MCP](https://github.com/anthropics/model-context-protocol) - Model Context Protocol
- [ChromaDB](https://www.trychroma.com/) - Vector database
- [Sentence Transformers](https://www.sbert.net/) - Embeddings
