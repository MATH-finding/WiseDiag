from __future__ import annotations

import smtplib
from email.message import EmailMessage

from app.core.settings import settings


class EmailDeliveryError(Exception):
    pass


def send_verification_code_email(*, to_email: str, code: str, subject_prefix: str, purpose: str) -> None:
    if not settings.email_enabled:
        raise EmailDeliveryError("邮件验证码服务未启用，请联系管理员配置邮箱发送能力")
    if not settings.email_smtp_host.strip() or not settings.email_from_address.strip():
        raise EmailDeliveryError("邮件验证码服务配置不完整，请联系管理员检查 SMTP 配置")
    if settings.email_smtp_use_tls and settings.email_smtp_use_ssl:
        raise EmailDeliveryError("SMTP 配置错误：不能同时启用 TLS 和 SSL")

    message = EmailMessage()
    from_display = settings.email_from_name.strip()
    from_address = settings.email_from_address.strip()
    message["Subject"] = f"{subject_prefix}验证码"
    message["From"] = f"{from_display} <{from_address}>" if from_display else from_address
    message["To"] = to_email
    message.set_content(
        "\n".join(
            [
                f"您正在进行{purpose}操作。",
                f"本次验证码：{code}",
                "验证码 10 分钟内有效，请勿泄露给他人。",
                "如非本人操作，请忽略本邮件并尽快检查账号安全。",
            ]
        )
    )

    try:
        if settings.email_smtp_use_ssl:
            with smtplib.SMTP_SSL(settings.email_smtp_host, settings.email_smtp_port, timeout=15) as smtp:
                _login_if_needed(smtp)
                smtp.send_message(message)
            return

        with smtplib.SMTP(settings.email_smtp_host, settings.email_smtp_port, timeout=15) as smtp:
            if settings.email_smtp_use_tls:
                smtp.starttls()
            _login_if_needed(smtp)
            smtp.send_message(message)
    except OSError as exc:
        raise EmailDeliveryError("验证码邮件发送失败，请稍后重试") from exc
    except smtplib.SMTPException as exc:
        raise EmailDeliveryError("验证码邮件发送失败，请稍后重试") from exc



def _login_if_needed(smtp: smtplib.SMTP) -> None:
    username = settings.email_smtp_username.strip()
    if not username:
        return
    smtp.login(username, settings.email_smtp_password)
