from typing import Literal,Optional

from pydantic import BaseModel,ConfigDict,Field,model_validator

PRECISION_ALIASES=("instrument_precision","instrument_precision_mm","precision_mm","precision",
                   "extension_precision_mm","extension_precision","resolution_mm","resolution")


class Body(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False,str_strip_whitespace=True)


class PrecisionBody(Body):
    """A body that accepts the instrument accuracy under any common name."""
    instrument_precision:Optional[float]=Field(default=None,gt=0,le=10)

    @model_validator(mode="before")
    @classmethod
    def _collect_precision(cls,data):
        if not isinstance(data,dict):
            return data
        found=data.get("instrument_precision")
        remaining=dict(data)
        for alias in PRECISION_ALIASES:
            if alias in remaining:
                if found is None:
                    found=remaining[alias]
                remaining.pop(alias)
        if found is not None:
            remaining["instrument_precision"]=found
        return remaining


class TrialInput(PrecisionBody):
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


class PrecisionInput(PrecisionBody):
    pass
