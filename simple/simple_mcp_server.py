"""SIMPLE平台客户端MCP服务"""
from typing import Dict, Any, List

from fastmcp import FastMCP
from simple_client import AsyncSimpleClient, format_datetime
from utils.logger import logger

mcp = FastMCP(
    name="simple_client",
)

clients: Dict[str, AsyncSimpleClient] = {}


def get_client(client_id: str = "default") -> AsyncSimpleClient:
    if client_id not in clients:
        clients[client_id] = AsyncSimpleClient()
    return clients[client_id]


@mcp.tool
async def authorization(client_id: str = "default") -> str:
    """登录并获取认证token

    Args:
        client_id: 客户端实例ID

    Returns:
        str: JWT认证token
    """
    client = get_client(client_id)
    return await client.authorization()


@mcp.tool
async def get_valid_models(
        factory_id: int,
        name_filter: str = "仿真回写",
        client_id: str = "default"
) -> List[Dict[str, Any]]:
    """获取指定机组的有效模型列表

    Args:
        factory_id: 机组ID
        name_filter: 模型名称过滤字符串
        client_id: 客户端实例ID

    Returns:
        List[Dict]: 模型列表
    """
    client = get_client(client_id)
    return await client.get_valid_models(factory_id=factory_id,
                                         name_filter=name_filter)


@mcp.tool
async def create_auto_writeback_task(
        task_name: str,
        factory_id: int,
        starttime: str,
        endtime: str,
        model_id: int,
        model_guid: str,
        model_name: str,
        model_category: str,
        interval: int = 60,
        continue_on_error: bool = True,
        client_id: str = "default"
) -> Dict[str, Any]:
    """创建自动回写任务

    Args:
        task_name: 任务名称
        factory_id: 机组ID
        starttime: 开始时间
        endtime: 结束时间
        model_id: 模型ID
        model_guid: 模型GUID
        model_name: 模型名称
        model_category: 模型类别代码
        interval: 回写间隔(秒)
        continue_on_error: 出错时是否继续
        client_id: 客户端实例ID

    Returns:
        Dict: 服务器响应
    """
    client = get_client(client_id)
    return await client.create_auto_writeback_task(
        task_name=task_name,
        factory_id=factory_id,
        starttime=starttime,
        endtime=endtime,
        model_id=model_id,
        model_guid=model_guid,
        model_name=model_name,
        model_category=model_category,
        interval=interval,
        continue_on_error=continue_on_error,
    )


@mcp.tool
async def delete_auto_writeback_task(
        task_id: int,
        client_id: str = "default"
) -> Dict[str, Any]:
    """删除自动回写任务

    Args:
        task_id: 任务ID
        client_id: 客户端实例ID

    Returns:
        Dict: 服务器响应
    """
    client = get_client(client_id)
    return await client.delete_auto_writeback_task(task_id=task_id)


@mcp.tool
async def start_auto_writeback_task(
        task_id: int,
        client_id: str = "default"
) -> Dict[str, Any]:
    """启动自动回写任务

    Args:
        task_id: 任务ID
        client_id: 客户端实例ID

    Returns:
        Dict: 服务器响应
    """
    client = get_client(client_id)
    return await client.start_auto_writeback_task(task_id=task_id)


@mcp.tool
async def writeback_run(
        factory_id: int,
        starttime: str,
        endtime: str,
        name_filter: str = "仿真回写",
        isdelete: bool = False,
        delete_delay: int = 300,
        client_id: str = "default"
):
    """批量执行回写任务

    Args:
        factory_id: 机组ID
        starttime: 开始时间
        endtime: 结束时间
        name_filter: 模型名称过滤字符串
        isdelete: 任务完成后是否删除
        delete_delay: 删除延迟(秒)
        client_id: 客户端实例ID
    """
    client = get_client(client_id)
    await client.writeback_run(
        factory_id=factory_id,
        starttime=starttime,
        endtime=endtime,
        name_filter=name_filter,
        isdelete=isdelete,
        delete_delay=delete_delay,
    )


@mcp.tool
async def format_datetime(dt_str: str) -> str:
    """将日期字符串转换为ISO 8601格式

    Args:
        dt_str: 日期字符串，格式为 "YYYY-MM-DD"

    Returns:
        str: ISO 8601格式的时间字符串
    """
    return format_datetime(dt_str)


@mcp.tool
async def close():
    """关闭所有客户端连接"""
    for client in clients.values():
        try:
            if hasattr(client, '_client') and client._client:
                await client._client.aclose()
        except Exception as e:
            pass
    clients.clear()


def get_service():
    return mcp


def get_service_info():
    return {
        "name": "simple_client",
        "version": "1.0.0",
        "description": "SIMPLE平台客户端服务",
        "methods": [
            "authorization",
            "get_valid_models",
            "create_auto_writeback_task",
            "delete_auto_writeback_task",
            "start_auto_writeback_task",
            "writeback_run",
            "format_datetime",
            "close"
        ]
    }


if __name__ == "__main__":
    logger.info("Starting MCP server...")
    logger.info("Server will be available at http://localhost:8001")
    mcp.run(transport="sse",
            host="0.0.0.0",
            port=8001)
