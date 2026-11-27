from typing import Optional
from pydantic import BaseModel


class AdminResponse(BaseModel):
    id: str
    user_id: str
    full_name: str
    email: Optional[str] = None
    is_super_admin: bool

    model_config = {"from_attributes": True}
