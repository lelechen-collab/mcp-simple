"""通过大模型调用MCP服务的示例（HTTP直接调用版）"""
import asyncio
import httpx
from typing import List, Dict, Any, Tuple

from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import Tool, StructuredTool
from pydantic import BaseModel
from langgraph.checkpoint.memory import InMemorySaver

from utils.logger import logger


class MCPAgent:
    """MCP服务智能代理"""

    def __init__(self, SYSTEM_PROMPT, MCP_CONFIG, LLM_CONFIG):
        self.MCP_CONFIG = MCP_CONFIG
        self.llm = ChatOpenAI(
            model=LLM_CONFIG["model"],
            temperature=LLM_CONFIG["temperature"],
            api_key=LLM_CONFIG["api_key"],
            base_url=LLM_CONFIG["base_url"],
        )
        self.system_prompt = SYSTEM_PROMPT
        self.sample_prompt = []
        self.tools = []
        self.agent = None

    async def connect(self):
        """连接MCP服务"""
        try:
            from fastmcp import Client
            from fastmcp.client.transports import SSETransport

            base_url = self.MCP_CONFIG['url']
            transport = SSETransport(
                url=f"{base_url}/sse",
            )

            client = Client(transport=transport)

            async with client:
                tools = await client.list_tools()
                logger.info(f"成功获取到 {len(tools)} 个工具")

                self.tools = []
                for tool in tools:
                    tool_func = self._create_tool_func(tool.name)

                    lc_tool = StructuredTool(
                        name=tool.name,
                        description=tool.description,
                        func=tool_func,
                        args_schema=BaseModel
                    )
                    self.tools.append(lc_tool)
                    logger.info(f"  - {tool.name}: {tool.description}")

                logger.info(f"成功从 MCP 加载工具：{len(self.tools)} 个")

        except Exception as e:
            logger.error(f"连接MCP失败：{str(e)}")
            logger.info("使用默认工具列表")
            tools_data = [
                {"name": "get_valid_models", "description": "获取指定机组的有效模型列表"},
                {"name": "create_auto_writeback_task", "description": "创建自动回写任务"},
                {"name": "writeback_run", "description": "批量执行回写任务"}
            ]

            for tool_info in tools_data:
                tool_func = self._create_tool_func(tool_info["name"])

                tool = Tool(
                    name=tool_info["name"],
                    description=tool_info["description"],
                    func=tool_func
                )
                self.tools.append(tool)

            logger.info(f"Connected to MCP service, found {len(self.tools)} tools")

    async def _call_mcp_tool(self, tool_name, kwargs):
        """调用MCP工具"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.MCP_CONFIG['url']}/sse",
                    json={
                        "toolcall": {
                            "thought": "",
                            "name": tool_name,
                            "params": kwargs
                        }
                    }
                )
                response.raise_for_status()
                return response.json()
        except Exception as e:
            return {"error": str(e)}

    def _create_tool_func(self, tool_name):
        """创建工具函数"""

        def tool_func(*args, **kwargs):
            try:
                final_kwargs = {}

                logger.info(f"调用工具 {tool_name}，args: {args}, kwargs: {kwargs}")

                if args:
                    if len(args) == 1 and isinstance(args[0], dict):
                        final_kwargs = args[0]
                        logger.info(f"使用位置参数作为kwargs: {final_kwargs}")
                    elif len(args) == 2:
                        final_kwargs = {
                            "factory_id": args[0],
                            "name_filter": args[1]
                        }
                        logger.info(f"使用两个位置参数: {final_kwargs}")
                    else:
                        final_kwargs = kwargs
                        logger.info(f"使用kwargs: {final_kwargs}")
                else:
                    if 'args' in kwargs and isinstance(kwargs['args'], dict):
                        final_kwargs = kwargs['args']
                        logger.info(f"使用kwargs['args']作为kwargs: {final_kwargs}")
                    else:
                        final_kwargs = kwargs
                        logger.info(f"使用kwargs: {final_kwargs}")

                from simple.simple_client import AsyncSimpleClient

                async def async_tool_func():
                    async with AsyncSimpleClient() as client:
                        if not client._token:
                            await client.authorization()

                        if tool_name == "get_valid_models":
                            result = await client.get_valid_models(
                                final_kwargs.get("factory_id"),
                                final_kwargs.get("name_filter", "仿真回写")
                            )
                        elif tool_name == "create_auto_writeback_task":
                            result = await client.create_auto_writeback_task(
                                task_name=final_kwargs.get("task_name"),
                                factory_id=final_kwargs.get("factory_id"),
                                starttime=final_kwargs.get("starttime"),
                                endtime=final_kwargs.get("endtime"),
                                model_id=final_kwargs.get("model_id"),
                                model_guid=final_kwargs.get("model_guid"),
                                model_name=final_kwargs.get("model_name"),
                                model_category=final_kwargs.get("model_category"),
                                interval=final_kwargs.get("interval", 60),
                                continue_on_error=final_kwargs.get("continue_on_error", True)
                            )
                        elif tool_name == "writeback_run":
                            result = await client.writeback_run(
                                factory_id=final_kwargs.get("factory_id"),
                                starttime=final_kwargs.get("starttime"),
                                endtime=final_kwargs.get("endtime"),
                                name_filter=final_kwargs.get("name_filter", "仿真回写"),
                                isdelete=final_kwargs.get("isdelete", False),
                                delete_delay=final_kwargs.get("delete_delay", 300)
                            )
                        else:
                            result = {"error": f"Unknown tool: {tool_name}"}

                        logger.info(f"工具 {tool_name} 返回结果: {result}")
                        return result

                import asyncio
                import concurrent.futures

                def run_async():
                    return asyncio.run(async_tool_func())

                with concurrent.futures.ThreadPoolExecutor() as executor:
                    result = executor.submit(run_async).result()

                return result
            except Exception as e:
                logger.error(f"调用工具 {tool_name} 时出错: {str(e)}")
                return {"error": str(e)}

        return tool_func

    def agent_init(self):
        """初始化MCP代理"""
        if not self.tools:
            raise ValueError("No tools available, please connect to MCP service first")

        self.agent = create_agent(
            model=self.llm,
            tools=self.tools,
            checkpointer=InMemorySaver(),
        )

    def sample_prompt_insert(self, sample_request: str, sample_response: str):
        """插入样本提示"""
        self.sample_prompt.append(
            {'role': 'system', 'content': f'现在有一些输入输出的例子，输入是：{sample_request}，输出是：{sample_response}'}
        )

    def sample_prompt_delete(self, position):
        """删除样本提示"""
        if position < 0 or position >= len(self.sample_prompt):
            raise ValueError("无效的位置索引")

        removed = self.sample_prompt.pop(position)
        return removed['content']

    async def agent_invoke(self, query: str, thread_id: str = "default"):
        """执行MCP操作"""
        if not self.agent:
            raise ValueError("Agent not initialized, please call agent_init() first")

        full_response = {"messages": []}

        if self.sample_prompt:
            messages = self.sample_prompt + [{"role": "user", "content": query}]
        else:
            messages = [{"role": "user", "content": query}]

        try:
            for chunk in self.agent.stream(
                    {"messages": messages},
                    {"configurable": {"thread_id": thread_id}}
            ):
                logger.debug(f"Chunk: {chunk}")

                if 'model' in chunk and 'messages' in chunk['model']:
                    for message in chunk['model']['messages']:
                        if hasattr(message, 'tool_calls') and message.tool_calls:
                            for tool_call in message.tool_calls:
                                if isinstance(tool_call, dict):
                                    tool_name = tool_call.get('name')
                                    tool_args = tool_call.get('args', {})
                                else:
                                    tool_name = tool_call.name
                                    tool_args = tool_call.args

                                logger.info(f"处理工具调用: {tool_name}, 参数: {tool_args}")

                                tool = next((t for t in self.tools if t.name == tool_name), None)
                                if tool:
                                    result = tool.func(tool_args)
                                    logger.info(f"工具 {tool_name} 返回结果: {result}")

                full_response.update(chunk)

            result_content = self.parse_result(full_response)
            return full_response, result_content
        except Exception as e:
            logger.error(f"Error in agent_invoke: {str(e)}")
            return {"error": str(e)}, f"Error: {str(e)}"

    def parse_result(self, raw_result: Dict[str, Any]):
        """解析大模型生成的结果"""
        try:
            if 'messages' in raw_result and raw_result['messages']:
                messages = raw_result['messages']
            elif 'model' in raw_result and 'messages' in raw_result['model'] and raw_result['model']['messages']:
                messages = raw_result['model']['messages']
            else:
                return "错误：未收到模型响应"

            last_message = messages[-1]
            if hasattr(last_message, 'content'):
                content = last_message.content
            elif isinstance(last_message, dict) and 'content' in last_message:
                content = last_message['content']
            else:
                return "错误：无法获取消息内容"

            return content
        except Exception as e:
            return f"解析错误：{str(e)}"


async def test_tool_directly():
    """直接测试工具调用"""
    logger.info("Testing tool call directly...")

    SYSTEM_PROMPT = "你是一个智能助手，负责调用MCP服务来执行SIMPLE平台的操作。"
    MCP_CONFIG = {
        "url": "http://localhost:8001"
    }
    LLM_CONFIG = {
        "model": "qwen3-32B",
        "temperature": 0.01,
        "api_key": "sk-6aP9xT2mQv1sRb8Zc4NyUe0Lf7Hk3Wd5",
        "base_url": "http://10.67.74.45:8001/v1"
    }

    agent = MCPAgent(SYSTEM_PROMPT, MCP_CONFIG, LLM_CONFIG)
    await agent.connect()

    logger.info("\nTesting tool function directly...")
    tool_func = agent._create_tool_func("get_valid_models")
    result = tool_func({"factory_id": 31, "name_filter": "仿真回写"})
    logger.info(f"Tool function result: {result}")


async def main():
    """主函数"""
    logger.info("Starting LLM MCP example with HTTP direct call...")

    SYSTEM_PROMPT = "你是一个智能助手，负责调用MCP服务来执行SIMPLE平台的操作。"
    MCP_CONFIG = {
        "url": "http://localhost:8001"
    }
    LLM_CONFIG = {
        "model": "qwen3-32B",
        "temperature": 0.01,
        "api_key": "sk-6aP9xT2mQv1sRb8Zc4NyUe0Lf7Hk3Wd5",
        "base_url": "http://10.67.74.45:8001/v1"
    }

    agent = MCPAgent(SYSTEM_PROMPT, MCP_CONFIG, LLM_CONFIG)
    await agent.connect()
    agent.agent_init()

    agent.sample_prompt_insert(
        "获取机组31的仿真回写模型列表",
        "调用get_valid_models工具，参数factory_id=31, name_filter='仿真回写'"
    )

    logger.info("\nExample 1: Getting valid models")
    full_response, result = await agent.agent_invoke("获取机组31的仿真回写模型列表")
    logger.info("Result: " + result)

    logger.info("\nExample 2: Creating auto writeback task")
    full_response, result = await agent.agent_invoke(
        "创建一个回写任务，任务名称为Test Task，机组ID为31，开始时间为2025-01-01T15:57:58.745Z，结束时间为2025-01-02T15:57:58.745Z，模型ID为123，模型GUID为test_guid，模型名称为Test Model，模型类别为DIC_MODEL_CAT_EVENT"
    )
    logger.info("Result: " + result)

    logger.info("\nExample 3: Running batch writeback")
    full_response, result = await agent.agent_invoke(
        "为机组31执行批量回写任务，时间范围从2025-01-01T15:57:58.745Z到2025-01-02T15:57:58.745Z，只处理仿真回写模型"
    )
    logger.info("Result: " + result)


if __name__ == "__main__":
    asyncio.run(main())
    asyncio.run(test_tool_directly())
