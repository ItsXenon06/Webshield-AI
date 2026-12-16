from fastapi import APIRouter, Depends, Path, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import AuthError, require_student
from app.database.connection import get_db
from app.models import Course, Registration, User
from app.services.bot_detection import check_registration
from app.schemas.course import MyRegistrations, Receipt, RegisterRequest

router = APIRouter(prefix="/api/registrations", tags=["Registrations"])


@router.post("", status_code=201, response_model=Receipt)
def register(
    data: RegisterRequest,
    request: Request,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else 'unknown'
    check_registration(db, student, data.course_id, ip)
    with db.begin():
        course = db.get(Course, data.course_id, with_for_update=True)
        if course is None:
            raise AuthError(404, "NOT_FOUND", "Không tìm thấy học phần")
        duplicate = db.scalar(select(Registration.id).where(
            Registration.user_id == student.id, Registration.course_id == course.id
        ))
        if duplicate is not None:
            raise AuthError(409, "CONFLICT", "Bạn đã đăng ký học phần này")
        if course.registered >= course.capacity:
            raise AuthError(409, "CONFLICT", "Học phần đã hết chỗ")
        row = Registration(user_id=student.id, course_id=course.id)
        db.add(row)
        course.registered += 1
        db.flush()
        receipt = Receipt(id=row.id, course_id=course.id, registered_at=row.registered_at)
    return receipt


@router.get("/me", response_model=MyRegistrations)
def mine(student: User = Depends(require_student), db: Session = Depends(get_db)):
    rows = db.execute(select(Registration, Course)
                      .join(Course, Course.id == Registration.course_id)
                      .where(Registration.user_id == student.id)
                      .order_by(Registration.id.desc()))
    return {"items": [
        dict(id=row.id, course=course, registered_at=row.registered_at)
        for row, course in rows
    ]}


@router.delete("/{id}")
def cancel(
    id: int = Path(gt=0, le=2147483647),
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    # ID trên URL là mã đăng ký. Khóa học phần trước khi thay đổi sĩ số.
    with db.begin():
        owned = select(Registration).where(
            Registration.id == id, Registration.user_id == student.id
        )
        course_id = db.scalar(owned.with_only_columns(Registration.course_id))
        if course_id is None:
            raise AuthError(404, "NOT_FOUND", "Không tìm thấy đăng ký")
        course = db.get(Course, course_id, with_for_update=True)
        row = db.scalar(owned.with_for_update())
        if row is None:
            raise AuthError(404, "NOT_FOUND", "Không tìm thấy đăng ký")
        db.delete(row)
        course.registered -= 1
    return {"message": "ok"}
