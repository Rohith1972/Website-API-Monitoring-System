"""Initial MonitorPulse schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2027-01-01 00:00:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

PK = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column(
            "role",
            sa.Enum("USER", "ADMIN", name="user_role", native_enum=False, length=16),
            nullable=False,
            server_default="USER",
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "refresh_tokens",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.CHAR(64), nullable=False, unique=True),
        sa.Column("family_id", sa.String(36), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
        sa.Column("user_agent", sa.String(255), nullable=True),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])
    op.create_index("ix_refresh_tokens_family_id", "refresh_tokens", ["family_id"])
    op.create_index("ix_refresh_tokens_user_family", "refresh_tokens", ["user_id", "family_id"])
    op.create_index("ix_refresh_tokens_expires_at", "refresh_tokens", ["expires_at"])

    op.create_table(
        "password_reset_tokens",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.CHAR(64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("used_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_password_reset_tokens_user_id", "password_reset_tokens", ["user_id"])

    op.create_table(
        "monitors",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column(
            "type",
            sa.Enum("WEBSITE", "API", name="monitor_type", native_enum=False, length=16),
            nullable=False,
        ),
        sa.Column("url", sa.String(2048), nullable=False),
        sa.Column(
            "http_method",
            sa.Enum(
                "GET",
                "POST",
                "PUT",
                "PATCH",
                "DELETE",
                name="http_method_enum",
                native_enum=False,
                length=10,
            ),
            nullable=False,
            server_default="GET",
        ),
        sa.Column("request_headers_encrypted", sa.Text(), nullable=True),
        sa.Column("request_body_encrypted", sa.Text(), nullable=True),
        sa.Column(
            "auth_type",
            sa.Enum("NONE", "BEARER", name="monitor_auth_type", native_enum=False, length=16),
            nullable=False,
            server_default="NONE",
        ),
        sa.Column("auth_secret_encrypted", sa.Text(), nullable=True),
        sa.Column("expected_status_code", sa.SmallInteger(), nullable=False, server_default="200"),
        sa.Column("response_validation", sa.JSON(), nullable=True),
        sa.Column("interval_seconds", sa.Integer(), nullable=False, server_default="60"),
        sa.Column("timeout_seconds", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("failure_threshold", sa.SmallInteger(), nullable=False, server_default="3"),
        sa.Column("tag", sa.String(64), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "current_status",
            sa.Enum(
                "PENDING",
                "UP",
                "DOWN",
                "PAUSED",
                name="monitor_current_status",
                native_enum=False,
                length=16,
            ),
            nullable=False,
            server_default="PENDING",
        ),
        sa.Column("consecutive_failures", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_checked_at", sa.DateTime(), nullable=True),
        sa.Column("next_check_at", sa.DateTime(), nullable=True),
        sa.Column("last_dispatched_at", sa.DateTime(), nullable=True),
        sa.Column("last_response_time_ms", sa.Integer(), nullable=True),
        sa.Column("last_status_code", sa.SmallInteger(), nullable=True),
        sa.Column("ssl_monitor_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_monitors_user_id", "monitors", ["user_id"])
    op.create_index("ix_monitors_user_status", "monitors", ["user_id", "current_status"])
    op.create_index("ix_monitors_active_next_check", "monitors", ["is_active", "next_check_at"])
    op.create_index("ix_monitors_user_tag", "monitors", ["user_id", "tag"])

    op.create_table(
        "monitor_results",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column(
            "monitor_id", PK, sa.ForeignKey("monitors.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column(
            "check_source",
            sa.Enum("SCHEDULED", "MANUAL", name="check_source_enum", native_enum=False, length=16),
            nullable=False,
            server_default="SCHEDULED",
        ),
        sa.Column(
            "status",
            sa.Enum(
                "UP",
                "DOWN",
                "INFRA_ERROR",
                name="result_status_enum",
                native_enum=False,
                length=16,
            ),
            nullable=False,
        ),
        sa.Column("is_eligible", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("status_code", sa.SmallInteger(), nullable=True),
        sa.Column("response_time_ms", sa.Integer(), nullable=True),
        sa.Column("error_type", sa.String(64), nullable=True),
        sa.Column("error_message", sa.String(500), nullable=True),
        sa.Column("validation_passed", sa.Boolean(), nullable=True),
        sa.Column("validation_detail", sa.String(255), nullable=True),
        sa.Column("response_size_bytes", sa.Integer(), nullable=True),
        sa.Column("checked_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_monitor_results_monitor_id", "monitor_results", ["monitor_id"])
    op.create_index(
        "ix_monitor_results_monitor_checked", "monitor_results", ["monitor_id", "checked_at"]
    )
    op.create_index("ix_monitor_results_checked_at", "monitor_results", ["checked_at"])

    op.create_table(
        "incidents",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column(
            "monitor_id", PK, sa.ForeignKey("monitors.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("failure_description", sa.Text(), nullable=False),
        sa.Column("failure_reason", sa.String(120), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "OPEN",
                "INVESTIGATING",
                "RESOLVED",
                name="incident_status_enum",
                native_enum=False,
                length=20,
            ),
            nullable=False,
            server_default="OPEN",
        ),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("resolved_at", sa.DateTime(), nullable=True),
        sa.Column("downtime_seconds", sa.Integer(), nullable=True),
        sa.Column("failed_checks_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "active_monitor_id",
            PK,
            sa.Computed(
                "CASE WHEN status IN ('OPEN', 'INVESTIGATING') THEN monitor_id ELSE NULL END",
                persisted=False,
            ),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("active_monitor_id", name="uq_incidents_active_monitor_id"),
    )
    op.create_index("ix_incidents_monitor_id", "incidents", ["monitor_id"])
    op.create_index("ix_incidents_monitor_started", "incidents", ["monitor_id", "started_at"])
    op.create_index("ix_incidents_status_started", "incidents", ["status", "started_at"])

    op.create_table(
        "notification_settings",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column(
            "user_id",
            PK,
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("email_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("email_address", sa.String(255), nullable=True),
        sa.Column("telegram_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("telegram_bot_token_encrypted", sa.Text(), nullable=True),
        sa.Column("telegram_chat_id", sa.String(64), nullable=True),
        sa.Column("discord_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("discord_webhook_encrypted", sa.Text(), nullable=True),
        sa.Column("webhook_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("webhook_url_encrypted", sa.Text(), nullable=True),
        sa.Column("webhook_secret_encrypted", sa.Text(), nullable=True),
        sa.Column("notify_on_down", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notify_on_recovery", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notify_on_ssl_expiry", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("ssl_warning_days", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "notifications",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "monitor_id", PK, sa.ForeignKey("monitors.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column(
            "incident_id", PK, sa.ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True
        ),
        sa.Column(
            "event_type",
            sa.Enum(
                "MONITOR_DOWN",
                "INCIDENT_CREATED",
                "RECOVERY",
                "SSL_EXPIRY",
                name="notification_event_enum",
                native_enum=False,
                length=24,
            ),
            nullable=False,
        ),
        sa.Column(
            "channel",
            sa.Enum(
                "EMAIL",
                "TELEGRAM",
                "DISCORD",
                "WEBHOOK",
                name="notification_channel_enum",
                native_enum=False,
                length=16,
            ),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "PENDING",
                "SENT",
                "FAILED",
                name="notification_status_enum",
                native_enum=False,
                length=16,
            ),
            nullable=False,
            server_default="PENDING",
        ),
        sa.Column("dedup_key", sa.String(180), nullable=False, unique=True),
        sa.Column("recipient_masked", sa.String(255), nullable=True),
        sa.Column("payload_summary", sa.String(500), nullable=True),
        sa.Column("attempt_count", sa.SmallInteger(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.String(500), nullable=True),
        sa.Column("sent_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
    op.create_index("ix_notifications_monitor_id", "notifications", ["monitor_id"])
    op.create_index("ix_notifications_incident_id", "notifications", ["incident_id"])
    op.create_index("ix_notifications_user_created", "notifications", ["user_id", "created_at"])
    op.create_index("ix_notifications_status", "notifications", ["status"])

    op.create_table(
        "ssl_checks",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column(
            "monitor_id", PK, sa.ForeignKey("monitors.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("hostname", sa.String(255), nullable=False),
        sa.Column("port", sa.SmallInteger(), nullable=False, server_default="443"),
        sa.Column("is_valid", sa.Boolean(), nullable=False),
        sa.Column("issuer", sa.String(255), nullable=True),
        sa.Column("subject", sa.String(255), nullable=True),
        sa.Column("valid_from", sa.DateTime(), nullable=True),
        sa.Column("valid_to", sa.DateTime(), nullable=True),
        sa.Column("days_remaining", sa.Integer(), nullable=True),
        sa.Column("error_message", sa.String(500), nullable=True),
        sa.Column("checked_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_ssl_checks_monitor_id", "ssl_checks", ["monitor_id"])
    op.create_index("ix_ssl_checks_monitor_checked", "ssl_checks", ["monitor_id", "checked_at"])

    op.create_table(
        "incident_ai_analyses",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column(
            "incident_id", PK, sa.ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("provider", sa.String(32), nullable=False),
        sa.Column("model_name", sa.String(80), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("confirmed_facts", sa.JSON(), nullable=True),
        sa.Column("possible_causes", sa.JSON(), nullable=True),
        sa.Column("technical_explanation", sa.Text(), nullable=True),
        sa.Column("debugging_steps", sa.JSON(), nullable=True),
        sa.Column("corrective_actions", sa.JSON(), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "COMPLETED",
                "FAILED",
                name="ai_analysis_status_enum",
                native_enum=False,
                length=16,
            ),
            nullable=False,
        ),
        sa.Column("error_message", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_incident_ai_analyses_incident_id", "incident_ai_analyses", ["incident_id"])
    op.create_index(
        "ix_incident_ai_analyses_incident_created",
        "incident_ai_analyses",
        ["incident_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_table("incident_ai_analyses")
    op.drop_table("ssl_checks")
    op.drop_table("notifications")
    op.drop_table("notification_settings")
    op.drop_table("incidents")
    op.drop_table("monitor_results")
    op.drop_table("monitors")
    op.drop_table("password_reset_tokens")
    op.drop_table("refresh_tokens")
    op.drop_table("users")
