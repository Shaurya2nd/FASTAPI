import uuid
from datetime import datetime

from pydantic import BaseModel
from fastapi_users import schemas


class PostCreate(BaseModel):
    caption: str | None = None


class PostResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    caption: str | None = None
    url: str
    file_type: str
    file_name: str
    created_at: datetime

    model_config = {"from_attributes": True}


class UserRead(schemas.BaseUser[uuid.UUID]):
    pass


class UserCreate(schemas.BaseUserCreate):
    pass


class UserUpdate(schemas.BaseUserUpdate):
    pass