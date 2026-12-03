from fastapi import APIRouter,Depends

from core.access import allow
from core.db import transaction
from domain import kit_desk,trials
from domain.contracts import KitInput,TrialInput

router=APIRouter(tags=["Training boards and packed kits"])


@router.get("/boards")
def boards(_user=Depends(allow())):
    with transaction() as conn:
        return conn.execute("SELECT * FROM writing_boards ORDER BY code").fetchall()


@router.get("/cord-sleeves")
def cords(_user=Depends(allow())):
    with transaction() as conn:
        return conn.execute("SELECT * FROM cord_sleeves ORDER BY code").fetchall()


@router.post("/board-trials",status_code=201)
def create(body:TrialInput,user=Depends(allow("operator"))):
    with transaction() as conn:
        return trials.open_trial(conn,body,user["id"])


@router.get("/board-trials/{key}")
def detail(key:int,_user=Depends(allow())):
    with transaction() as conn:
        return trials.detail(conn,key)


@router.get("/board-trials/{key}/kit")
def kit(key:int,_user=Depends(allow())):
    with transaction() as conn:
        return kit_desk.verify(conn,key)


@router.post("/board-trials/{key}/pack",status_code=201)
def packing(key:int,body:KitInput,user=Depends(allow("admin"))):
    with transaction() as conn:
        return kit_desk.pack(conn,key,body,user["id"])
