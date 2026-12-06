import os
import httpx


# the backend: RCS_API_URL on a hosted deploy (Render), the local backend otherwise
BASE_URL = os.getenv("RCS_API_URL", "http://localhost:8001").rstrip("/")
# httpx's default timeout is 5 s: too short for a hosted backend that is waking up
TIMEOUT = httpx.Timeout(60.0, connect=30.0)
api_client = httpx.AsyncClient(base_url=BASE_URL, timeout=TIMEOUT)


class ApiError(Exception):
    """Raised when an error occurs while making a request to the API"""
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"[{status_code}] {detail}")


class ApiClient:
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url
        self._client = httpx.AsyncClient(base_url=self.base_url, timeout=TIMEOUT)

    @staticmethod
    async def _handle(response: httpx.Response):
        """Centralized error handling so callers don't repeat status checks"""
        if response.is_error:
            raise ApiError(response.status_code, response.text)
        if response.status_code == 204 or not response.content:
            return None
        return response.json()

    async def get(self, path: str, params: dict | None = None) -> dict:
        response = await self._client.get(path, params=params)
        return await self._handle(response)

    async def post(self, path: str, json: dict | None = None) -> dict:
        response = await self._client.post(path, json=json)
        return await self._handle(response)

    async def patch(self, path: str, json: dict | None = None) -> dict:
        response = await self._client.patch(path, json=json)
        return await self._handle(response)

    async def delete(self, path: str) -> None:
        response = await self._client.delete(path)
        await self._handle(response)

    async def delete_json(self, path: str):
        """DELETE for routes that answer with a body (e.g. the inventory after destroying an item)"""
        response = await self._client.delete(path)
        return await self._handle(response)


api = ApiClient()
