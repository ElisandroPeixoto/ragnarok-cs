import time
import httpx
from services.api_client import api, BASE_URL

API_PREFIX = "/api/v1/maps"
WAKE_ATTEMPTS = 24


class MapService:
    """Handles map-related API calls"""

    @staticmethod
    async def get_map(map_id: str) -> dict:
        return await api.get(f"{API_PREFIX}/{map_id}")

    @staticmethod
    def get_map_ids_sync() -> list[str]:
        """Sync on purpose: routes are registered at import time, before the event loop"""
        # a hosted backend may be asleep (Render's free plan): keep trying for up to two minutes
        for attempt in range(WAKE_ATTEMPTS):
            try:
                response = httpx.get(f"{BASE_URL}{API_PREFIX}/", timeout=15)
                response.raise_for_status()
                return [m["id"] for m in response.json()]
            except httpx.HTTPError:
                if attempt < WAKE_ATTEMPTS - 1 and not BASE_URL.startswith("http://localhost"):
                    time.sleep(5)
                else:
                    break
        return []