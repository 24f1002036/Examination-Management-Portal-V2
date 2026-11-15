"""
Seed script for the Examination Management Portal.

Fills EVERY table with realistic, internally consistent demo data:
users, courses (subjects), exams, rubrics, slots, bookings,
evaluations (marks) and notifications.

Usage:
    python seed.py            # adds data (skips exam data if it already exists)
    python seed.py --reset    # drops all tables, recreates and re-seeds everything
"""
import argparse
import random
from datetime import date, datetime, timedelta

from werkzeug.security import generate_password_hash

from app import create_app
from extensions import db
from models import (
    Booking, Course, Evaluation, Exam, Notification, Rubric, Slot, User,
)

random.seed(42)  # same data every run
TODAY = date.today()


def d(offset):
    """Date string (YYYY-MM-DD) relative to today."""
    return (TODAY + timedelta(days=offset)).isoformat()


def ts(days_ago=0):
    """Timestamp string (YYYY-MM-DD HH:MM) some days in the past."""
    t = datetime.now() - timedelta(days=days_ago, hours=random.randint(0, 8))
    return t.strftime("%Y-%m-%d %H:%M")


# ----------------------------------------------------------------------------
# Static data
# ----------------------------------------------------------------------------
DEPARTMENTS = [
    "Mechanical Engineering",
    "Computer Science",
    "Electrical Engineering",
    "Civil Engineering",
    "Electronics Engineering",
]

ADMIN_NAMES = ["Rajesh Malhotra", "Sunita Rao"]

EXAMINER_NAMES = [
    "Anil Kapoor", "Meena Iyer", "Suresh Nair", "Kavita Joshi",
    "Vikram Chauhan", "Deepa Menon", "Sanjay Bhatt", "Nisha Agarwal",
]

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Arjun", "Reyansh",
    "Ishaan", "Kabir", "Rohan", "Rahul", "Aman",
    "Ananya", "Aditi", "Priya", "Sneha", "Kavya",
    "Neha", "Pooja", "Riya", "Isha", "Meera",
]
LAST_NAMES = ["Sharma", "Verma", "Singh", "Kumar", "Gupta",
              "Mishra", "Khan", "Patel", "Das", "Yadav"]

PASSWORDS = {"admin": "Admin@123", "examiner": "Examiner@123", "student": "Student@123"}

# code, name, description, department (the dept is only used by this script
# to decide which examiners / students take part in the course's exams)
COURSES = [
    ("CS101", "Data Structures & Algorithms",
     "Arrays, linked lists, trees, graphs, sorting and searching techniques.", "Computer Science"),
    ("CS102", "Database Management Systems",
     "Relational model, SQL, normalization, transactions and indexing.", "Computer Science"),
    ("CS201", "Operating Systems",
     "Processes, threads, scheduling, memory management and file systems.", "Computer Science"),
    ("CS301", "Software Engineering",
     "SDLC, requirements, design patterns, testing and project management.", "Computer Science"),
    ("ME101", "Engineering Thermodynamics",
     "Laws of thermodynamics, entropy, cycles and heat engines.", "Mechanical Engineering"),
    ("EE101", "Circuit Analysis",
     "Network theorems, AC/DC circuit analysis, transients and resonance.", "Electrical Engineering"),
    ("CE101", "Structural Analysis",
     "Beams, trusses, frames, bending moment and shear force diagrams.", "Civil Engineering"),
    ("EC101", "Digital Electronics",
     "Logic gates, combinational and sequential circuits, microcontroller basics.", "Electronics Engineering"),
]

