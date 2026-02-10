from pydantic import BaseModel, Field, field_serializer
from datetime import datetime, timezone

class PostBase(BaseModel):
    author: str
    title: str
    content: str
    date_posted: datetime | str = Field(
        default_factory=lambda: datetime.now(timezone.utc))
    @field_serializer('date_posted')
    def format_data(self, value:datetime | str):
        if isinstance(value, str):
            try:
                value = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except Exception:
                return value 
        return value.strftime("%B %d, %Y")



class ResponsePost(PostBase):
    id: int