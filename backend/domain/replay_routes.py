from fastapi import APIRouter,Depends

from core.access import allow
from core.db import transaction
from domain import replay_store,replays
from domain.contracts import PrecisionInput,ReplayInput

router=APIRouter(tags=["Primary and independent pull replays"])


@router.get("/pull-replays/{key}")
def evidence(key:int,_user=Depends(allow())):
    with transaction() as conn:
        return replay_store.get(conn,key)


@router.post("/board-trials/{key}/primary",status_code=202)
def initial(key:int,body:ReplayInput,user=Depends(allow("operator"))):
    with transaction() as conn:
        return replays.queue(conn,key,body,user["id"],"primary")


@router.post("/board-trials/{key}/witness",status_code=202)
def repeat(key:int,body:ReplayInput,user=Depends(allow("admin"))):
    with transaction() as conn:
        return replays.queue(conn,key,body,user["id"],"witness")


@router.post("/board-trials/{key}/precision",status_code=202)
def precision(key:int,body:PrecisionInput,user=Depends(allow("admin"))):
    with transaction() as conn:
        return replays.correct_precision(conn,key,body.instrument_precision)


@router.post("/board-trials/{key}/recalculate",status_code=202)
def recalculate(key:int,user=Depends(allow("admin"))):
    with transaction() as conn:
        return replays.retry_recalculation(conn,key)
