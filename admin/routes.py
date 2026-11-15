from flask import Blueprint, request, jsonify, Response
from werkzeug.security import generate_password_hash
from extensions import db
from models import User, Course, Exam, Rubric, Slot, Booking, Evaluation
from auth.utils import role_required
from cache import clear_all, redis_up
from notify import add_notification, send_mail
from report import build_report

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@admin_bp.before_request
@role_required("admin")
def only_admin():
    pass


def fill(obj, data, fields):
    for f in fields:
        if f in data:
            setattr(obj, f, data[f])


@admin_bp.route("/stats")
def stats():
    return jsonify(
        courses=Course.query.count(),
        exams=Exam.query.count(),
        students=User.query.filter_by(role="student").count(),
        examiners=User.query.filter_by(role="examiner").count(),
        slots=Slot.query.count(),
        bookings=Booking.query.count(),
    )


# ---------- Courses ----------
COURSE_FIELDS = ["code", "name", "description", "status"]

@admin_bp.route("/courses", methods=["GET", "POST"])
def courses():
    if request.method == "POST":
        d = request.json
        if not d.get("code") or not d.get("name"):
            return jsonify(error="Course code and name are required"), 400
        if Course.query.filter_by(code=d["code"]).first():
            return jsonify(error="Course code already exists"), 400
        c = Course()
        fill(c, d, COURSE_FIELDS)
        db.session.add(c)
        db.session.commit()
    return jsonify([c.to_dict() for c in Course.query.all()])


@admin_bp.route("/courses/<int:id>", methods=["PUT", "DELETE"])
def course_one(id):
    c = db.get_or_404(Course, id)
    if request.method == "PUT":
        fill(c, request.json, COURSE_FIELDS)
    else:
        if Exam.query.filter_by(course_id=id).first():
            return jsonify(error="This course has exams, delete them first"), 400
        db.session.delete(c)
    db.session.commit()
    clear_all()
    return jsonify(message="Done")


# ---------- Exams ----------
EXAM_FIELDS = ["course_id", "name", "type", "duration", "max_marks", "slot_start", "slot_end",
               "book_start", "book_end", "instructions", "status"]

def check_exam(d):
    try:
        if int(d["duration"]) <= 0 or int(d["max_marks"]) <= 0:
            return "Duration and max marks must be positive"
    except Exception:
        return "Duration and max marks must be numbers"
    if d["slot_start"] > d["slot_end"] or d["book_start"] > d["book_end"]:
        return "Start date cannot be after end date"
    return None


@admin_bp.route("/exams", methods=["GET", "POST"])
def exams():
    if request.method == "POST":
        error = check_exam(request.json)
        if error:
            return jsonify(error=error), 400
        e = Exam()
        fill(e, request.json, EXAM_FIELDS)
        db.session.add(e)
        db.session.commit()
        clear_all()
    q = request.args.get("q", "")
    return jsonify([e.to_dict() for e in Exam.query.filter(Exam.name.contains(q)).all()])


@admin_bp.route("/exams/<int:id>", methods=["PUT", "DELETE"])
def exam_one(id):
    e = db.get_or_404(Exam, id)
    if request.method == "PUT":
        error = check_exam(request.json)
        if error:
            return jsonify(error=error), 400
        fill(e, request.json, EXAM_FIELDS)     # Changing the status controls slot creation and opens/closes bookings.
    else:
        if Slot.query.filter_by(exam_id=id).first():
            return jsonify(error="This exam has slots, cannot delete"), 400
        Rubric.query.filter_by(exam_id=id).delete()
        db.session.delete(e)
    db.session.commit()
    clear_all()
    return jsonify(message="Done")


# ---------- Rubrics ----------
@admin_bp.route("/rubrics", methods=["POST"])
def add_rubric():
    d = request.json
    if not d.get("exam_id") or not d.get("criterion"):
        return jsonify(error="Exam and criterion are required"), 400
    r = Rubric()
    fill(r, d, ["exam_id", "criterion", "max_marks", "weightage", "description"])
    db.session.add(r)
    db.session.commit()
    clear_all()
    return jsonify(message="Added")


@admin_bp.route("/rubrics/<int:exam_id>")
def rubrics(exam_id):
    return jsonify([r.to_dict() for r in Rubric.query.filter_by(exam_id=exam_id)])


@admin_bp.route("/rubrics/item/<int:id>", methods=["DELETE"])
def del_rubric(id):
    db.session.delete(db.get_or_404(Rubric, id))
    db.session.commit()
    clear_all()
    return jsonify(message="Deleted")


# ---------- Examiners ----------
@admin_bp.route("/examiners", methods=["GET", "POST"])
def examiners():
    if request.method == "POST":
        d = request.json
        if not d.get("email") or not d.get("password") or not d.get("name"):
            return jsonify(error="Name, email and password are required"), 400
        if User.query.filter_by(email=d["email"]).first():
            return jsonify(error="Email already exists"), 400
        u = User(name=d["name"], email=d["email"], role="examiner",
                 password=generate_password_hash(d["password"]),
                 phone=d.get("phone"), department=d.get("department"))
        db.session.add(u)
        db.session.commit()
    return jsonify([u.to_dict() for u in User.query.filter_by(role="examiner")])


@admin_bp.route("/examiners/<int:id>", methods=["PUT"])
def examiner_one(id):
    u = db.get_or_404(User, id)
    fill(u, request.json, ["name", "phone", "department", "status"])
    db.session.commit()
    return jsonify(message="Updated")


# ---------- Students ----------
@admin_bp.route("/students")
def students():
    q = request.args.get("q", "")
    rows = User.query.filter_by(role="student").filter(User.name.contains(q) | User.email.contains(q))
    return jsonify([u.to_dict() for u in rows])


