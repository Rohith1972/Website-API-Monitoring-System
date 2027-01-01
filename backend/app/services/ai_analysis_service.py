import json
import logging
from typing import Any

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.ai_analysis import IncidentAiAnalysis
from app.models.incident import Incident
from app.models.monitor import Monitor
from app.models.monitor_result import MonitorResult
from app.utils.redaction import scrub_text

logger = logging.getLogger(__name__)

SYSTEM_INSTRUCTION = """You are a senior SRE assistant analyzing a website/API monitoring incident.
Strict rules:
1. Do NOT claim a root cause without direct evidence.
2. Clearly distinguish confirmed_facts (directly observed telemetry) from possible_causes (hypotheses).
3. Return ONLY valid JSON with keys:
   summary (string),
   confirmed_facts (array of strings),
   possible_causes (array of strings),
   technical_explanation (string),
   debugging_steps (array of strings),
   corrective_actions (array of strings).
"""


def build_sanitized_incident_context(db: Session, incident: Incident, monitor: Monitor) -> dict[str, Any]:
    """Construct a strict secret-free allowlist context for the LLM.

    NEVER includes passwords, API tokens, headers, bodies, cookies, or query strings.
    """
    recent_results = list(
        db.scalars(
            select(MonitorResult)
            .where(MonitorResult.monitor_id == monitor.id)
            .order_by(MonitorResult.checked_at.desc())
            .limit(10)
        ).all()
    )
    prior_incidents = int(
        db.scalar(
            select(func.count(Incident.id)).where(
                Incident.monitor_id == monitor.id,
                Incident.id != incident.id,
            )
        )
        or 0
    )
    status_codes = [r.status_code for r in recent_results if r.status_code is not None]
    latencies = [r.response_time_ms for r in recent_results if r.response_time_ms is not None]

    return {
        "monitor_type": monitor.type,
        "http_method": monitor.http_method,
        "expected_status_code": monitor.expected_status_code,
        "failure_reason": scrub_text(incident.failure_reason, max_length=120),
        "failure_description": scrub_text(incident.failure_description, max_length=300),
        "failed_checks_count": incident.failed_checks_count,
        "recent_status_codes": status_codes[:10],
        "avg_recent_response_time_ms": round(sum(latencies) / len(latencies), 1) if latencies else None,
        "prior_incident_count": prior_incidents,
        "incident_status": incident.status,
    }


def _call_gemini(prompt: str, api_key: str, model_name: str, timeout: float) -> dict[str, Any]:
    model = model_name or "gemini-2.0-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": f"{SYSTEM_INSTRUCTION}\n\nIncident telemetry:\n{prompt}"}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    with httpx.Client(timeout=timeout) as client:
        resp = client.post(url, params={"key": api_key}, json=payload)
        resp.raise_for_status()
        data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)


def _call_groq(prompt: str, api_key: str, model_name: str, timeout: float) -> dict[str, Any]:
    model = model_name or "llama-3.3-70b-versatile"
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_INSTRUCTION},
            {"role": "user", "content": f"Incident telemetry:\n{prompt}"},
        ],
    }
    with httpx.Client(timeout=timeout) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        return json.loads(content)


