from fastapi import APIRouter, Depends, Path, Query

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.dependencies import AuthError, require_student
from app.database.connection import get_db
from app.models import Course
from app.schemas.course import CourseOut, CoursePage


router = APIRouter(
    prefix="/api/courses",
    tags=["Courses"],
    dependencies=[Depends(require_student)]
)


# API lấy danh sách học phần
@router.get("", response_model=CoursePage)
def list_courses(
    q: str = Query("", max_length=100, pattern=r"^[^\x00]*$"),
    page: int = Query(1, ge=1, le=1000000),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    stmt = select(Course)

    keyword = q.strip()

    if keyword:
        stmt = stmt.where(
            or_(
                Course.code.icontains(keyword, autoescape=True),
                Course.name.icontains(keyword, autoescape=True)
            )
        )

    total = db.scalar(
        select(func.count()).select_from(stmt.subquery())
    )

    items = db.scalars(
        stmt.order_by(Course.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total
    }


# API lấy chi tiết học phần
@router.get("/{id}", response_model=CourseOut)
def get_course(
    id: int = Path(gt=0, le=2147483647),
    db: Session = Depends(get_db)
):
    course = db.get(Course, id)

    if course is None:
        raise AuthError(
            404,
            "NOT_FOUND",
            "Không tìm thấy học phần"
        )

    return course