import csv
import io
from datetime import datetime, timedelta

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.incident import Incident
from app.models.monitor import Monitor
from app.models.monitor_result import MonitorResult
from app.models.ssl_check import SslCheck
from app.models.user import utcnow
from app.services import analytics_service


def _resolve_dates(start_at: datetime | None, end_at: datetime | None) -> tuple[datetime, datetime]:
    end = end_at or utcnow()
    start = start_at or (end - timedelta(days=30))
    return start, end


def build_monitor_report_rows(
    db: Session,
    user_id: int,
    monitor_id: int | None = None,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
) -> tuple[list[dict], datetime, datetime]:
    start, end = _resolve_dates(start_at, end_at)
    stmt = select(Monitor).where(Monitor.user_id == user_id)
    if monitor_id is not None:
        stmt = stmt.where(Monitor.id == monitor_id)
    monitors = list(db.scalars(stmt.order_by(Monitor.name.asc())).all())

    rows: list[dict] = []
    for m in monitors:
        ana = analytics_service.get_monitor_analytics(
            db, m.id, range_label="custom", start_at=start, end_at=end
        )
        latest_ssl = db.scalar(
            select(SslCheck)
            .where(SslCheck.monitor_id == m.id)
            .order_by(SslCheck.checked_at.desc())
            .limit(1)
        )
        rows.append(
            {
                "monitor_id": m.id,
                "name": m.name,
                "type": m.type,
                "url": m.url,
                "current_status": m.current_status,
                "uptime_percentage": ana.uptime_percentage,
                "avg_response_time_ms": ana.avg_response_time_ms,
                "successful_checks": ana.successful_checks,
                "failed_checks": ana.failed_checks,
                "total_downtime_seconds": ana.total_downtime_seconds,
                "incident_count": ana.incident_count,
                "ssl_status": (
                    f"Valid ({latest_ssl.days_remaining}d)"
                    if latest_ssl and latest_ssl.is_valid
                    else ("Invalid" if latest_ssl else "N/A")
                ),
            }
        )
    return rows, start, end


def build_incident_report_rows(
    db: Session,
    user_id: int,
    monitor_id: int | None = None,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
) -> tuple[list[dict], datetime, datetime]:
    start, end = _resolve_dates(start_at, end_at)
    stmt = (
        select(Incident)
        .join(Monitor, Incident.monitor_id == Monitor.id)
        .options(joinedload(Incident.monitor))
        .where(
            Monitor.user_id == user_id,
            Incident.started_at >= start,
            Incident.started_at <= end,
        )
    )
    if monitor_id is not None:
        stmt = stmt.where(Incident.monitor_id == monitor_id)
    incidents = list(db.scalars(stmt.order_by(Incident.started_at.desc())).all())

    rows = [
        {
            "incident_id": i.id,
            "monitor_name": i.monitor.name if i.monitor else "",
            "title": i.title,
            "status": i.status,
            "failure_reason": i.failure_reason,
            "started_at": i.started_at.isoformat(),
            "resolved_at": i.resolved_at.isoformat() if i.resolved_at else "",
            "downtime_seconds": i.downtime_seconds or 0,
            "failed_checks_count": i.failed_checks_count,
        }
        for i in incidents
    ]
    return rows, start, end


def generate_csv_bytes(monitor_rows: list[dict], incident_rows: list[dict]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["=== MONITOR SUMMARY ==="])
    writer.writerow(
        [
            "Monitor ID",
            "Name",
            "Type",
            "URL",
            "Status",
            "Uptime %",
            "Avg Latency (ms)",
            "Successful Checks",
            "Failed Checks",
            "Downtime (s)",
            "Incidents",
            "SSL Status",
        ]
    )
    for r in monitor_rows:
        writer.writerow(
            [
                r["monitor_id"],
                r["name"],
                r["type"],
                r["url"],
                r["current_status"],
                r["uptime_percentage"] if r["uptime_percentage"] is not None else "N/A",
                r["avg_response_time_ms"] if r["avg_response_time_ms"] is not None else "N/A",
                r["successful_checks"],
                r["failed_checks"],
                r["total_downtime_seconds"],
                r["incident_count"],
                r["ssl_status"],
            ]
        )

    writer.writerow([])
    writer.writerow(["=== INCIDENT HISTORY ==="])
    writer.writerow(
        [
            "Incident ID",
            "Monitor",
            "Title",
            "Status",
            "Reason",
            "Started At (UTC)",
            "Resolved At (UTC)",
            "Downtime (s)",
            "Failed Checks",
        ]
    )
    for i in incident_rows:
        writer.writerow(
            [
                i["incident_id"],
                i["monitor_name"],
                i["title"],
                i["status"],
                i["failure_reason"],
                i["started_at"],
                i["resolved_at"],
                i["downtime_seconds"],
                i["failed_checks_count"],
            ]
        )
    return buf.getvalue().encode("utf-8")


def generate_pdf_bytes(
    monitor_rows: list[dict],
    incident_rows: list[dict],
    start: datetime,
    end: datetime,
) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title="MonitorPulse Report")
    styles = getSampleStyleSheet()
    elements = [
        Paragraph("MonitorPulse — Monitoring &amp; Incident Report", styles["Title"]),
        Paragraph(
            f"Period (UTC): {start.strftime('%Y-%m-%d %H:%M')} to {end.strftime('%Y-%m-%d %H:%M')}",
            styles["Normal"],
        ),
        Spacer(1, 14),
        Paragraph("Monitor Uptime Summary", styles["Heading2"]),
    ]

    mon_table_data = [["Name", "Status", "Uptime %", "Avg ms", "Downtime (s)", "SSL"]]
    for r in monitor_rows:
        mon_table_data.append(
            [
                r["name"][:28],
                r["current_status"],
                f"{r['uptime_percentage']:.2f}%" if r["uptime_percentage"] is not None else "N/A",
                str(r["avg_response_time_ms"]) if r["avg_response_time_ms"] is not None else "N/A",
                str(r["total_downtime_seconds"]),
                r["ssl_status"],
            ]
        )
    if len(mon_table_data) == 1:
        mon_table_data.append(["No monitors found", "-", "-", "-", "-", "-"])

    mon_table = Table(mon_table_data, repeatRows=1)
    mon_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ]
        )
    )
    elements.append(mon_table)
    elements.append(Spacer(1, 18))
    elements.append(Paragraph("Incident History", styles["Heading2"]))

    inc_table_data = [["Monitor", "Reason", "Status", "Started (UTC)", "Downtime (s)"]]
    for i in incident_rows[:50]:
        inc_table_data.append(
            [
                i["monitor_name"][:24],
                i["failure_reason"],
                i["status"],
                i["started_at"][:16],
                str(i["downtime_seconds"]),
            ]
        )
    if len(inc_table_data) == 1:
        inc_table_data.append(["No incidents in range", "-", "-", "-", "-"])

    inc_table = Table(inc_table_data, repeatRows=1)
    inc_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ]
        )
    )
    elements.append(inc_table)
    doc.build(elements)
    return buf.getvalue()
