from fastapi import APIRouter

from domain import seal_routes,tank_routes,tray_routes

router=APIRouter()
router.include_router(tank_routes.router)
router.include_router(tray_routes.router)
router.include_router(seal_routes.router)
