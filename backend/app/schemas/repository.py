from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class AnalyzeRequest(BaseModel):
    url: str = Field(max_length=500)

class RepositoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    owner: str
    name: str
    url: str
    description: str | None
    stars: int
    forks: int
    languages: dict | None
    repo_created_at: datetime | None
    repo_updated_at: datetime | None

class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    repository_id: int
    status: str
    progress: int
    error: str | None
