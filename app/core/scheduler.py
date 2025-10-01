from apscheduler.schedulers.background import BackgroundScheduler
from app.core.indicators import update_indicators_for_all
from app.core.logging_config import configure_logging
import logging

configure_logging()
logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def daily_job():
    try:
        update_indicators_for_all()
        logger.info('daily indicators updated')
    except Exception:
        logger.exception('daily indicators failed')


def start_scheduler():
    try:
        scheduler.add_job(daily_job, 'cron', hour=21, minute=30)
        scheduler.start()
    except Exception:
        logger.exception('failed to start scheduler')
