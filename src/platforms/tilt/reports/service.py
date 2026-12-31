from datetime import date

from src.platforms.base.reports.window import ReportWindow
from src.platforms.tilt.reports.reader import TiltReportsDBReader
from src.platforms.tilt.reports.schemas import DailyReport
from src.platforms.tilt.settings import TiltSettings


class TiltReportsService:
    """Build the report; rendering (PDF/text) and delivery are separate steps.

    A report day starts at ``report_day_start_hour`` (07:00 by default) in ``report_tz`` and lasts
    24 hours, so a report taken in the morning covers a finished evening of streams.
    """

    def __init__(self, reports_reader: TiltReportsDBReader, settings: TiltSettings) -> None:
        self._reports_reader = reports_reader
        self._settings = settings

    def day_window(self, day: date) -> ReportWindow:
        """The window of the report day ``day``."""
        return ReportWindow.for_day(day, self._settings.report_tz, self._settings.report_day_start)

    def last_window(self) -> ReportWindow:
        """The latest report day that has already ended."""
        return ReportWindow.last_complete(self._settings.report_tz, self._settings.report_day_start)

    async def get_report(self, window: ReportWindow | None = None) -> DailyReport:
        """Report for any window (default: the latest complete report day)."""
        return await self._reports_reader.get_report(
            window=window or self.last_window(), currency=self._settings.report_currency)

    async def get_daily_report(self, day: date | None = None) -> DailyReport:
        """Report of the report day ``day`` (default: the latest complete one)."""
        return await self.get_report(self.day_window(day) if day else None)
