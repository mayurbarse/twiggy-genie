
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str
    content: str


class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[ChatMessage] = Field(default_factory=list)


class AgentChatResponse(BaseModel):
    response: str
    tool_calls: list[dict] = Field(default_factory=list)
    requires_confirmation: bool = False

