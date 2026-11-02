from celery import Celery
from celery.schedules import crontab
from config import REDIS_URL

celery = Celery("emp", broker=REDIS_URL, backend=REDIS_URL, include=["tasks"])
celery.conf.timezone = "Asia/Kolkata"
celery.conf.broker_connection_timeout = 2

celery.conf.beat_schedule = {

    
    "daily-reminder": {"task": "tasks.daily_reminder", "schedule": crontab(hour=8, minute=0)},
    
    "monthly-report": {"task": "tasks.monthly_report", "schedule": crontab(day_of_month=1, hour=7, minute=0)},
}