# code, exam name, type, duration(min), max marks, status, first slot day offset, instructions
EXAM_SPECS = [
    ("CS101", "Data Structures Viva",            "Viva",         15,  50, "Completed",     -30, "Carry your college ID card. Be ready to explain your lab programs."),
    ("CS101", "DSA Practical Lab Exam",          "Practical",    60, 100, "Closed",         -4, "Bring your lab record. Programs must be written and executed live."),
    ("CS102", "DBMS Viva Voce",                  "Viva",         15,  50, "Completed",     -25, "Revise ER diagrams, normalization and SQL queries."),
    ("CS102", "DBMS Mini Project Demo",          "Project Demo", 30, 100, "Booking Open",    6, "Demonstrate a working project with a 5 minute presentation."),
    ("CS201", "OS Practical Exam",               "Practical",    60, 100, "Booking Open",    8, "Linux terminal will be provided. No internet access allowed."),
    ("CS301", "Software Engineering Project Demo", "Project Demo", 30, 100, "Slot Creation", 15, "Submit your SRS and design documents one day before the demo."),
    ("ME101", "Thermodynamics Viva",             "Viva",         15,  50, "Closed",         -3, "Steam tables and calculators are allowed."),
    ("ME101", "Thermodynamics Lab Practical",    "Practical",    45,  75, "Draft",          25, "Details will be announced soon."),
    ("EE101", "Circuits Practical",              "Practical",    60, 100, "Completed",     -20, "Bring your own multimeter and breadboard."),
    ("EE101", "Circuit Analysis Assessment",     "Assessment",   45,  50, "Booking Open",    5, "Solve the circuit problems given on screen. Calculators allowed."),
    ("CE101", "Structural Analysis Viva",        "Viva",         20,  50, "Booking Open",    7, "Be prepared to draw SFD and BMD on paper."),
    ("EC101", "Digital Electronics Project Demo", "Project Demo", 30, 100, "Completed",    -18, "Demonstrate your hardware or simulation project."),
    ("EC101", "Digital Electronics Viva",        "Viva",         15,  50, "Slot Creation",  12, "Questions will cover gates, flip-flops and counters."),
]

CAPACITY = {"Viva": 1, "Practical": 5, "Project Demo": 3, "Assessment": 10}

# criterion, weightage (%), description
RUBRIC_TEMPLATES = {
    "Viva": [
        ("Concept Clarity", 40, "Understanding of core concepts and theory."),
        ("Application of Knowledge", 25, "Ability to apply concepts to practical problems."),
        ("Communication", 20, "Clarity and structure of answers."),
        ("Confidence", 15, "Composure and confidence while answering."),
    ],
    "Practical": [
        ("Procedure", 25, "Correct approach and planning of the experiment."),
        ("Execution", 30, "Accuracy and skill during execution."),
        ("Results & Analysis", 30, "Correctness of results and interpretation."),
        ("Viva Questions", 15, "Answers to questions asked during the practical."),
    ],
    "Project Demo": [
        ("Functionality", 35, "Project works as intended with all features."),
        ("Design & Implementation", 25, "Quality of design and code or circuit."),
        ("Presentation", 20, "Clarity of demonstration and explanation."),
        ("Documentation", 20, "Completeness of reports and documents."),
    ],
    "Assessment": [
        ("Problem Solving", 40, "Approach to solving the given problems."),
        ("Accuracy", 40, "Correctness of final answers."),
        ("Time Management", 20, "Completion within the allotted time."),
    ],
}

REMARKS = {
    "high": ["Excellent performance with strong command of the subject.",
             "Outstanding. Clear concepts and confident delivery.",
             "Very well done. Keep up the good work."],
    "good": ["Good performance. Minor gaps in a few areas.",
             "Solid understanding. Can improve depth in answers.",
             "Well prepared. Needs a bit more practice on applications."],
    "avg": ["Average performance. Needs to revise fundamentals.",
            "Satisfactory. More practice is recommended.",
            "Basic concepts are fine but application is weak."],
    "low": ["Needs significant improvement. Revisit core topics.",
            "Below expectations. Please meet the examiner for guidance."],
}


def remark_for(pct):
    if pct >= 85:
        return random.choice(REMARKS["high"])
    if pct >= 70:
        return random.choice(REMARKS["good"])
    if pct >= 50:
        return random.choice(REMARKS["avg"])
    return random.choice(REMARKS["low"])


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
PASSWORD_HASHES = {}


def hashed(role):
    # hash once per role (much faster than hashing 60 times)
    if role not in PASSWORD_HASHES:
        PASSWORD_HASHES[role] = generate_password_hash(PASSWORDS[role])
    return PASSWORD_HASHES[role]


def get_or_create_user(name, email, role, phone, department, stats):
    user = User.query.filter_by(email=email).first()
    if user:
        return user
    user = User(name=name, email=email, password=hashed(role), role=role,
                phone=phone, department=department, status="Active")
    db.session.add(user)
    stats["users"] += 1
    return user


def notify(user_id, message, link, days_ago=0, is_read=False):
    db.session.add(Notification(user_id=user_id, message=message, link=link,
                                date=ts(days_ago), is_read=is_read))


