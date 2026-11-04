from collections import Counter
from models import User, Exam, Slot, Booking, Evaluation


def build_report(month):
    """month = 'YYYY-MM'. Returns (html, data)."""
    slot_ids = [s.id for s in Slot.query.filter(Slot.date.startswith(month))]
    bookings = Booking.query.filter(Booking.slot_id.in_(slot_ids)).all() if slot_ids else []
    completed = [b for b in bookings if b.status == "Completed"]
    pending = [b for b in bookings if b.status == "Booked"]
    evals = Evaluation.query.filter(Evaluation.date.startswith(month)).all()

    top = Counter(e.examiner_id for e in evals).most_common(5)
    top_rows = ""
    for examiner_id, count in top:
        u = User.query.get(examiner_id)
        top_rows += f"<tr><td>{u.name if u else examiner_id}</td><td>{count}</td></tr>"

    data = dict(
        exams_conducted=len({b.exam_id for b in completed}),
        students_evaluated=len({e.student_id for e in evals}),
        completed_bookings=len(completed),
        pending_evaluations=len(pending),
    )
    html = f"""
    <html><body style="font-family:Arial;max-width:600px;margin:auto">
    <h2>Monthly Examination Report - {month}</h2>
    <table border="1" cellpadding="8" cellspacing="0" width="100%">
      <tr><td>Examinations conducted</td><td>{data['exams_conducted']}</td></tr>
      <tr><td>Students evaluated</td><td>{data['students_evaluated']}</td></tr>
      <tr><td>Completed bookings</td><td>{data['completed_bookings']}</td></tr>
      <tr><td>Pending evaluations</td><td>{data['pending_evaluations']}</td></tr>
    </table>
    <h3>Most active examiners</h3>
    <table border="1" cellpadding="8" cellspacing="0" width="100%">
      <tr><th>Examiner</th><th>Evaluations</th></tr>{top_rows or '<tr><td colspan=2>No data</td></tr>'}
    </table></body></html>"""
    return html, data
