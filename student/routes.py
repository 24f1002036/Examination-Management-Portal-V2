from datetime import date
from flask import Blueprint, request, jsonify, Response, send_from_directory
from extensions import db
from models import User, Exam, Course, Slot, Booking, Evaluation, Notification
from auth.utils import role_required, me
from cache import cache_get, cache_set, clear_all, redis_up
from notify import add_notification
from config import EXPORT_DIR
from tasks import export_csv

student_bp = Blueprint("student", __name__, url_prefix="/api/student")


@student_bp.before_request
@role_required("student")
def only_student():
    pass


def my_bookings():
    out = []
    for b in Booking.query.filter_by(student_id=me()).order_by(Booking.id.desc()):
        slot = db.session.get(Slot, b.slot_id)
        exam = db.session.get(Exam, b.exam_id)
        out.append(dict(id=b.id, exam=exam.name, date=slot.date, time=slot.start_time + "-" + slot.end_time,
                        examiner=db.session.get(User, slot.examiner_id).name,
                        link=slot.meeting_link, status=b.status))
    return out


@student_bp.route("/dashboard")
def dashboard():
    today = date.today().isoformat()
    rows = my_bookings()
    return jsonify(
        available_exams=Exam.query.filter_by(status="Booking Open").count(),
        available_slots=Slot.query.join(Exam).filter(Exam.status == "Booking Open", Slot.status == "Available").count(),
        booked=len([r for r in rows if r["status"] == "Booked"]),
        results=Evaluation.query.filter_by(student_id=me(), published=True).count(),
        upcoming=[r for r in rows if r["status"] == "Booked" and r["date"] >= today],
    )


@student_bp.route("/exams")
def exams():
    q = request.args.get("q", "")
    key = "exams:student:" + q
    data = cache_get(key)
    if data is None:
        data = []
        for e in Exam.query.filter(Exam.status != "Draft", Exam.name.contains(q)):
            d = e.to_dict()
            d["course"] = db.session.get(Course, e.course_id).name
            data.append(d)
        cache_set(key, data)
    return jsonify(data)


@student_bp.route("/exams/<int:exam_id>/slots")
def exam_slots(exam_id):
    key = f"slots:{exam_id}"
    data = cache_get(key)
    if data is None:
        data = []
        for s in Slot.query.filter_by(exam_id=exam_id, status="Available").order_by(Slot.date):
            d = s.to_dict()
            d["examiner"] = db.session.get(User, s.examiner_id).name
            data.append(d)
        cache_set(key, data)
    return jsonify(data)


@student_bp.route("/book", methods=["POST"])
def book():
    slot = db.get_or_404(Slot, request.json["slot_id"])
    exam = db.session.get(Exam, slot.exam_id)
    today = date.today().isoformat()
    if exam.status != "Booking Open" or not (exam.book_start <= today <= exam.book_end):
        return jsonify(error="Booking is not open"), 400
    if Booking.query.filter(Booking.student_id == me(), Booking.exam_id == exam.id,
                            Booking.status.in_(["Booked", "Completed"])).first():
        return jsonify(error="You already booked a slot for this exam"), 400
    if slot.available <= 0 or slot.status != "Available":
        return jsonify(error="Slot is full"), 400
    slot.available -= 1
    if slot.available == 0:
        slot.status = "Full"
    db.session.add(Booking(student_id=me(), slot_id=slot.id, exam_id=exam.id))
    db.session.commit()
    clear_all()
    add_notification(me(), f"Slot booked for {exam.name} on {slot.date} at {slot.start_time}")
    return jsonify(message="Slot booked")


@student_bp.route("/cancel/<int:id>", methods=["POST"])
def cancel(id):
    b = Booking.query.filter_by(id=id, student_id=me(), status="Booked").first_or_404()
    exam = db.session.get(Exam, b.exam_id)
    if date.today().isoformat() > exam.book_end:
        return jsonify(error="Booking deadline is over"), 400
    b.status = "Cancelled"
    slot = db.session.get(Slot, b.slot_id)
    slot.available += 1
    slot.status = "Available"
    db.session.commit()
    clear_all()
    add_notification(me(), f"Booking cancelled for {exam.name}")
    return jsonify(message="Cancelled")


@student_bp.route("/bookings")
def bookings():
    return jsonify(my_bookings())


@student_bp.route("/results")
def results():
    out = []
    for ev in Evaluation.query.filter_by(student_id=me(), published=True):
        b = db.session.get(Booking, ev.booking_id)
        exam = db.session.get(Exam, b.exam_id)
        out.append(dict(exam=exam.name, marks=ev.marks, max_marks=exam.max_marks, remarks=ev.remarks,
                        examiner=db.session.get(User, ev.examiner_id).name))
    return jsonify(out)


@student_bp.route("/scorecard")
def scorecard():
    """Printable scorecard (use Print -> Save as PDF in the browser)."""
    u = db.session.get(User, me())
    rows = "".join(f"<tr><td>{r['exam']}</td><td>{r['marks']} / {r['max_marks']}</td><td>{r['examiner']}</td><td>{r['remarks'] or ''}</td></tr>"
                   for r in results().json)
    html = f"""<html><body style="font-family:Arial;max-width:700px;margin:30px auto">
    <h2>Examination Scorecard</h2><p><b>{u.name}</b> ({u.email})</p>
    <table border="1" cellpadding="8" cellspacing="0" width="100%">
    <tr><th>Examination</th><th>Marks</th><th>Examiner</th><th>Remarks</th></tr>{rows}</table>
    <p><button onclick="window.print()">Print / Save as PDF</button></p></body></html>"""
    return Response(html, mimetype="text/html")


@student_bp.route("/profile", methods=["GET", "PUT"])
def profile():
    u = db.session.get(User, me())
    if request.method == "PUT":
        if not request.json.get("name"):
            return jsonify(error="Name is required"), 400
        for f in ["name", "phone", "department"]:
            if f in request.json:
                setattr(u, f, request.json[f])
        db.session.commit()
    return jsonify(u.to_dict())


# ---------- Notifications ----------
@student_bp.route("/notifications")
def notifications():
    rows = Notification.query.filter_by(user_id=me()).order_by(Notification.id.desc()).limit(10)
    return jsonify([n.to_dict() for n in rows])


@student_bp.route("/notifications/read", methods=["POST"])
def read_notifications():
    Notification.query.filter_by(user_id=me(), is_read=False).update({"is_read": True})
    db.session.commit()
    return jsonify(message="ok")


# ---------- CSV export (Celery job) ----------
@student_bp.route("/export", methods=["POST"])
def export():
    if redis_up():
        export_csv.apply_async(args=[me()], retry=False)       # Run as a background job (requires a Celery worker).
        return jsonify(message="Export started. You will receive a notification when it is ready.")
    export_csv(me())                                           # Run directly if Redis is unavailable.
    return jsonify(message="Export is ready. Check your notifications.")


@student_bp.route("/export/download/<filename>")
def download(filename):
    if not filename.startswith(f"student_{me()}_"):
        return jsonify(error="Not allowed"), 403
    return send_from_directory(EXPORT_DIR, filename, as_attachment=True)
