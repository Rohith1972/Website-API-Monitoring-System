from datetime import timedelta
from unittest.mock import patch

from app.models.monitor import Monitor
from app.models.user import User, utcnow
from app.services import notification_service, ssl_service
from app.tests.conftest import register_and_login


def test_ssl_threshold_selection():
    assert ssl_service.evaluate_ssl_warning_threshold(45, [30, 14, 7, 1]) is None
    assert ssl_service.evaluate_ssl_warning_threshold(25, [30, 14, 7, 1]) == 30
    assert ssl_service.evaluate_ssl_warning_threshold(5, [30, 14, 7, 1]) == 7
    assert ssl_service.evaluate_ssl_warning_threshold(1, [30, 14, 7, 1]) == 1


def test_ssl_expiry_notification_deduplicates(client, db_session):
    headers = register_and_login(client, email="ssl@example.com")
    user = db_session.query(User).filter(User.email == "ssl@example.com").one()
    mon = Monitor(user_id=user.id, name="Secure App", type="WEBSITE", url="https://example.com")
    db_session.add(mon)
    db_session.commit()

    expiry = utcnow() + timedelta(days=6)
    fake_cert = {
        "hostname": "example.com",
        "port": 443,
        "is_valid": True,
        "issuer": "Let's Encrypt",
        "subject": "example.com",
        "valid_from": utcnow() - timedelta(days=84),
        "valid_to": expiry,
        "days_remaining": 6,
        "error_message": None,
    }

    with patch("app.services.notification_service.send_email") as mock_email:
        # First check triggers warning for 7-day threshold
        ssl_service.run_and_store_ssl_check(db_session, mon, cert_data=fake_cert)
        # Second check on same expiry & threshold MUST NOT resend email
        ssl_service.run_and_store_ssl_check(db_session, mon, cert_data=fake_cert)

    assert mock_email.call_count == 1
    history = client.get(f"/api/v1/monitors/{mon.id}/ssl", headers=headers)
    assert history.status_code == 200
    assert len(history.json()) == 2
    assert history.json()[0]["issuer"] == "Let's Encrypt"
