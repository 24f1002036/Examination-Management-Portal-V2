from flask import Flask, send_from_directory, session, redirect
from werkzeug.security import generate_password_hash
from extensions import db
from models import User


def page(role):
    """Role ka page dikhao, warna login par bhejo."""
    if session.get("role") != role:
        return redirect("/")
    return send_from_directory(f"static/{role}", "index.html")


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "change-this-secret"
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///emp.db"
    db.init_app(app)

    from auth.routes import auth_bp
    from admin.routes import admin_bp
    from examiner.routes import examiner_bp
    from student.routes import student_bp
    for bp in (auth_bp, admin_bp, examiner_bp, student_bp):
        app.register_blueprint(bp)

    @app.route("/")
    def home():
        return send_from_directory("static/login", "index.html")

    @app.route("/admin")
    def admin_page():
        return page("admin")

    @app.route("/examiner")
    def examiner_page():
        return page("examiner")

    @app.route("/student")
    def student_page():
        return page("student")

    @app.route("/sw.js")
    def service_worker():        
        return send_from_directory("static", "sw.js", mimetype="application/javascript")

    with app.app_context():
        db.create_all()
        if not User.query.filter_by(role="admin").first():   # adding the default admin
            db.session.add(User(name="Admin", email="admin@emp.com", role="admin",
                                password=generate_password_hash("admin123")))
            db.session.commit()
    return app


if __name__ == "__main__":
    create_app().run(debug=True)
