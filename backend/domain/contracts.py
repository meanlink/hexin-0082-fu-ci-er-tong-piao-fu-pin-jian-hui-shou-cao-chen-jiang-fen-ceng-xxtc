from typing import Annotated,Literal

from pydantic import BaseModel,ConfigDict,Field


class Body(BaseModel):
    model_config=ConfigDict(extra="forbid",str_strip_whitespace=True,allow_inf_nan=False)


Depth=Annotated[float,Field(gt=0,le=200)]


class DepthSample(Body):
    piece_id:int=Field(ge=1)
    depth_cm:float=Field(gt=0,le=200)


class DepthInput(Body):
    round_code:str=Field(pattern=r"^[A-Z0-9-]{3,30}$")
    readings:list[DepthSample]=Field(min_length=2,max_length=40)


class Item(Body):
    piece_id:int=Field(ge=1)
    bin:Literal["shallow","deep","middle"]


class TrayInput(Body):
    found:list[Item]=Field(min_length=1,max_length=40)


class PieceReadings(Body):
    piece_id:int=Field(ge=1)
    trip_id:Annotated[int,Field(ge=1)]|None=None
    depths:list[Depth]=Field(min_length=1,max_length=40)


class SealInput(Body):
    piece_id:int=Field(ge=1)
    bin:Literal["shallow","deep","middle"]


class UnsealInput(Body):
    piece_id:int=Field(ge=1)
