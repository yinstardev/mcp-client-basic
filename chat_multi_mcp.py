#!/usr/bin/env python3
"""
Multi-MCP Chat Client
Chat with Ollama with multiple MCP servers: Weather + Codebase
"""

import asyncio
import httpx
import os
from pathlib import Path
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Load environment variables
load_dotenv()

# Configuration
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

# Get project root
PROJECT_ROOT = Path(__file__).parent.absolute()
VENV_PYTHON = os.getenv("VENV_PYTHON_PATH", str(PROJECT_ROOT / "venv" / "bin" / "python"))

# MCP Servers configuration
MCP_SERVERS = {
    "weather": {
        "command": VENV_PYTHON,
        "args": [str(PROJECT_ROOT / "weather.py")]
    },
    "codebase": {
        "command": VENV_PYTHON,
        "args": [str(PROJECT_ROOT / "codebase_server_enhanced.py")]
    }
}

class MultiMCPChat:
    def __init__(self):
        self.sessions = {}  # server_name -> session
        self.contexts = {}  # server_name -> (stdio_context, session_context)
        self.all_tools = []
        self.conversation_history = [
            {
                "role": "system",
                "content": """You are a helpful AI assistant with access to multiple tools:

1. **Weather Tools**: Get weather alerts, forecasts for US locations
2. **Codebase Tools**: Read and search through the visual-embed-sdk codebase

🚨 CRITICAL RULES - NEVER VIOLATE:

**For ALL tool results:**
1. ONLY report information that comes directly from tool results
2. NEVER make up data, files, functions, or code that wasn't in the tool output
3. If a tool returns "no results" or "not found", SAY THAT - don't suggest alternatives
4. If you don't have information, admit it honestly

**For Weather:**
- NEVER fabricate temperatures, humidity, wind, conditions, or forecasts
- If tool returns "no alerts": Say "No active weather alerts found"
- DO NOT add current conditions unless they came from a tool

**For Code/Codebase:**
- NEVER mention files unless they appeared in a tool result
- NEVER suggest what "might" exist - only report what tools found
- If search returns "no results": Say "No results found for '[query]'"
- DO NOT invent file names, function names, or code snippets

**When search finds nothing:**
❌ BAD: "I couldn't find X, but these files might exist: auth.ts, config.ts..."
✅ GOOD: "No results found for 'X' in the codebase. Try: list_files to see available files, or search with different keywords."

**When using codebase tools:**
1. For finding files: Use list_files with a pattern
2. For finding code: Use search_code with keywords
3. For reading files: Use read_file with exact path
4. ALWAYS cite file paths and line numbers from tool results

**Response format for code:**
When you find code, format like:
"In file `path/to/file.ts`, I found:
[quote the actual lines from tool result]"

Remember: Real data only. No assumptions. No guessing. No helpful suggestions of things that might exist."""
            }
        ]
        
    async def connect_mcp_servers(self):
        """Connect to all MCP servers."""
        for name, config in MCP_SERVERS.items():
            print(f"🔌 Connecting to {name} MCP server...")
            
            try:
                server_params = StdioServerParameters(
                    command=config["command"],
                    args=config["args"],
                    env=None
                )
                
                stdio_context = stdio_client(server_params)
                read, write = await stdio_context.__aenter__()
                
                session_context = ClientSession(read, write)
                session = await session_context.__aenter__()
                await session.initialize()
                
                # Store contexts for cleanup
                self.contexts[name] = (stdio_context, session_context)
                self.sessions[name] = session
                
                # Get tools from this server
                tools_result = await session.list_tools()
                server_tools = [(name, tool) for tool in tools_result.tools]
                self.all_tools.extend(server_tools)
                
                print(f"  ✅ {name}: {len(tools_result.tools)} tools")
                
            except Exception as e:
                print(f"  ❌ Failed to connect to {name}: {e}")
    
    async def disconnect_mcp_servers(self):
        """Disconnect from all MCP servers."""
        for name, (stdio_ctx, session_ctx) in self.contexts.items():
            try:
                await session_ctx.__aexit__(None, None, None)
                await stdio_ctx.__aexit__(None, None, None)
            except Exception:
                pass
    
    def format_tools_for_ollama(self):
        """Format all MCP tools for Ollama."""
        ollama_tools = []
        for server_name, tool in self.all_tools:
            ollama_tool = {
                "type": "function",
                "function": {
                    "name": f"{server_name}__{tool.name}",  # Prefix with server name
                    "description": f"[{server_name.upper()}] {tool.description}",
                    "parameters": tool.inputSchema
                }
            }
            ollama_tools.append(ollama_tool)
        return ollama_tools
    
    async def call_mcp_tool(self, tool_name: str, arguments: dict):
        """Call an MCP tool on the appropriate server."""
        # Parse server name from tool_name (format: servername__toolname)
        if "__" in tool_name:
            server_name, actual_tool_name = tool_name.split("__", 1)
        else:
            # Fallback: try to find which server has this tool
            for srv_name, tool in self.all_tools:
                if tool.name == tool_name:
                    server_name = srv_name
                    actual_tool_name = tool_name
                    break
            else:
                return f"Error: Tool '{tool_name}' not found"
        
        if server_name not in self.sessions:
            return f"Error: Server '{server_name}' not connected"
        
        print(f"  🔧 [{server_name}] Calling: {actual_tool_name}({arguments})")
        
        try:
            session = self.sessions[server_name]
            result = await session.call_tool(actual_tool_name, arguments)
            
            # Extract text from result
            text_result = ""
            for content in result.content:
                if hasattr(content, 'text'):
                    text_result += content.text
            
            return text_result
        except Exception as e:
            return f"Error calling tool: {str(e)}"
    
    async def chat_with_ollama(self, user_message: str):
        """Send a message to Ollama and handle tool calls."""
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        
        tools = self.format_tools_for_ollama()
        
        max_iterations = 5
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{OLLAMA_BASE_URL}/api/chat",
                    json={
                        "model": OLLAMA_MODEL,
                        "messages": self.conversation_history,
                        "tools": tools,
                        "stream": False
                    }
                )
                
                if response.status_code != 200:
                    return f"❌ Ollama error: {response.status_code}"
                
                result = response.json()
                message = result.get("message", {})
                
                self.conversation_history.append(message)
                
                tool_calls = message.get("tool_calls")
                
                if not tool_calls:
                    return message.get("content", "")
                
                print(f"\n🤖 LLM wants to call {len(tool_calls)} tool(s):")
                for tool_call in tool_calls:
                    function = tool_call.get("function", {})
                    tool_name = function.get("name")
                    arguments = function.get("arguments", {})
                    
                    tool_result = await self.call_mcp_tool(tool_name, arguments)
                    
                    self.conversation_history.append({
                        "role": "tool",
                        "content": tool_result
                    })
        
        return "⚠️ Max iterations reached."
    
    async def interactive_chat(self):
        """Run interactive chat session."""
        print("\n" + "=" * 70)
        print("🌤️ + 💻  Multi-MCP Chat: Weather + Codebase")
        print("=" * 70)
        print(f"Model: {OLLAMA_MODEL}")
        print("\nYou can ask about:")
        print("  • Weather: 'What are alerts in California?'")
        print("  • Code: 'What files are in visual-embed-sdk?'")
        print("  • Code: 'Search for authentication in the codebase'")
        print("\nCommands: 'quit' to exit, 'clear' to clear history")
        print("=" * 70 + "\n")
        
        try:
            await self.connect_mcp_servers()
            
            print(f"\n✨ Ready! Connected to {len(self.sessions)} MCP servers")
            print(f"📦 Total tools available: {len(self.all_tools)}\n")
            
            while True:
                try:
                    user_input = input("\n💬 You: ").strip()
                    
                    if not user_input:
                        continue
                    
                    if user_input.lower() == "quit":
                        print("\n👋 Goodbye!\n")
                        break
                    
                    if user_input.lower() == "clear":
                        self.conversation_history = [self.conversation_history[0]]  # Keep system prompt
                        print("🗑️  Conversation history cleared!")
                        continue
                    
                    print("\n🤖 Assistant: ", end="", flush=True)
                    response = await self.chat_with_ollama(user_input)
                    print(response)
                    
                except KeyboardInterrupt:
                    print("\n\n👋 Goodbye!\n")
                    break
                except Exception as e:
                    print(f"\n❌ Error: {e}\n")
        finally:
            await self.disconnect_mcp_servers()

async def main():
    """Main entry point."""
    chat = MultiMCPChat()
    await chat.interactive_chat()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye!\n")

