from __future__ import annotations

import logging
import os
import smtplib
from email.message import EmailMessage
from typing import Any

logger = logging.getLogger("profile_funnel.notifier")


def _mask_email(email: str) -> str:
    cleaned = email.strip()
    if "@" not in cleaned:
        return "***"
    local, domain = cleaned.split("@", 1)
    prefix = local[:2] if len(local) >= 2 else local[:1]
    return f"{prefix}***@{domain}"


def _parse_bool_env(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _parse_port_env(name: str, default: int = 587) -> int:
    raw = os.getenv(name, str(default)).strip()
    try:
        return int(raw)
    except ValueError:
        logger.warning("Invalid %s value; falling back to default port %d", name, default)
        return default


def _format_plain_text_digest(package: dict[str, Any]) -> str:
    ctx = package.get("effective_context", {})
    recs = package.get("recommendations", {})

    lines: list[str] = [
        "ESS11 Profile & Social/Leisure Funnel Summary",
        "=" * 46,
        f"Funnel scope level: {package.get('funnel_scope_level', 0)}",
        (
            f"Eco cluster: {ctx.get('eco_cluster')} | "
            f"Country: {ctx.get('country_iso2') or 'Anon'} | "
            f"City: {ctx.get('city') or 'Anon'}"
        ),
        (
            f"High NaN uncertainty: {ctx.get('high_nan_uncertainty', False)} "
            f"(NaN count: {ctx.get('nan_count', 0)})"
        ),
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
    recipient = (recipient_email or "").strip()
    if not recipient or "@" not in recipient:
        logger.info("Skipping email dispatch: recipient missing or invalid")
        return False

    masked_recipient = _mask_email(recipient)
    delivery_enabled = _parse_bool_env("EMAIL_DELIVERY_ENABLED", default=False)
    provider = os.getenv("MAIL_PROVIDER", "log_only").strip().lower()
    body_text = _format_plain_text_digest(package)

    if not delivery_enabled or provider != "smtp":
        logger.info(
            "Email digest handled in non-SMTP mode (provider=%s, enabled=%s, target=%s)",
            provider,
            delivery_enabled,
            masked_recipient,
        )
        return True

    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port = _parse_port_env("SMTP_PORT", default=587)
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "").strip()
    from_email = (
        os.getenv("SMTP_FROM_EMAIL", "").strip()
        or os.getenv("MAIL_FROM", "").strip()
        or smtp_user
        or "no-reply@example.org"
    )
    use_tls = _parse_bool_env("SMTP_USE_TLS", default=True)
    timeout_sec = _parse_port_env("SMTP_TIMEOUT", default=15)

    if not smtp_host:
        logger.warning("SMTP_HOST is not configured; skipping live email send (target=%s)", masked_recipient)
        return False

    msg = EmailMessage()
    msg["Subject"] = "Your ESS11 Profile — Compatible Groups, Creators & Social Leisure"
    msg["From"] = from_email
    msg["To"] = recipient
    msg.set_content(body_text)

    try:
        if smtp_port == 465:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=timeout_sec) as server:
                if smtp_user and smtp_password:
                    server.login(smtp_user, smtp_password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=timeout_sec) as server:
                if use_tls:
                    server.starttls()
                if smtp_user and smtp_password:
                    server.login(smtp_user, smtp_password)
                server.send_message(msg)
        logger.info("Profile digest email dispatched via SMTP (target=%s)", masked_recipient)
        return True
    except Exception as exc:
        logger.error(
            "SMTP dispatch failed (%s, target=%s): %s",
            type(exc).__name__,
            masked_recipient,
            exc,
        )
        return False
