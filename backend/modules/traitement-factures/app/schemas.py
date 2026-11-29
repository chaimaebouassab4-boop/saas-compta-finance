
from pydantic import BaseModel
from datetime import datetime


class DocumentResponse(BaseModel):
    id: str
    filename: str
    status: str
    file_size: int
    created_at: datetime

    model_config = {
        "from_attributes": True
    }