@admin_bp.route("/students/<int:id>", methods=["DELETE"])
def delete_students(id):
    s = db.get_or_404(User, id)
    db.session.delete(s)
    db.session.commit()
    return jsonify("Successfully Deleted")
    

# ---------- Slots & Bookings ----------
@admin_bp.route("/slots")
def slots():
    out = []
    for s in Slot.query.order_by(Slot.date).all():
        d = s.to_dict()
        d["exam"] = db.session.get(Exam, s.exam_id).name
        d["examiner"] = db.session.get(User, s.examiner_id).name
        out.append(d)
    return jsonify(out)


@admin_bp.route("/slots/<int:id>", methods=["PUT"])
def reschedule_slot(id):
    """Change the slot date/time in exceptional situations."""
    s = db.get_or_404(Slot, id)
    fill(s, request.json, ["date", "start_time", "end_time", "meeting_link"])
    db.session.commit()
    clear_all()
    for b in Booking.query.filter_by(slot_id=id, status="Booked"):
        add_notification(b.student_id, f"Your exam slot was rescheduled to {s.date} {s.start_time}-{s.end_time}")
    return jsonify(message="Slot rescheduled")


@admin_bp.route("/slots/<int:id>/examiner", methods=["PUT"])
def change_examiner(id):
    s = db.get_or_404(Slot, id)
    s.examiner_id = request.json["examiner_id"]
    db.session.commit()
    return jsonify(message="Examiner changed")


@admin_bp.route("/slots/<int:id>", methods=["DELETE"])
def delete_slot(id):
    s = db.get_or_404(Slot,id)
    db.session.delete(s)
    db.session.commit()
    return jsonify(message="Slot Deleted")


@admin_bp.route("/bookings")
def bookings():
    q = request.args.get("q", "").lower()
    out = []
    for b in Booking.query.order_by(Booking.id.desc()).all():
        slot = db.session.get(Slot, b.slot_id)
        student = db.session.get(User, b.student_id)
        exam = db.session.get(Exam, b.exam_id)
        ev = Evaluation.query.filter_by(booking_id=b.id).first()
        row = dict(id=b.id, exam_id=b.exam_id, student=student.name, email=student.email, exam=exam.name,
                   date=slot.date, time=slot.start_time + "-" + slot.end_time,
                   examiner=db.session.get(User, slot.examiner_id).name,
                   status=b.status, marks=ev.marks if ev else None)
        if q in (row["student"] + row["email"] + row["exam"] + row["examiner"]).lower():
            out.append(row)
    return jsonify(out)


@admin_bp.route("/bookings/<int:id>/move", methods=["PUT"])
def move_booking(id):
    """Move the student to another slot (and examiner)."""
    b = db.get_or_404(Booking, id)
    new = db.get_or_404(Slot, request.json["slot_id"])
    if new.exam_id != b.exam_id:
        return jsonify(error="Choose a slot of the same exam"), 400
    if new.available <= 0:
        return jsonify(error="New slot is full"), 400
    old = db.session.get(Slot, b.slot_id)
    old.available += 1
    old.status = "Available"
    new.available -= 1
    if new.available == 0:
        new.status = "Full"
    b.slot_id = new.id
    db.session.commit()
    clear_all()
    add_notification(b.student_id, f"Admin moved your booking to {new.date} {new.start_time}-{new.end_time}")
    return jsonify(message="Moved")


# ---------- Results ----------
@admin_bp.route("/publish/<int:exam_id>", methods=["POST"])
def publish(exam_id):
    exam = db.get_or_404(Exam, exam_id)
    rows = Evaluation.query.join(Booking, Evaluation.booking_id == Booking.id).filter(Booking.exam_id == exam_id).all()
    for ev in rows:
        ev.published = True
        student = db.session.get(User, ev.student_id)
        add_notification(student.id, f"Result published for {exam.name}: {ev.marks}/{exam.max_marks}")
        send_mail(student.email, f"Result published: {exam.name}", f"You got {ev.marks}/{exam.max_marks}.\nRemarks: {ev.remarks}")
    db.session.commit()
    return jsonify(message=f"Published {len(rows)} results")


# ---------- Charts & Report ----------
@admin_bp.route("/charts")
def charts():
    exams = {e.id: e.name for e in Exam.query}
    popular, trend, workload = {}, {}, {}
    for b in Booking.query.filter(Booking.status != "Cancelled"):
        popular[b.exam_id] = popular.get(b.exam_id, 0) + 1
        trend[b.booking_date] = trend.get(b.booking_date, 0) + 1
        ex_id = db.session.get(Slot, b.slot_id).examiner_id
        workload[ex_id] = workload.get(ex_id, 0) + 1
    names = {u.id: u.name for u in User.query.filter_by(role="examiner")}
    return jsonify(
        popular=dict(labels=[exams[i] for i in popular], values=list(popular.values())),
        workload=dict(labels=[names.get(i, i) for i in workload], values=list(workload.values())),
        trend=dict(labels=sorted(trend), values=[trend[k] for k in sorted(trend)]),
    )


@admin_bp.route("/report")
def report():
    html, _ = build_report(request.args.get("month"))
    return Response(html, mimetype="text/html")


@admin_bp.route("/report/send", methods=["POST"])
def send_report():
    from tasks import monthly_report
    if redis_up():
        monthly_report.apply_async(args=[request.json["month"]], retry=False)
    else:
        monthly_report(request.json["month"])      # 	If Redis is unavailable, execute it directly.
    return jsonify(message="Report sent to admin email")
