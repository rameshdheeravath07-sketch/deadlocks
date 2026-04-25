"""
feeds/nightly_scheduler.py
===========================
Central scheduler for all timed jobs in Supreme Desk v3.

Jobs:
  Daily at HIST_UPDATE_HOUR  : historical_loader.trigger_daily_update()
  Daily after market close   : swing_scanner.run_nightly_scan()
  Daily at ML_RETRAIN_HOUR   : ml_retrainer.run_retrain()
  At 09:16 each morning      : swing_scanner.emit_morning_alerts()

Uses Python's `schedule` library with a dedicated background thread.
"""
import time
import threading
import logging
from datetime import datetime

log = logging.getLogger("NightlyScheduler")

try:
    import schedule  # type: ignore
    _SCHED = True
except ImportError:
    _SCHED = False
    log.warning("schedule not installed — using simple time-loop fallback")


class NightlyScheduler:
    def __init__(self, hist_loader=None, swing_scanner=None,
                 ml_retrainer=None, hist_update_hour=18,
                 ml_retrain_hour=20):
        self.hist_loader      = hist_loader
        self.swing_scanner    = swing_scanner
        self.ml_retrainer     = ml_retrainer
        self.hist_update_hour = hist_update_hour
        self.ml_retrain_hour  = ml_retrain_hour
        self._running         = False

    def start(self) -> None:
        self._running = True
        threading.Thread(target=self._loop, daemon=True,
                         name="NightlyScheduler").start()
        log.info("NightlyScheduler started.")

    def stop(self) -> None:
        self._running = False

    def _loop(self) -> None:
        if _SCHED:
            self._setup_schedule()
            while self._running:
                schedule.run_pending()
                time.sleep(30)
        else:
            self._fallback_loop()

    def _setup_schedule(self) -> None:
        hu = f"{self.hist_update_hour:02d}:00"
        mu = f"{self.ml_retrain_hour:02d}:00"

        schedule.every().day.at(hu).do(self._run_hist_update)
        schedule.every().day.at("15:45").do(self._run_swing_scan)
        schedule.every().day.at(mu).do(self._run_ml_retrain)
        schedule.every().day.at("09:16").do(self._emit_swing_alerts)

        log.info("Scheduled: hist_update=%s swing_scan=15:45 ml_retrain=%s morning_alerts=09:16",
                 hu, mu)

    def _fallback_loop(self) -> None:
        """Simple time-check loop when schedule library not available."""
        last_hu = last_ml = last_swing = last_morning = None
        while self._running:
            now  = datetime.now()
            day  = now.date()
            hour = now.hour
            minute = now.minute

            if hour == self.hist_update_hour and last_hu != day:
                self._run_hist_update(); last_hu = day

            if hour == 15 and minute == 45 and last_swing != day:
                self._run_swing_scan(); last_swing = day

            if hour == self.ml_retrain_hour and last_ml != day:
                self._run_ml_retrain(); last_ml = day

            if hour == 9 and minute == 16 and last_morning != day:
                self._emit_swing_alerts(); last_morning = day

            time.sleep(30)

    def _run_hist_update(self) -> None:
        log.info("Scheduler: triggering historical data update...")
        if self.hist_loader:
            self.hist_loader.trigger_daily_update()

    def _run_swing_scan(self) -> None:
        log.info("Scheduler: triggering nightly swing scan...")
        if self.swing_scanner:
            self.swing_scanner.run_nightly_scan()

    def _run_ml_retrain(self) -> None:
        log.info("Scheduler: triggering ML retrain...")
        if self.ml_retrainer:
            self.ml_retrainer.run_retrain()

    def _emit_swing_alerts(self) -> None:
        log.info("Scheduler: emitting morning swing alerts...")
        if self.swing_scanner:
            self.swing_scanner.emit_morning_alerts()
