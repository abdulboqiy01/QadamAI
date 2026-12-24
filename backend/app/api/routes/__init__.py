from fastapi import APIRouter

from app.api.routes import account, chat, planning

router = APIRouter(prefix="/v1")
for module in (account, chat, planning):
    router.include_router(module.router)
