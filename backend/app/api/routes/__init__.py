from fastapi import APIRouter

from app.api.routes import account, chat, learning, planning

router = APIRouter(prefix="/v1")
for module in (account, chat, planning, learning):
    router.include_router(module.router)
