#!/usr/bin/env python3
"""
Simple MCP Client to test the weather MCP server
This demonstrates how to connect to and use an MCP server directly.
"""

import asyncio
import json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def test_weather_mcp():
    """Test the weather MCP server by calling its tools."""
    
    # Server parameters - path to your weather.py MCP server
    server_params = StdioServerParameters(
        command="/Users/prashant.patil/weather-mcp-server/venv/bin/python",
        args=["/Users/prashant.patil/weather-mcp-server/weather.py"],
        env=None
    )
    
    print("🔌 Connecting to Weather MCP Server...")
    print("=" * 60)
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # Initialize the connection
            await session.initialize()
            
            print("✅ Connected successfully!")
            print("\n📋 Available Tools:")
            
            # List all available tools
            tools_result = await session.list_tools()
            for tool in tools_result.tools:
                print(f"\n  🔧 {tool.name}")
                print(f"     {tool.description}")
                if tool.inputSchema:
                    props = tool.inputSchema.get('properties', {})
                    if props:
                        print(f"     Parameters:")
                        for param, details in props.items():
                            desc = details.get('description', 'No description')
                            print(f"       - {param}: {desc}")
            
            print("\n" + "=" * 60)
            print("🧪 Testing Tools:")
            print("=" * 60)
            
            # Test 1: Get weather alerts for California
            print("\n1️⃣  Testing: get_weather_alerts('CA')")
            print("-" * 60)
            try:
                result = await session.call_tool("get_weather_alerts", {"state": "CA"})
                print("Response:")
                for content in result.content:
                    if hasattr(content, 'text'):
                        # Print first 500 chars to keep it readable
                        text = content.text
                        if len(text) > 500:
                            print(text[:500] + f"\n... (truncated, {len(text)} total chars)")
                        else:
                            print(text)
                print("✅ Success!")
            except Exception as e:
                print(f"❌ Error: {e}")
            
            # Test 2: Get weather forecast for San Francisco
            print("\n2️⃣  Testing: get_weather_forecast(37.7749, -122.4194)")
            print("-" * 60)
            try:
                result = await session.call_tool(
                    "get_weather_forecast", 
                    {"latitude": 37.7749, "longitude": -122.4194}
                )
                print("Response:")
                for content in result.content:
                    if hasattr(content, 'text'):
                        text = content.text
                        if len(text) > 500:
                            print(text[:500] + f"\n... (truncated, {len(text)} total chars)")
                        else:
                            print(text)
                print("✅ Success!")
            except Exception as e:
                print(f"❌ Error: {e}")
            
            # Test 3: Get weather for Washington state
            print("\n3️⃣  Testing: get_weather_alerts('WA')")
            print("-" * 60)
            try:
                result = await session.call_tool("get_weather_alerts", {"state": "WA"})
                print("Response:")
                for content in result.content:
                    if hasattr(content, 'text'):
                        print(content.text)
                print("✅ Success!")
            except Exception as e:
                print(f"❌ Error: {e}")
            
            print("\n" + "=" * 60)
            print("✨ All tests completed!")
            print("=" * 60)

async def interactive_mode():
    """Interactive mode to test MCP server with custom queries."""
    
    server_params = StdioServerParameters(
        command="/Users/prashant.patil/weather-mcp-server/venv/bin/python",
        args=["/Users/prashant.patil/weather-mcp-server/weather.py"],
        env=None
    )
    
    print("\n🌤️  Weather MCP Interactive Test Client")
    print("=" * 60)
    print("Available commands:")
    print("  1. alerts <STATE>        - Get weather alerts (e.g., 'alerts CA')")
    print("  2. forecast <LAT> <LON>  - Get forecast (e.g., 'forecast 37.7749 -122.4194')")
    print("  3. quit                  - Exit")
    print("=" * 60)
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("✅ Connected to MCP server!\n")
            
            while True:
                try:
                    user_input = input("\n> ").strip()
                    
                    if not user_input:
                        continue
                    
                    parts = user_input.split()
                    command = parts[0].lower()
                    
                    if command == "quit":
                        print("👋 Goodbye!")
                        break
                    
                    elif command == "alerts" and len(parts) == 2:
                        state = parts[1].upper()
                        print(f"\n🔍 Fetching alerts for {state}...")
                        result = await session.call_tool("get_weather_alerts", {"state": state})
                        for content in result.content:
                            if hasattr(content, 'text'):
                                print(f"\n{content.text}")
                    
                    elif command == "forecast" and len(parts) == 3:
                        try:
                            lat = float(parts[1])
                            lon = float(parts[2])
                            print(f"\n🔍 Fetching forecast for {lat}, {lon}...")
                            result = await session.call_tool(
                                "get_weather_forecast",
                                {"latitude": lat, "longitude": lon}
                            )
                            for content in result.content:
                                if hasattr(content, 'text'):
                                    print(f"\n{content.text}")
                        except ValueError:
                            print("❌ Invalid coordinates. Use numbers like: forecast 37.7749 -122.4194")
                    
                    else:
                        print("❌ Invalid command. Use 'alerts <STATE>' or 'forecast <LAT> <LON>' or 'quit'")
                
                except KeyboardInterrupt:
                    print("\n\n👋 Goodbye!")
                    break
                except Exception as e:
                    print(f"❌ Error: {e}")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "interactive":
        # Run in interactive mode
        asyncio.run(interactive_mode())
    else:
        # Run automated tests
        asyncio.run(test_weather_mcp())

