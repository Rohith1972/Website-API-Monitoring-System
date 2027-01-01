from unittest.mock import patch

from app.core.encryption import encrypt_secret
from app.models.monitor import Monitor
from app.models.user import User
from app.services import notification_service
from app.tests.conftest import register_and_login


def test_notification_deduplication_and_multi_channel_dispatch(client, db_session):
    headers = register_and_login(client, email="notif@example.com")
    user = db_session.query(User).filter(User.email == "notif@example.com").one()

    mon = Monitor(user_id=user.id, name="Main Site", type="WEBSITE", url="https://example.com")
    db_session.add(mon)
    db_session.commit()

    settings_row = notification_service.get_or_create_settings(db_session, user)
    settings_row.email_enabled = False
    settings_row.telegram_enabled = True
    settings_row.telegram_bot_token_encrypted = encrypt_secret("123456:ABCDEF_TOKEN")
    settings_row.telegram_chat_id = "987654321"
    settings_row.discord_enabled = True
    settings_row.discord_webhook_encrypted = encrypt_secret("https://discord.com/api/webhooks/1/abc")
    db_session.commit()

    with (
        patch("app.services.notification_service.send_telegram") as mock_tg,
        patch("app.services.notification_service.send_discord") as mock_dc,
    ):
        first = notification_service.dispatch_notifications(
            db=db_session,
            user=user,
            monitor_id=mon.id,
            event_type="INCIDENT_CREATED",
            title="Main Site DOWN",
            message="HTTP 500",
            dedup_base_key="incident:42:created",
        )
        # Re-running with same dedup key MUST send zero duplicates
        second = notification_service.dispatch_notifications(
            db=db_session,
            user=user,
            monitor_id=mon.id,
            event_type="INCIDENT_CREATED",
            title="Main Site DOWN",
            message="HTTP 500",
            dedup_base_key="incident:42:created",
        )

    assert len(first) == 2
    assert len(second) == 0
    assert mock_tg.call_count == 1
    assert mock_dc.call_count == 1

    # API log must never expose secrets
    logs = client.get("/api/v1/notifications", headers=headers)
    assert logs.status_code == 200
    assert logs.json()["total"] == 2
    assert "ABCDEF_TOKEN" not in logs.text
    assert "webhooks/1/abc" not in logs.text


def test_notification_settings_api_masks_secrets(client):
    headers = register_and_login(client, email="prefs@example.com")
    upd = client.put(
        "/api/v1/notification-settings",
        headers=headers,
        json={
            "telegram_enabled": True,
            "telegram_bot_token": "bot_secret_token_999",
            "telegram_chat_id": "111222333",
            "notify_on_recovery": True,
        },
    )
    assert upd.status_code == 200
    assert upd.json()["has_telegram_token"] is True
    assert "bot_secret_token_999" not in upd.text
