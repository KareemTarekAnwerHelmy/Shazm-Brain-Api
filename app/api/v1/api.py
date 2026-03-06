from fastapi import APIRouter
from app.api.v1.endpoints import users, frappe, auth, analysis, clients, legal, modules, generator, settings

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(frappe.router, prefix="/frappe", tags=["frappe"])
api_router.include_router(analysis.router, prefix="/analysis", tags=["analysis"])
api_router.include_router(clients.router, prefix="/clients", tags=["clients"])
api_router.include_router(legal.router, prefix="/legal", tags=["legal"])
api_router.include_router(modules.router, prefix="/modules", tags=["modules"])
api_router.include_router(generator.router, prefix="/generator", tags=["generator"])
api_router.include_router(settings.router, prefix="/settings", tags=["settings"])

