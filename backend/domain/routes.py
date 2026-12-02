from fastapi import APIRouter

from domain import replay_routes,trial_routes

router=APIRouter()
router.include_router(trial_routes.router)
router.include_router(replay_routes.router)
