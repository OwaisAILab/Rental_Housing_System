from apscheduler.schedulers.background import BackgroundScheduler
from services.reminder_service import check_overdue_rents

scheduler = BackgroundScheduler()


def start_scheduler():
    scheduler.add_job(
        check_overdue_rents,
        'cron',
        hour=8,
        minute=0
    )
    scheduler.start()
    print("[Scheduler] Started — rent reminders will run daily at 8:00 AM")
