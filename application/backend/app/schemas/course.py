from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CourseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    credits: int
    capacity: int
    registered: int
    schedule: str


class CoursePage(BaseModel):
    items: list[CourseOut]
    page: int
    page_size: int
    total: int


class RegisterRequest(BaseModel):
    # user_id luôn lấy từ phiên đã xác thực.
    model_config = ConfigDict(extra="forbid")
    course_id: int = Field(strict=True, gt=0, le=2147483647)


class Receipt(BaseModel):
    id: int
    course_id: int
    registered_at: datetime


class Enrollment(BaseModel):
    id: int
    course: CourseOut
    registered_at: datetime


class MyRegistrations(BaseModel):
    items: list[Enrollment]
