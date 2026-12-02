from pydantic import BaseModel


class PostId(BaseModel):
    post_id: int


class CreateBody(BaseModel):
    title: str
