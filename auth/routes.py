from flask import Blueprint, request, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db
from models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/api")


@auth_bp.route("/login", methods=["POST"])
def login():
    d = request.json
    user = User.query.filter_by(email=d.get("email")).first()
    if not user or not check_password_hash(user.password, d.get("password", "")):
        return jsonify(error="Wrong email or password"), 401
    if user.status != "Active":
        return jsonify(error="Account is not active"), 403
    session["user_id"] = user.id
    session["role"] = user.role
    return jsonify(role=user.role)


@auth_bp.route("/register", methods=["POST"])
def register():          # Only students can register
    d = request.json
    if not d.get("email") or not d.get("password") or not d.get("name"):
        return jsonify(error="Name, email and password are required"), 400
    if User.query.filter_by(email=d["email"]).first():
        return jsonify(error="Email already registered"), 400
    user = User(name=d["name"], email=d["email"], role="student",
                password=generate_password_hash(d["password"]),
                phone=d.get("phone"), department=d.get("department"))
    db.session.add(user)
    db.session.commit()
    return jsonify(message="Registered")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify(message="Logged out")
