import asyncio
from pathlib import Path
from langchain.mcp import MCPAdapter


async def main():
    server_path = Path(__file__).resolve().with_name("mcp_server.py")

    async with MCPAdapter(server_path) as adapter:
        tools = await adapter.list_tools()

        print("\nAvailable MCP tools:")

        for tool in tools:
            print("-", tool.name)


if __name__ == "__main__":
    asyncio.run(main())