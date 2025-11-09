#!/usr/bin/env python3
"""
Ollama + MCP Weather Tools Chat Client
Chat with your local Ollama LLM with automatic weather tool calling via MCP!
"""

import asyncio
import json
import httpx
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Configuration
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "llama3.2:3b"  # Change this if you want to use a different model

# MCP Server configuration
MCP_SERVER_COMMAND = "/Users/prashant.patil/weather-mcp-server/venv/bin/python"
MCP_SERVER_ARGS = ["/Users/prashant.patil/weather-mcp-server/weather.py"]

class OllamaMCPChat:
    def __init__(self):
        self.session = None
        self.tools = []
        self.conversation_history = [
            {
                "role": "system",
                "content": """You are a weather assistant with access to real-time weather data tools.

🚨 CRITICAL RULES - NEVER VIOLATE THESE:

1. ONLY report information that comes directly from tool results
2. NEVER make up temperatures, humidity, wind speed, or any weather data
3. NEVER add current conditions unless they came from a tool
4. NEVER fabricate forecasts or predictions

If a tool returns "no active weather alerts":
- Response: "There are currently no active weather alerts for [location]. The weather is relatively calm."
- DO NOT add: current temperature, humidity, wind, or conditions
- DO NOT invent a forecast

If the user asks for current weather and you only have alerts:
- Response: "I can check for weather alerts. For current conditions and forecasts, I need specific coordinates. What location would you like details for?"

If you don't have the information:
- BE HONEST: "I don't have that information from my weather tools."
- Suggest: "I can check weather alerts for any US state, or get forecasts if you provide coordinates."

Available tools:
- get_weather_alerts: Gets active alerts for US states (2-letter code)
- get_weather_forecast: Gets forecast for specific lat/lon coordinates  
- get_location_weather: Gets comprehensive weather for coordinates with optional name

Remember: Real data only. No guessing. No inventing. No assumptions."""
            }
        ]
        self.stdio_context = None
        self.session_context = None
        
    async def connect_mcp(self):
        """Connect to the MCP weather server."""
        server_params = StdioServerParameters(
            command=MCP_SERVER_COMMAND,
            args=MCP_SERVER_ARGS,
            env=None
        )
        
        print("🔌 Connecting to Weather MCP Server...")
        self.stdio_context = stdio_client(server_params)
        read, write = await self.stdio_context.__aenter__()
        
        self.session_context = ClientSession(read, write)
        self.session = await self.session_context.__aenter__()
        await self.session.initialize()
        
        # Get available tools
        tools_result = await self.session.list_tools()
        self.tools = tools_result.tools
        print(f"✅ Connected! Found {len(self.tools)} weather tools")
    
    async def disconnect_mcp(self):
        """Disconnect from the MCP server."""
        if self.session_context:
            await self.session_context.__aexit__(None, None, None)
        if self.stdio_context:
            await self.stdio_context.__aexit__(None, None, None)
        
    def format_tools_for_ollama(self):
        """Format MCP tools for Ollama's tool calling format."""
        ollama_tools = []
        for tool in self.tools:
            ollama_tool = {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.inputSchema
                }
            }
            ollama_tools.append(ollama_tool)
        return ollama_tools
    
    async def call_mcp_tool(self, tool_name: str, arguments: dict):
        """Call an MCP tool and return the result."""
        print(f"  🔧 Calling tool: {tool_name}({arguments})")
        result = await self.session.call_tool(tool_name, arguments)
        
        # Extract text from result
        text_result = ""
        for content in result.content:
            if hasattr(content, 'text'):
                text_result += content.text
        
        return text_result
    
    async def chat_with_ollama(self, user_message: str):
        """Send a message to Ollama and handle tool calls."""
        # Add user message to history
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        
        # Prepare tools for Ollama
        tools = self.format_tools_for_ollama()
        
        max_iterations = 5  # Prevent infinite loops
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            
            # Call Ollama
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
                    return f"❌ Ollama error: {response.status_code} - {response.text}"
                
                result = response.json()
                message = result.get("message", {})
                
                # Add assistant's response to history
                self.conversation_history.append(message)
                
                # Check if there are tool calls
                tool_calls = message.get("tool_calls")
                
                if not tool_calls:
                    # No tool calls, return the response
                    return message.get("content", "")
                
                # Execute tool calls
                print(f"\n🤖 LLM wants to call {len(tool_calls)} tool(s):")
                for tool_call in tool_calls:
                    function = tool_call.get("function", {})
                    tool_name = function.get("name")
                    arguments = function.get("arguments", {})
                    
                    # Call the MCP tool
                    tool_result = await self.call_mcp_tool(tool_name, arguments)
                    
                    # Add tool result to conversation history
                    self.conversation_history.append({
                        "role": "tool",
                        "content": tool_result
                    })
                
                # Continue the loop to let Ollama process the tool results
        
        return "⚠️ Max iterations reached. The model might be stuck in a loop."
    
    async def interactive_chat(self):
        """Run an interactive chat session."""
        print("\n" + "=" * 70)
        print("🌤️  Chat with Ollama + Weather MCP Tools")
        print("=" * 70)
        print(f"Model: {OLLAMA_MODEL}")
        print("Type your questions naturally! The LLM will use weather tools when needed.")
        print("Commands: 'quit' to exit, 'clear' to clear conversation history")
        print("=" * 70 + "\n")
        
        try:
            await self.connect_mcp()
            
            print("\n✨ Ready to chat!\n")
            
            while True:
                try:
                    user_input = input("\n💬 You: ").strip()
                    
                    if not user_input:
                        continue
                    
                    if user_input.lower() == "quit":
                        print("\n👋 Goodbye!\n")
                        break
                    
                    if user_input.lower() == "clear":
                        self.conversation_history = []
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
            await self.disconnect_mcp()

async def main():
    """Main entry point."""
    chat = OllamaMCPChat()
    await chat.interactive_chat()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye!\n")

