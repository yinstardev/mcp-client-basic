#!/usr/bin/env python3
"""
Test script for Enhanced Codebase MCP Server
"""

import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def test_enhanced_codebase():
    """Test the enhanced codebase server."""
    
    server_params = StdioServerParameters(
        command="/Users/prashant.patil/weather-mcp-server/venv/bin/python",
        args=["/Users/prashant.patil/weather-mcp-server/codebase_server_enhanced.py"],
        env=None
    )
    
    print("🔌 Connecting to Enhanced Codebase MCP Server...")
    print("=" * 70)
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            print("✅ Connected!\n")
            
            # List available tools
            tools_result = await session.list_tools()
            print("📋 Available Tools:")
            for tool in tools_result.tools:
                print(f"  • {tool.name}")
            print()
            
            # Test 1: Get stats
            print("=" * 70)
            print("1️⃣  Getting codebase stats...")
            print("-" * 70)
            result = await session.call_tool("get_codebase_stats", {})
            for content in result.content:
                if hasattr(content, 'text'):
                    print(content.text)
            
            # Test 2: List some files
            print("\n" + "=" * 70)
            print("2️⃣  Listing TypeScript files...")
            print("-" * 70)
            result = await session.call_tool("list_files", {"pattern": ".ts", "max_results": 10})
            for content in result.content:
                if hasattr(content, 'text'):
                    print(content.text)
            
            # Test 3: Index (if embeddings available)
            print("\n" + "=" * 70)
            print("3️⃣  Indexing codebase (this may take a few minutes)...")
            print("    Press Ctrl+C to skip if you want")
            print("-" * 70)
            try:
                result = await session.call_tool("index_codebase", {"force_reindex": False})
                for content in result.content:
                    if hasattr(content, 'text'):
                        print(content.text)
            except KeyboardInterrupt:
                print("\n⏭️  Skipped indexing")
            
            # Test 4: Semantic search (if indexed)
            print("\n" + "=" * 70)
            print("4️⃣  Testing semantic search...")
            print("-" * 70)
            result = await session.call_tool("semantic_search_code", {
                "query": "configuration settings",
                "max_results": 3
            })
            for content in result.content:
                if hasattr(content, 'text'):
                    text = content.text
                    # Truncate if too long
                    if len(text) > 1000:
                        print(text[:1000] + "\n... (truncated)")
                    else:
                        print(text)
            
            print("\n" + "=" * 70)
            print("✅ All tests completed!")
            print("=" * 70)

if __name__ == "__main__":
    try:
        asyncio.run(test_enhanced_codebase())
    except KeyboardInterrupt:
        print("\n\n👋 Test interrupted")

