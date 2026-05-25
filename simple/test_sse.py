import asyncio
from fastmcp import Client
from fastmcp.client.transports import SSETransport
from utils.logger import logger


async def list_mcp_tools():
    transport = SSETransport(
        url="http://localhost:8001/sse",
    )

    client = Client(transport=transport)

    async with client:
        tools = await client.list_tools()
        logger.info(f"成功获取到 {len(tools)} 个工具")

        for tool in tools:
            logger.info(f"- {tool.name}：{tool.description[:30]}...")


if __name__ == "__main__":
    asyncio.run(list_mcp_tools())
