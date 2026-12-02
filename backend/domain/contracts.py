from typing import Literal

from pydantic import BaseModel,ConfigDict,Field


class Body(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False,str_strip_whitespace=True)


class TrialInput(Body):
    board_id:int=Field(ge=1)
    cord_id:int=Field(ge=1)
    trial_code:str=Field(pattern=r"^[A-Z0-9-]{3,30}$")


class ReplayInput(Body):
    cord_id:int=Field(ge=1)
    knot:Literal["square","bowline","clove"]
    tail_mm:float=Field(ge=6,le=120)
    extension_mm:float=Field(ge=0,le=30)
    peak_pull:float=Field(ge=1,le=60)


class KitInput(Body):
    bag_code:str=Field(pattern=r"^[A-Z0-9-]{3,30}$")
