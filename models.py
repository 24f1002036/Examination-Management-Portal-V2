from datetime import datetime
from extensions import db


class Base(db.Model):
    __abstract__ = True

    def to_dict(self):
        data = {c.name: getattr(self, c.name) for c in self.__table__.columns}
        data.pop("password", None)
        return data


class User(Base):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))
    role = db.Column(db.String(20))          # admin / examiner / student
    phone = db.Column(db.String(20))
    department = db.Column(db.String(100))
    status = db.Column(db.String(20), default="Active")


class Course(Base):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20))
    name = db.Column(db.String(100))
    description = db.Column(db.String(300))
    status = db.Column(db.String(20), default="Active")


class Exam(Base):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"))
    name = db.Column(db.String(100))
    type = db.Column(db.String(30))          # Viva / Practical / Project Demo / Assessment
    duration = db.Column(db.Integer)
    max_marks = db.Column(db.Integer)
    slot_start = db.Column(db.String(10))    # YYYY-MM-DD
    slot_end = db.Column(db.String(10))
    book_start = db.Column(db.String(10))
    book_end = db.Column(db.String(10))
    instructions = db.Column(db.String(300))
    status = db.Column(db.String(20), default="Draft")  # Draft / Slot Creation / Booking Open / Closed / Completed


class Rubric(Base):
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey("exam.id"))
    criterion = db.Column(db.String(100))
    max_marks = db.Column(db.Integer)
    weightage = db.Column(db.Integer)
    description = db.Column(db.String(200))


class Slot(Base):
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey("exam.id"))
    examiner_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    date = db.Column(db.String(10))
    start_time = db.Column(db.String(5))
    end_time = db.Column(db.String(5))
    capacity = db.Column(db.Integer)
    available = db.Column(db.Integer)
    status = db.Column(db.String(20), default="Available")  # Available / Full / Cancelled / Completed
    meeting_link = db.Column(db.String(200))


class Booking(Base):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    slot_id = db.Column(db.Integer, db.ForeignKey("slot.id"))
    exam_id = db.Column(db.Integer, db.ForeignKey("exam.id"))
    booking_date = db.Column(db.String(20), default=lambda: datetime.now().strftime("%Y-%m-%d"))
    status = db.Column(db.String(20), default="Booked")  # Booked / Cancelled / Completed


class Evaluation(Base):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("booking.id"))
    student_id = db.Column(db.Integer)
    examiner_id = db.Column(db.Integer)
    marks = db.Column(db.Integer)
    remarks = db.Column(db.String(300))
    date = db.Column(db.String(20), default=lambda: datetime.now().strftime("%Y-%m-%d"))
    published = db.Column(db.Boolean, default=False)


class Notification(Base):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    message = db.Column(db.String(300))
    link = db.Column(db.String(200))
    date = db.Column(db.String(20), default=lambda: datetime.now().strftime("%Y-%m-%d %H:%M"))
    is_read = db.Column(db.Boolean, default=False)
