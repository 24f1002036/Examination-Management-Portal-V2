from datetime import date
from flask import Blueprint, request, jsonify
from extensions import db
from models import User, Exam, Slot, Booking, Evaluation, Rubric
from auth.utils import role_required, me
from cache import cache_get, cache_set, clear_all
from notify import add_notification

examiner_bp = Blueprint("examiner", __name__, url_prefix="/api/examiner")


@examiner_bp.before_request
@role_required("examiner")
def only_examiner():
    pass


@examiner_bp.route("/dashboard")
def dashboard():
    slots = Slot.query.filter_by(examiner_id=me()).all()
    ids = [s.id for s in slots]
    booked = Booking.query.filter(Booking.slot_id.in_(ids), Booking.status.in_(["Booked", "Completed"])).count() if ids else 0
    done = Evaluation.query.filter_by(examiner_id=me()).count()
    return jsonify(slots=len(slots), booked=booked, pending=booked - done)


@examiner_bp.route("/exams")
def exams():
    data = cache_get("exams:examiner")
    if data is None:
        data = [e.to_dict() for e in Exam.query.filter(Exam.status != "Draft")]
        cache_set("exams:examiner", data)
    return jsonify(data)


@examiner_bp.route("/exams/<int:id>/complete", methods=["POST"])
def complete_exam(id):
    e = db.get_or_404(Exam, id)
    e.status = "Completed"
    db.session.commit()
    clear_all()
    return jsonify(message="Exam marked completed")


@examiner_bp.route("/rubrics/<int:exam_id>")
def rubrics(exam_id):
    key = f"rubrics:{exam_id}"
    data = cache_get(key)
    if data is None:
        data = [r.to_dict() for r in Rubric.query.filter_by(exam_id=exam_id)]
        cache_set(key, data)
    return jsonify(data)


@examiner_bp.route("/slots", methods=["GET", "POST"])
def slots():
    if request.method == "POST":
        d = request.json
        exam = db.get_or_404(Exam, d["exam_id"])
        today = date.today().isoformat()
        if exam.status != "Slot Creation" or not (exam.slot_start <= today <= exam.slot_end):
            return jsonify(error="Slot creation is not open for this exam"), 400
        if d["start_time"] >= d["end_time"]:
            return jsonify(error="End time must be after start time"), 400
        cap = int(d["capacity"])
        if cap < 1:
            return jsonify(error="Capacity must be at least 1"), 400
        s = Slot(exam_id=exam.id, examiner_id=me(), date=d["date"], start_time=d["start_time"],
                 end_time=d["end_time"], capacity=cap, available=cap, meeting_link=d.get("meeting_link"))
        db.session.add(s)
        db.session.commit()
        clear_all()
    out = []
    for s in Slot.query.filter_by(examiner_id=me()).order_by(Slot.date):
        d = s.to_dict()
        d["exam"] = db.session.get(Exam, s.exam_id).name
        out.append(d)
    return jsonify(out)


@examiner_bp.route("/slots/<int:id>", methods=["PUT", "DELETE"])
def slot_one(id):
    s = Slot.query.filter_by(id=id, examiner_id=me()).first_or_404()
    exam = db.session.get(Exam, s.exam_id)
    if exam.status not in ("Draft", "Slot Creation"):
        return jsonify(error="Booking has started, slot cannot be changed"), 400
    if request.method == "PUT":
        for f in ["date", "start_time", "end_time", "meeting_link"]:
            if f in request.json:
                setattr(s, f, request.json[f])
    else:
        db.session.delete(s)
    db.session.commit()
    clear_all()
    return jsonify(message="Done")


@examiner_bp.route("/slots/<int:id>/students")
def slot_students(id):
    s = Slot.query.filter_by(id=id, examiner_id=me()).first_or_404()
    out = []
    for b in Booking.query.filter(Booking.slot_id == s.id, Booking.status.in_(["Booked", "Completed"])):
        student = db.session.get(User, b.student_id)
        ev = Evaluation.query.filter_by(booking_id=b.id).first()
        out.append(dict(booking_id=b.id, student=student.name, email=student.email,
                        marks=ev.marks if ev else None, remarks=ev.remarks if ev else None))
    return jsonify(out)


@examiner_bp.route("/evaluate", methods=["POST"])
def evaluate():
    d = request.json
    b = db.get_or_404(Booking, d["booking_id"])
    slot = db.session.get(Slot, b.slot_id)
    if slot.examiner_id != me():
        return jsonify(error="This student is not in your slot"), 403
    exam = db.session.get(Exam, b.exam_id)
    try:
        marks = int(d["marks"])
    except Exception:
        return jsonify(error="Enter valid marks"), 400
    if marks < 0 or marks > exam.max_marks:
        return jsonify(error=f"Marks must be between 0 and {exam.max_marks}"), 400
    ev = Evaluation.query.filter_by(booking_id=b.id).first() or Evaluation(
        booking_id=b.id, student_id=b.student_id, examiner_id=me())
    ev.marks = marks
    ev.remarks = d.get("remarks")
    db.session.add(ev)
    b.status = "Completed"
    db.session.commit()
    return jsonify(message="Saved")


@examiner_bp.route("/slots/<int:id>/complete", methods=["POST"])
def complete_slot(id):
    s = Slot.query.filter_by(id=id, examiner_id=me()).first_or_404()
    s.status = "Completed"
    db.session.commit()
    clear_all()
    return jsonify(message="Slot marked completed")
