import logging
import time
from typing import Callable, Optional, Dict, Any
from datetime import datetime, time as dt_time

logger = logging.getLogger(__name__)


class TaskScheduler:
    def __init__(self, config: Dict[str, Any]):
        self.config = config

    def run_with_retry(self, func: Callable, max_retries: int = 3, retry_delay: int = 60) -> Any:
        for attempt in range(max_retries):
            try:
                logger.info(f"Running task (attempt {attempt + 1}/{max_retries})")
                result = func()
                logger.info("Task completed successfully")
                return result
            except Exception as e:
                logger.error(f"Task failed (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    logger.info(f"Retrying in {retry_delay} seconds...")
                    time.sleep(retry_delay)
                else:
                    logger.error("Task failed after all retries")
                    raise
        return None

    def should_run_fetch(self, last_run: Optional[datetime] = None) -> bool:
        if last_run is None:
            return True
        current_time = datetime.now()
        hours_since_last = (current_time - last_run).total_seconds() / 3600
        return hours_since_last >= 6

    def should_run_daily_report(self, last_run: Optional[datetime] = None) -> bool:
        if last_run is None:
            return True
        current_time = datetime.now()
        if current_time.hour >= 9 and current_time.date() > last_run.date():
            return True
        return False

    def is_within_time_window(self, target_hour: int, window_minutes: int = 30) -> bool:
        current_time = datetime.now()
        target_time = dt_time(hour=target_hour)
        current_dt = current_time.replace(hour=target_hour, minute=0, second=0, microsecond=0)
        diff = abs((current_time - current_dt).total_seconds()) / 60
        return diff <= window_minutes
