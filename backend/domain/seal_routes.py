from fastapi import APIRouter,Depends

from core.access import allow
from core.db import transaction
from domain import sealing
from domain.contracts import PieceReadings,SealInput,UnsealInput

router=APIRouter(tags=["Per-piece sealing and group certificates"])


@router.post("/float-groups/{key}/readings",status_code=201)
def record(key:int,body:PieceReadings,_user=Depends(allow("operator"))):
    with transaction() as conn:
        return sealing.record_readings(conn,key,body)


@router.get("/float-groups/{key}/trips")
def list_trips(key:int,_user=Depends(allow())):
    with transaction() as conn:
        return sealing.trips(conn,key)


@router.post("/float-groups/{key}/seals",status_code=201)
def seal_piece(key:int,body:SealInput,user=Depends(allow("admin"))):
    with transaction() as conn:
        return sealing.seal(conn,key,body,user["id"])


@router.get("/float-groups/{key}/seals")
def list_seals(key:int,_user=Depends(allow())):
    with transaction() as conn:
        return sealing.seals(conn,key)


@router.post("/float-groups/{key}/unseals",status_code=201)
def unseal_piece(key:int,body:UnsealInput,user=Depends(allow("admin"))):
    with transaction() as conn:
        return sealing.unseal(conn,key,body,user["id"])


@router.post("/float-groups/{key}/certificate",status_code=201)
def sign_certificate(key:int,user=Depends(allow("admin"))):
    with transaction() as conn:
        return sealing.sign(conn,key,user["id"])


@router.get("/float-groups/{key}/certificate")
def show_certificate(key:int,_user=Depends(allow())):
    with transaction() as conn:
        return sealing.certificate(conn,key)
