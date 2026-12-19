from pydantic import BaseModel

class Message(BaseModel):
    message: str
    thread_id: str | None = None