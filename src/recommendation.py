from pydantic import BaseModel


class Recommendation(BaseModel):
    target: str
    offset: int
    expected_revision: int
