import asyncio
import httpx
import json
import os
from datetime import datetime, timezone
from utils.logger import logger

try:
    from dotenv import load_dotenv
    load_dotenv()
    logger.debug("Loaded environment variables from .env file")
except ImportError:
    logger.warning("python-dotenv not installed, skipping .env file loading")

ENDPOINTS = {
    "login": "/api/amAuthenticate",
    "power_models": "/api/v2/power-models",
    "writeback_save": "/api/scheduler/writeback/save",
    "writeback_delete": "/api/scheduler/writeback/{task_id}",
    "writeback_start": "/api/scheduler/writeback/start",
}


class AsyncSimpleClient:
    """SIMPLE平台异步客户端类，用于访问SIMPLE平台的API接口。

    该类提供了异步方式的登录认证、获取模型列表、创建/删除/启动回写任务等功能。
    默认连接到 10.8.2.64:1100 服务器。

    Attributes:
        SIMPLE_ADDRESS: 默认服务器地址
        SIMPLE_USERNAME: 默认用户名
        SIMPLE_PASSWORD: 默认密码
        SIMPLE_TIMEOUT: 默认请求超时时间(秒)
    """

    SIMPLE_ADDRESS = os.getenv("SIMPLE_ADDRESS", "10.8.2.64:1100")
    SIMPLE_USERNAME = os.getenv("SIMPLE_USERNAME", "admin")
    SIMPLE_PASSWORD = os.getenv("SIMPLE_PASSWORD", "")
    SIMPLE_TIMEOUT = int(os.getenv("SIMPLE_TIMEOUT", "30"))

    def __init__(
            self,
            address: str = None,
            username: str = None,
            password: str = None,
            timeout: int = None,
    ):
        """初始化AsyncSimpleClient实例。

        Args:
            address: 服务器地址，格式为 "host:port"，默认使用 SIMPLE_ADDRESS
            username: 登录用户名，默认使用 SIMPLE_USERNAME
            password: 登录密码，默认使用 SIMPLE_PASSWORD
            timeout: 请求超时时间(秒)，默认使用 SIMPLE_TIMEOUT
        """
        self.address = address or self.SIMPLE_ADDRESS
        self.username = username or self.SIMPLE_USERNAME
        self.password = password or self.SIMPLE_PASSWORD
        self.timeout = timeout or self.SIMPLE_TIMEOUT
        self._token: str = None
        self._client: httpx.AsyncClient = None

    async def __aenter__(self):
        self._client = httpx.AsyncClient()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._client:
            await self._client.aclose()

    @property
    def _headers(self) -> dict:
        """获取基础HTTP请求头。"""
        return {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    @property
    def _auth_headers(self) -> dict:
        """获取带认证的HTTP请求头。"""
        headers = self._headers.copy()
        headers["Authorization"] = f"Bearer {self._token}"
        return headers

    def _build_url(self, endpoint: str) -> str:
        """构建完整的API URL。"""
        return f"http://{self.address}{endpoint}"

    async def authorization(self) -> str:
        """登录并获取认证token。"""
        try:
            response = await self._client.post(
                url=self._build_url(ENDPOINTS["login"]),
                headers=self._headers,
                json={"username": self.username, "password": self.password},
                timeout=self.timeout,
            )
            response.raise_for_status()
            self._token = response.json()["data"]["id_token"]
            return self._token
        except httpx.HTTPError as e:
            logger.error(f"Login failed: {str(e)}")
            raise
        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"Invalid response format: {str(e)}")
            raise

    async def get_valid_models(self, factory_id: int, name_filter: str = "仿真回写") -> list:
        """获取指定工厂的有效模型列表。"""
        if not self._token:
            await self.authorization()

        try:
            response = await self._client.get(
                self._build_url(ENDPOINTS["power_models"]),
                headers=self._auth_headers,
                params={"factoryId": factory_id},
                timeout=self.timeout,
            )
            response.raise_for_status()
            data_json = response.json()

            if not data_json["data"]:
                logger.warning("no valid models found")
                return []
            return [item for item in data_json["data"] if name_filter in item["mdName"]]
        except httpx.HTTPError as e:
            logger.error(f"Failed to get valid models: {str(e)}")
            return []
        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"Invalid response format: {str(e)}")
            return []

    async def create_auto_writeback_task(
            self,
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
    ) -> dict:
        """创建自动回写任务。"""
        if not self._token:
            await self.authorization()

        data_json = {
            "plantId": factory_id,
            "name": task_name,
            "writeBackModels": [
                {
                    "modelId": model_id,
                    "modelGuid": model_guid,
                    "modelName": model_name,
                    "modelCategory": model_category,
                }
            ],
            "startTime": starttime,
            "endTime": endtime,
            "interval": interval,
            "continueOnError": continue_on_error,
        }

        for attempt in range(3):
            try:
                r = await self._client.post(
                    url=self._build_url(ENDPOINTS["writeback_save"]),
                    headers=self._auth_headers,
                    json=data_json,
                    timeout=self.timeout,
                )
                r.raise_for_status()
                return r.json()
            except httpx.HTTPError as e:
                logger.error(f"Failed to create writeback task (attempt {attempt + 1}/3): {str(e)}")
                if attempt < 2:
                    await asyncio.sleep(10 * (2 ** attempt))
                else:
                    raise
            except (json.JSONDecodeError, KeyError) as e:
                logger.error(f"Invalid response format: {str(e)}")
                raise

    async def delete_auto_writeback_task(self, task_id: int) -> dict:
        """删除自动回写任务。"""
        if not self._token:
            await self.authorization()

        try:
            r = await self._client.delete(
                self._build_url(ENDPOINTS["writeback_delete"].format(task_id=task_id)),
                headers=self._auth_headers,
                timeout=self.timeout,
            )
            r.raise_for_status()
            return r.json()
        except httpx.HTTPError as e:
            logger.error(f"Failed to delete writeback task: {str(e)}")
            raise
        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"Invalid response format: {str(e)}")
            raise

    async def start_auto_writeback_task(self, task_id: int) -> dict:
        """启动自动回写任务。"""
        if not self._token:
            await self.authorization()

        for attempt in range(3):
            try:
                r = await self._client.get(
                    self._build_url(f"{ENDPOINTS['writeback_start']}?id={task_id}"),
                    headers=self._auth_headers,
                    timeout=self.timeout,
                )
                r.raise_for_status()
                return r.json()
            except httpx.HTTPError as e:
                logger.error(f"Failed to start writeback task (attempt {attempt + 1}/3): {str(e)}")
                if attempt < 2:
                    await asyncio.sleep(10 * (2 ** attempt))
                else:
                    raise
            except (json.JSONDecodeError, KeyError) as e:
                logger.error(f"Invalid response format: {str(e)}")
                raise

    async def writeback_run(
            self,
            factory_id: int,
            starttime: str,
            endtime: str,
            name_filter: str = "仿真回写",
            isdelete: bool = False,
            delete_delay: int = 300,
    ):
        """批量执行回写任务。"""
        try:
            models = await self.get_valid_models(factory_id, name_filter)
            if not models:
                logger.warning(f"No valid models found for factory {factory_id}")
                return

            for item in models:
                try:
                    task_name = f"Dataintegration_{item['mdName']}({starttime}_{endtime})"
                    r_json = await self.create_auto_writeback_task(
                        task_name=task_name,
                        factory_id=factory_id,
                        starttime=starttime,
                        endtime=endtime,
                        model_id=item["id"],
                        model_name=item["mdName"],
                        model_guid=item["runtimeModelGuid"],
                        model_category=item["mdCategoryCode"],
                    )
                    await asyncio.sleep(2)
                    r_json_ = await self.start_auto_writeback_task(r_json["data"]["id"])
                    if r_json_["code"] == 200:
                        logger.info(f'Successfully: {r_json_["data"]["name"]}!!!')
                    else:
                        logger.error(f'Error: {r_json_["data"]["name"]}!!!')
                    await asyncio.sleep(2)
                    if isdelete:
                        await asyncio.sleep(delete_delay)
                        await self.delete_auto_writeback_task(r_json["data"]["id"])
                except Exception as e:
                    logger.error(f"Error processing model {item.get('mdName', 'Unknown')}: {str(e)}")
                    continue
            logger.info("Successfully: Auto Write Back!!!")
        except Exception as e:
            logger.error(f"Writeback run failed: {str(e)}")


