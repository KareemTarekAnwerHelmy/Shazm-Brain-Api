import httpx
from typing import Any, Dict, Optional
from app.core.config import settings

class FrappeClient:
    """Client for interacting with the Frappe REST API."""

    def __init__(self):
        self.base_url = settings.FRAPPE_URL.rstrip('/')
        self.headers = {
            "Authorization": f"token {settings.FRAPPE_API_KEY}:{settings.FRAPPE_API_SECRET}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        self.client = httpx.AsyncClient(headers=self.headers, base_url=self.base_url)

    async def get_document(self, doctype: str, name: str) -> Dict[str, Any]:
        """Fetch a single document from Frappe."""
        url = f"/api/resource/{doctype}/{name}"
        response = await self.client.get(url)
        response.raise_for_status()
        return response.json().get("data", {})

    async def get_list(self, doctype: str, filters: Optional[Dict] = None, fields: Optional[list] = None) -> list[Dict[str, Any]]:
        """Fetch a list of documents with optional filters and fields."""
        url = f"/api/resource/{doctype}"
        params = {}
        if filters:
            params["filters"] = str(filters)
        if fields:
            params["fields"] = str(fields)
            
        response = await self.client.get(url, params=params)
        response.raise_for_status()
        return response.json().get("data", [])

    async def create_document(self, doctype: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new document in Frappe."""
        url = f"/api/resource/{doctype}"
        response = await self.client.post(url, json=data)
        response.raise_for_status()
        return response.json().get("data", {})
        
    async def update_document(self, doctype: str, name: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing document in Frappe."""
        url = f"/api/resource/{doctype}/{name}"
        response = await self.client.put(url, json=data)
        response.raise_for_status()
        return response.json().get("data", {})

    async def close(self):
        """Close the underlying HTTP client."""
        await self.client.aclose()

# Dependency override
async def get_frappe_client() -> FrappeClient:
    client = FrappeClient()
    try:
        yield client
    finally:
        await client.close()
