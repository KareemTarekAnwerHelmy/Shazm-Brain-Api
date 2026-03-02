from typing import Any
from fastapi import APIRouter, Depends, HTTPException
import httpx
from app.services.frappe_client import FrappeClient, get_frappe_client

router = APIRouter()

@router.get("/users")
async def get_frappe_users(
    client: FrappeClient = Depends(get_frappe_client)
) -> Any:
    """
    Retrieve a list of users from the connected Frappe instance.
    """
    try:
        # Fetch standard User Doctypes, just pulling standard fields
        users = await client.get_list(
            doctype="User", 
            fields=["name", "email", "first_name", "last_name", "enabled"]
        )
        return {"users": users}
    except httpx.HTTPError as e:
        raise HTTPException(status_code=500, detail=f"Failed to communicate with Frappe: {str(e)}")
