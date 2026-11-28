from fastapi import APIRouter

from app.routers.auth import router as auth_router
from app.routers.cadastros import router as cadastros_router
from app.routers.moedas import router as moedas_router
from app.routers.professores import router as professores_router
from app.routers.vantagens import router as vantagens_router

router = APIRouter()
router.include_router(auth_router)
router.include_router(cadastros_router)
router.include_router(professores_router)
router.include_router(moedas_router)
router.include_router(vantagens_router)