def split_marks(max_marks, weights):
    """Split max_marks across rubric weights so the parts add up exactly."""
    parts = [int(round(max_marks * w / 100)) for w in weights]
    parts[-1] = max_marks - sum(parts[:-1])
    return parts


# ----------------------------------------------------------------------------
# Seeding steps
# ----------------------------------------------------------------------------
def seed_users(stats):
    for i, name in enumerate(ADMIN_NAMES):
        get_or_create_user(f"Admin {name}", f"admin{i + 1}@emp.demo", "admin",
                           f"987650000{i}", "Administration", stats)

    for i, name in enumerate(EXAMINER_NAMES):
        get_or_create_user(f"Dr. {name}", f"examiner{i + 1}@emp.demo", "examiner",
                           f"98765001{i:02d}", DEPARTMENTS[i % len(DEPARTMENTS)], stats)

    for i in range(50):
        first = FIRST_NAMES[i % len(FIRST_NAMES)]
        last = LAST_NAMES[i // len(FIRST_NAMES)]
        get_or_create_user(f"{first} {last}", f"student{i + 1:03d}@emp.demo", "student",
                           f"9876501{i:03d}", DEPARTMENTS[i % len(DEPARTMENTS)], stats)

    db.session.commit()


def seed_courses(stats):
    by_code = {}
    for code, name, desc, _dept in COURSES:
        course = Course(code=code, name=name, description=desc, status="Active")
        db.session.add(course)
        by_code[code] = course
        stats["courses"] += 1
    db.session.flush()
    return by_code


def seed_exam_data(stats):
    admins = User.query.filter_by(role="admin").all()
    examiners = User.query.filter_by(role="examiner").all()
    students = User.query.filter_by(role="student").all()

    courses = seed_courses(stats)
    course_dept = {c[0]: c[3] for c in COURSES}

    for admin in admins:
        notify(admin.id, "Welcome to the Examination Management Portal.", "/admin/dashboard", 30, True)

    pending_publish = []  # exams for which results are ready to publish

    for code, ename, etype, dur, max_marks, status, off, instr in EXAM_SPECS:
        course = courses[code]
        dept = course_dept[code]

        # ---------------- Exam ----------------
        exam = Exam(
            course_id=course.id, name=ename, type=etype, duration=dur,
            max_marks=max_marks, slot_start=d(off), slot_end=d(off + 1),
            book_start=d(off - 14), book_end=d(off - 2),
            instructions=instr, status=status,
        )
        db.session.add(exam)
        db.session.flush()
        stats["exams"] += 1

        # ---------------- Rubrics ----------------
        template = RUBRIC_TEMPLATES[etype]
        parts = split_marks(max_marks, [w for _, w, _ in template])
        for (criterion, weight, rdesc), part in zip(template, parts):
            db.session.add(Rubric(exam_id=exam.id, criterion=criterion,
                                  max_marks=part, weightage=weight, description=rdesc))
            stats["rubrics"] += 1

        if status == "Draft":
            continue  # nothing else exists yet for a draft exam

        # ---------------- Slots ----------------
        dept_examiners = [e for e in examiners if e.department == dept]
        others = [e for e in examiners if e.department != dept]
        random.shuffle(others)
        chosen = (dept_examiners + others)[:2]

        is_past = status in ("Completed", "Closed")
        slots = []
        for day in range(2):
            slot_date = d(off + day)
            for ex in chosen:
                for w in range(4):
                    start = datetime(2000, 1, 1, 10, 0) + timedelta(minutes=w * (dur + 5))
                    end = start + timedelta(minutes=dur)
                    slot = Slot(
                        exam_id=exam.id, examiner_id=ex.id, date=slot_date,
                        start_time=start.strftime("%H:%M"), end_time=end.strftime("%H:%M"),
                        capacity=CAPACITY[etype], available=CAPACITY[etype],
                        status="Completed" if is_past else "Available",
                        meeting_link=f"https://meet.example.com/emp-{exam.id}-{len(slots) + 1}",
                    )
                    db.session.add(slot)
                    slots.append(slot)
                    stats["slots"] += 1

        # one cancelled slot in every open exam, for realism
        if status == "Booking Open":
            slots[-1].status = "Cancelled"
            slots[-1].available = 0

        db.session.flush()

        for ex in chosen:
            n = len([s for s in slots if s.examiner_id == ex.id])
            notify(ex.id, f"You are assigned to {ename} with {n} slots.",
                   "/examiner/slots", max(1, abs(off)) + 3, is_past)

        if status == "Slot Creation":
            continue  # slots exist but nobody has booked yet

        # ---------------- Bookings ----------------
        eligible = [s for s in students if s.department == dept]
        random.shuffle(eligible)
        take_rate = 0.65 if status == "Booking Open" else 0.9
        booked_pairs = []  # (booking, slot)

        for stu in eligible:
            if random.random() > take_rate:
                continue
            free = [s for s in slots if s.status != "Cancelled" and s.available > 0]
            if not free:
                break
            slot = random.choice(free)

            last_day = min(date.fromisoformat(exam.book_end), TODAY)
            first_day = date.fromisoformat(exam.book_start)
            span = max((last_day - first_day).days, 0)
            booking_day = first_day + timedelta(days=random.randint(0, span))

            cancelled = random.random() < 0.06
            if cancelled:
                bstatus = "Cancelled"
            else:
                bstatus = "Completed" if is_past else "Booked"
                slot.available -= 1
                if slot.available == 0 and not is_past:
                    slot.status = "Full"

            booking = Booking(student_id=stu.id, slot_id=slot.id, exam_id=exam.id,
                              booking_date=booking_day.isoformat(), status=bstatus)
            db.session.add(booking)
            booked_pairs.append((booking, slot, stu))
            stats["bookings"] += 1

        db.session.flush()

        # ---------------- Evaluations + notifications ----------------
        pending_eval = 0
        unpublished = 0
        for booking, slot, stu in booked_pairs:
            if booking.status == "Cancelled":
                notify(stu.id, f"Your booking for {ename} has been cancelled.",
                       "/student/bookings", max(1, abs(off)) + 1, True)
                continue

            notify(stu.id,
                   f"Booking confirmed for {ename} on {slot.date} at {slot.start_time}.",
                   "/student/bookings", max(1, abs(off)) + 2, is_past)

            if not is_past:
                notify(stu.id,
                       f"Reminder: {ename} is on {slot.date} at {slot.start_time}. "
                       f"Meeting link: {slot.meeting_link}",
                       "/student/bookings", 0, False)
                continue

            # past exam -> decide whether this student has been evaluated
            if status == "Closed" and random.random() > 0.7:
                pending_eval += 1
                continue

            pct = min(98, max(35, random.gauss(72, 13)))
            marks = int(round(pct / 100 * max_marks))
            published = status == "Completed"
            db.session.add(Evaluation(
                booking_id=booking.id, student_id=stu.id, examiner_id=slot.examiner_id,
                marks=marks, remarks=remark_for(pct), date=slot.date, published=published,
            ))
            stats["evaluations"] += 1

            if published:
                notify(stu.id,
                       f"Your result for {ename} is published: {marks}/{max_marks}.",
                       "/student/results", max(0, abs(off) - 3), random.random() < 0.7)
            else:
                unpublished += 1

        if status == "Closed":
            pending_publish.append(ename)
            for ex in chosen:
                if pending_eval:
                    notify(ex.id, f"Evaluations are still pending for {ename}.",
                           "/examiner/evaluations", 1, False)
            for admin in admins:
                notify(admin.id,
                       f"Evaluations for {ename} are done. Results are ready to publish.",
                       "/admin/results", 1, False)

    return pending_publish


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true",
                        help="drop all tables and re-seed from scratch")
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        if args.reset:
            db.drop_all()
        db.create_all()

        stats = {k: 0 for k in
                 ("users", "courses", "exams", "rubrics", "slots", "bookings", "evaluations")}

        seed_users(stats)

        if Exam.query.count() > 0:
            print("Exam data already exists. Skipping (use --reset to rebuild everything).")
        else:
            seed_exam_data(stats)
            db.session.commit()

        print("\n=== Seed complete ===")
        for key, value in stats.items():
            print(f"  {key:12s}: {value} created")

        print("\nTotals in database:")
        for model in (User, Course, Exam, Rubric, Slot, Booking, Evaluation, Notification):
            print(f"  {model.__name__:13s}: {model.query.count()}")

        print("\nLogin credentials:")
        print("  Admin    : admin1@emp.demo      / Admin@123")
        print("  Examiner : examiner1@emp.demo   / Examiner@123")
        print("  Student  : student001@emp.demo  / Student@123")


if __name__ == "__main__":
    main()
