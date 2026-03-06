from pydantic import BaseModel


class SystemModuleSchema(BaseModel):
    id: int
    name: str
    status: str | None = None
    phase: str | None = None
    description: str | None = None
    progress: int = 0
    icon: str | None = None

    model_config = {"from_attributes": True}