def format_datetime(dt_str):
    """将日期字符串转换为ISO 8601格式。"""
    dt = datetime.strptime(dt_str, "%Y-%m-%d")
    dt = dt.replace(hour=15, minute=57, second=58, microsecond=745000, tzinfo=timezone.utc)
    return dt.isoformat().replace('+00:00', 'Z')


async def main():
    """异步主函数示例。"""
    factory_id = 31
    starttime = "2020-01-10"
    endtime = "2020-01-10"

    formatted_starttime = format_datetime(starttime)
    formatted_endtime = format_datetime(endtime)
    logger.info(f"Formatted starttime: {formatted_starttime}")
    logger.info(f"Formatted endtime: {formatted_endtime}")

    async with AsyncSimpleClient() as client:
        models = await client.get_valid_models(factory_id, name_filter='CCPP#2-YIXING-HCQ')
        for item in models:
            r_json = await client.create_auto_writeback_task(
                factory_id=factory_id,
                task_name=(
                        "Dataintegration_" + item["mdName"] + "(" + formatted_starttime + "_" + formatted_endtime + ")"
                ),
                model_id=item["id"],
                model_name=item["mdName"],
                model_guid=item["runtimeModelGuid"],
                model_category=item["mdCategoryCode"],
                starttime=formatted_starttime,
                endtime=formatted_endtime,
            )
            r_json = await client.start_auto_writeback_task(r_json["data"]["id"])
            logger.info(r_json)


async def my():
    async with AsyncSimpleClient() as client:
        models = await client.get_valid_models(factory_id=31)
        return models


if __name__ == "__main__":
    result = asyncio.run(my())
    logger.info(f"Models result: {result}")
