import csv
import os
from contextlib import nullcontext
from datetime import date, datetime, timedelta
from flask import has_app_context
from celery_app import celery
from config import EXPORT_DIR, REPORT_DIR

_app = None


def app_context():

    global _app
    if has_app_context():
        return nullcontext()
    if _app is None:
        from app import create_app
        _app = create_app()
    return _app.app_context()


@celery.task(name="tasks.daily_reminder")
def daily_reminder():
    from models import Booking, Slot, Exam, User
    from notify import send_mail, send_chat, add_notification
    with app_context():
        days = [date.today().isoformat(), (date.today() + timedelta(days=1)).isoformat()]
        rows = Booking.query.filter_by(status="Booked").join(Slot, Booking.slot_id == Slot.id).filter(Slot.date.in_(days)).all()
        for b in rows:
            slot, exam = Slot.query.get(b.slot_id), Exam.query.get(b.exam_id)
            student, examiner = User.query.get(b.student_id), User.query.get(slot.examiner_id)
            text = (f"Reminder: {exam.name}\nDate: {slot.date}  Time: {slot.start_time}-{slot.end_time}\n"
                    f"Examiner: {examiner.name}\nInstructions: {exam.instructions or 'Be on time with your ID card.'}")
            send_mail(student.email, f"Exam reminder: {exam.name}", text)
            send_chat(f"{student.name}\n{text}")
            add_notification(student.id, f"Reminder: {exam.name} on {slot.date} at {slot.start_time}")
        return len(rows)


@celery.task(name="tasks.monthly_report")
def monthly_report(month=None):
    from models import User
    from notify import send_mail
    from report import build_report
    with app_context():
        if not month:                       # Previous Month
            last = date.today().replace(day=1) - timedelta(days=1)
            month = last.strftime("%Y-%m")
        html, _ = build_report(month)
        with open(os.path.join(REPORT_DIR, f"report_{month}.html"), "w", encoding="utf-8") as f:
            f.write(html)
        for admin in User.query.filter_by(role="admin"):
            send_mail(admin.email, f"Monthly Examination Report {month}", html, html=True)
        return month


@celery.task(name="tasks.export_csv")
def export_csv(student_id):
    from models import Booking, Slot, Exam, Course, User, Evaluation
    from notify import add_notification
    with app_context():
        name = f"student_{student_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.csv"
        with open(os.path.join(EXPORT_DIR, name), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Student ID", "Examination Name", "Course", "Examination Date",
                        "Examiner", "Marks Obtained", "Booking Status"])
            for b in Booking.query.filter_by(student_id=student_id):
                slot, exam = Slot.query.get(b.slot_id), Exam.query.get(b.exam_id)
                ev = Evaluation.query.filter_by(booking_id=b.id, published=True).first()
                w.writerow([student_id, exam.name, Course.query.get(exam.course_id).name, slot.date,
                            User.query.get(slot.examiner_id).name, ev.marks if ev else "", b.status])
        add_notification(student_id, "Your exam history CSV is ready.", f"/api/student/export/download/{name}")
        return name