def _build_heuristic_fallback(context: dict[str, Any]) -> dict[str, Any]:
    reason = context.get("failure_reason") or "CHECK_FAILED"
    expected = context.get("expected_status_code")
    codes = context.get("recent_status_codes") or []
    facts = [
        f"Monitor type: {context.get('monitor_type')} ({context.get('http_method')}).",
        f"Expected HTTP status: {expected}.",
        f"Recorded {context.get('failed_checks_count')} consecutive failed checks.",
    ]
    if codes:
        facts.append(f"Recent observed HTTP status codes: {codes[:5]}.")

    possible_causes_map = {
        "TIMEOUT": [
            "Upstream server may be overloaded or blocked on slow database queries.",
            "Network congestion or firewall throttling may be delaying responses.",
        ],
        "STATUS_MISMATCH": [
            "Application may be returning an error status (5xx) due to a recent deployment or dependency outage.",
            "Endpoint configuration or authentication rules may have changed (e.g. returning 401/403/404).",
        ],
        "VALIDATION_FAILED": [
            "Response payload schema or health indicator field may have changed.",
            "A downstream dependency reported unhealthy inside the JSON body.",
        ],
        "CONNECTION_ERROR": [
            "Target host may be unreachable, restarting, or refusing TCP connections.",
            "DNS resolution or TLS handshake may be failing.",
        ],
    }
    causes = possible_causes_map.get(
        reason,
        [
            "Transient network instability or upstream service degradation.",
            "Application-level fault or resource exhaustion on the target service.",
        ],
    )
    return {
        "summary": f"Service failed checks due to {reason} ({context.get('failed_checks_count')} consecutive failures). Configure GEMINI_API_KEY or GROQ_API_KEY for live LLM diagnostics.",
        "confirmed_facts": facts,
        "possible_causes": causes,
        "technical_explanation": (
            "Rule-based diagnostic fallback generated because no external AI provider is configured. "
            "No root cause is asserted without server logs or APM traces."
        ),
        "debugging_steps": [
            "Inspect target application and reverse-proxy logs around the incident start timestamp.",
            "Check CPU, memory, and database connection pool utilization on the upstream service.",
            "Verify recent deployments, environment changes, and DNS/TLS health.",
        ],
        "corrective_actions": [
            "Roll back any faulty recent release if correlated with the outage start time.",
            "Restart unhealthy workers or scale capacity if resource exhaustion is confirmed.",
            "Confirm recovery via a manual test check once remediated.",
        ],
    }


def analyze_incident(
    db: Session,
    incident: Incident,
    monitor: Monitor,
) -> IncidentAiAnalysis:
    settings = get_settings()
    context = build_sanitized_incident_context(db, incident, monitor)
    prompt = json.dumps(context, indent=2)

    provider = settings.ai_provider
    model_name = settings.ai_model_name or (
        "gemini-2.0-flash" if provider == "gemini" else "llama-3.3-70b-versatile"
    )
    timeout = float(settings.ai_timeout_seconds)

    try:
        if provider == "gemini" and settings.gemini_api_key:
            parsed = _call_gemini(prompt, settings.gemini_api_key, model_name, timeout)
            used_provider = "gemini"
        elif provider == "groq" and settings.groq_api_key:
            parsed = _call_groq(prompt, settings.groq_api_key, model_name, timeout)
            used_provider = "groq"
        else:
            parsed = _build_heuristic_fallback(context)
            used_provider = "fallback"
            model_name = "deterministic-sre-rules"

        analysis = IncidentAiAnalysis(
            incident_id=incident.id,
            provider=used_provider,
            model_name=model_name[:80],
            summary=str(parsed.get("summary", ""))[:2000],
            confirmed_facts=[str(x) for x in (parsed.get("confirmed_facts") or [])][:10],
            possible_causes=[str(x) for x in (parsed.get("possible_causes") or [])][:10],
            technical_explanation=str(parsed.get("technical_explanation", ""))[:4000],
            debugging_steps=[str(x) for x in (parsed.get("debugging_steps") or [])][:10],
            corrective_actions=[str(x) for x in (parsed.get("corrective_actions") or [])][:10],
            status="COMPLETED",
        )
    except httpx.HTTPStatusError as exc:
        err_msg = "AI provider rate limit exceeded." if exc.response.status_code == 429 else f"AI provider error (HTTP {exc.response.status_code})."
        logger.warning("AI analysis failed for incident_id=%s: %s", incident.id, err_msg)
        analysis = IncidentAiAnalysis(
            incident_id=incident.id,
            provider=provider,
            model_name=model_name[:80],
            status="FAILED",
            error_message=err_msg,
        )
    except Exception as exc:
        logger.warning("AI analysis error for incident_id=%s: %s", incident.id, exc)
        analysis = IncidentAiAnalysis(
            incident_id=incident.id,
            provider=provider,
            model_name=model_name[:80],
            status="FAILED",
            error_message=scrub_text(f"AI provider unavailable: {type(exc).__name__}"),
        )

    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return analysis
