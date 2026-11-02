# Examination Management Portal (EMP)

Flask + Vue (CDN) + Bootstrap + SQLite + Redis + Celery.

## Folder structure
```
app.py            app start, DB create, admin auto-create
models.py         All tables
config.py         Redis / SMTP / Google Chat settings
cache.py          Redis caching (expiry 60 sec)
notify.py         email, google chat, in-app notification
report.py         monthly report HTML
celery_app.py     Celery + schedule (daily 8:00, monthly 1st)
tasks.py          daily_reminder, monthly_report, export_csv
auth/             login, register, role check
admin/            admin APIs      | static/admin/
examiner/         examiner APIs   | static/examiner/
student/          student APIs    | static/student/
static/login/     login + register page
```

## Run
```
pip install -r requirements.txt
python app.py                       # http://127.0.0.1:5000
```
Admin: admin@emp.com / admin123


## Redis + Celery (3 diff terminals)
```
redis-server
celery -A celery_app.celery worker -l info -P solo
celery -A celery_app.celery beat -l info
```


## Optional settings (environment variables)
SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, MAIL_FROM, GCHAT_WEBHOOK, REDIS_URL

## Jobs
```
python -c "from tasks import daily_reminder; print(daily_reminder())"
python -c "from tasks import monthly_report; print(monthly_report('2026-10'))"
```

## Demo flow
1. Admin: Course -> Exam (status "Slot Creation") -> Rubric -> Examiner add
2. Examiner: create slot
3. Admin: exam status "Booking Open"
4. Student: register -> slot book
5. Examiner: Students -> marks + remarks save
6. Admin: Publish results -> student gets notification + scorecard + CSV export
