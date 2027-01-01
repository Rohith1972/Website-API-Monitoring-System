from app.models.incident import Incident
from app.models.monitor_result import MonitorResult
from app.tests.conftest import register_and_login


def test_reports_json_csv_and_pdf_exports(client, db_session):
    headers = register_and_login(client, email="rep@example.com")
    mon = client.post(
        "/api/v1/monitors",
        headers=headers,
        json={"name": "Report Site", "type": "WEBSITE", "url": "https://example.com"},
    ).json()

    db_session.add(
        MonitorResult(
            monitor_id=mon["id"],
            status="UP",
            is_eligible=True,
            status_code=200,
            response_time_ms=110,
        )
    )
    db_session.add(
        Incident(
            monitor_id=mon["id"],
            title="Report Site DOWN",
            failure_description="502",
            failure_reason="STATUS_MISMATCH",
            status="RESOLVED",
            downtime_seconds=90,
        )
    )
    db_session.commit()

    mon_rep = client.get("/api/v1/reports/monitors", headers=headers)
    assert mon_rep.status_code == 200
    assert mon_rep.json()["items"][0]["uptime_percentage"] == 100.0

    csv_res = client.get("/api/v1/reports/export?format=csv", headers=headers)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "Report Site" in csv_res.text

    pdf_res = client.get("/api/v1/reports/export?format=pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")
