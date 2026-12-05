from __future__ import annotations

import logging
import os
import smtplib
from email.message import EmailMessage
from typing import Any

logger = logging.getLogger("profile_funnel.notifier")


def _format_plain_text_digest(package: dict[str, Any]) -> str:
    ctx = package.get("effective_context", {})
    recs = package.get("recommendations", {})

    lines: list[str] = [
        "ESS11 Profile & Social/Leisure Funnel Summary",
        "=" * 46,
        f"Funnel scope level: {package.get('funnel_scope_level', 0)}",
        f"Eco cluster: {ctx.get('eco_cluster')} | Country: {ctx.get('country_iso2') or 'Anon'} | City: {ctx.get('city') or 'Anon'}",
        f"High NaN uncertainty: {ctx.get('high_nan_uncertainty', False)} (NaN count: {ctx.get('nan_count', 0)})",
        "",
        "1. Political & Civic / Social Groups:",
    ]
    for item in recs.get("political_and_social_groups", []):
        lines.append(f"  - {item}")

    lines.append("\n2. Non-Profits & Compatible Creators:")
    for item in recs.get("nonprofits_and_influencers", []):
        lines.append(f"  - {item}")

    lines.append("\n3. Social Leisure:")
    for item in recs.get("social_leisure", []):
        lines.append(f"  - {item}")

    return "\n".join(lines)


def send_profile_email(recipient_email: str, package: dict[str, Any]) -> bool:
    """
    Sends the profile recommendation digest via SMTP when EMAIL_DELIVERY_ENABLED=true
    and MAIL_PROVIDER=smtp; otherwise logs a structured summary safely for demos.
    """
    delivery_enabled = os.getenv("EMAIL_DELIVERY_ENABLED", "false").strip().lower() in ("1", "true", "yes")
    provider = os.getenv("MAIL_PROVIDER", "log_only").strip().lower()
    body_text = _format_plain_text_digest(package)

    if not delivery_enabled or provider != "smtp":
        logger.info(
            "Email digest queued in demo/log mode for %s (provider=%s, enabled=%s):\n%s",
            recipient_email,
            provider,
            delivery_enabled,
            body_text,
        )
        return True

    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587").strip())
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "").strip()
    from_email = os.getenv("SMTP_FROM_EMAIL", smtp_user or "no-reply@example.org").strip()
    use_tls = os.getenv("SMTP_USE_TLS", "true").strip().lower() in ("1", "true", "yes")

    if not smtp_host:
        logger.warning("SMTP_HOST is empty; skipping live email send to %s", recipient_email)
        return False

    msg = EmailMessage()
    msg["Subject"] = "Your ESS11 Profile — Compatible Groups, Creators & Social Leisure"
    msg["From"] = from_email
    msg["To"] = recipient_email
    msg.set_content(body_text)

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            if use_tls:
                server.starttls()
            if smtp_user and smtp_password:
                server.login(smtp_user, smtp_password)
            server.send_message(msg)
        logger.info("Profile digest email sent to %s", recipient_email)
        return True
    except Exception as exc:
        logger.error("Failed to send profile digest email to %s: %s", recipient_email, exc)
        return False