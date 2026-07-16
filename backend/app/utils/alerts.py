import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Optional
import httpx
from app.config import settings

def send_email_alert(recipient: str, subject: str, body_html: str) -> bool:
    """Dispatches a rich HTML email alert using configured SMTP server details."""
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        print("SMTP Credentials not configured. Skipping email dispatch.")
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_FROM
        msg["To"] = recipient

        part = MIMEText(body_html, "html")
        msg.attach(part)

        # Connect to SMTP server
        server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT)
        server.starttls()
        server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.sendmail(settings.SMTP_FROM, recipient, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        print(f"Failed to send email alert: {e}")
        return False

def send_slack_webhook(webhook_url: str, asset_name: str, url: str, status: str, findings: List[str]) -> bool:
    """Sends a structured alert card to a Slack webhook channel."""
    if not webhook_url:
        return False

    color = "#F43F5E" if status == "DEFACED" else ("#F59E0B" if status == "WARNING" else "#10B981")
    findings_str = "\n".join([f"• {f}" for f in findings]) if findings else "No immediate issues detected."
    
    payload = {
        "attachments": [
            {
                "color": color,
                "title": f"DefaceGuard Security Alert: {asset_name}",
                "title_link": url,
                "fields": [
                    {"title": "Target URL", "value": url, "short": True},
                    {"title": "Overall Status", "value": f"*{status}*", "short": True},
                    {"title": "Findings Summary", "value": findings_str, "short": False}
                ],
                "footer": "DefaceGuard Platform",
                "ts": int(datetime_timestamp())
            }
        ]
    }
    
    try:
        with httpx.Client(timeout=5.0) as client:
            resp = client.post(webhook_url, json=payload)
            return resp.status_code == 200
    except Exception as e:
        print(f"Slack webhook dispatch failed: {e}")
        return False

def send_discord_webhook(webhook_url: str, asset_name: str, url: str, status: str, findings: List[str]) -> bool:
    """Sends an embed card to a Discord webhook channel."""
    if not webhook_url:
        return False

    color_decimal = 16007006 if status == "DEFACED" else (16113931 if status == "WARNING" else 1096065)
    findings_str = "\n".join([f"• {f}" for f in findings]) if findings else "No immediate issues detected."

    payload = {
        "embeds": [
            {
                "title": f"DefaceGuard Security Alert: {asset_name}",
                "url": url,
                "color": color_decimal,
                "fields": [
                    {"name": "Target URL", "value": url, "inline": True},
                    {"name": "Status", "value": status, "inline": True},
                    {"name": "Findings & Details", "value": findings_str, "inline": False}
                ],
                "footer": {"text": "DefaceGuard Security Platform"}
            }
        ]
    }

    try:
        with httpx.Client(timeout=5.0) as client:
            resp = client.post(webhook_url, json=payload)
            return resp.status_code == 204 or resp.status_code == 200
    except Exception as e:
        print(f"Discord webhook dispatch failed: {e}")
        return False

def datetime_timestamp() -> float:
    import time
    return time.time()

def dispatch_alerts(
    asset_name: str,
    url: str,
    status: str,
    findings: List[str],
    email_recipient: Optional[str] = None
) -> None:
    """Helper to dispatch alerts across all configured channels."""
    # 1. Email Alert
    if email_recipient:
        subject = f"[{status}] DefaceGuard Alert - {asset_name}"
        findings_li = "".join([f"<li>{f}</li>" for f in findings]) if findings else "<li>No issues found</li>"
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background-color: #f3f4f6; padding: 20px;">
            <div style="background-color: #ffffff; padding: 30px; border-radius: 8px; max-width: 600px; margin: 0 auto; border-top: 5px solid {'#ef4444' if status == 'DEFACED' else '#f59e0b'};">
                <h2 style="color: #1f2937;">DefaceGuard Security Scan Alert</h2>
                <p>An active assessment scan has detected a change in status for your registered asset.</p>
                <table style="width: 100%; margin-top: 20px; border-collapse: collapse;">
                    <tr>
                        <td style="padding: 8px; font-weight: bold; border-bottom: 1px solid #e5e7eb;">Asset Name:</td>
                        <td style="padding: 8px; border-bottom: 1px solid #e5e7eb;">{asset_name}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px; font-weight: bold; border-bottom: 1px solid #e5e7eb;">URL:</td>
                        <td style="padding: 8px; border-bottom: 1px solid #e5e7eb;"><a href="{url}">{url}</a></td>
                    </tr>
                    <tr>
                        <td style="padding: 8px; font-weight: bold; border-bottom: 1px solid #e5e7eb;">Status:</td>
                        <td style="padding: 8px; border-bottom: 1px solid #e5e7eb; color: {'#ef4444' if status == 'DEFACED' else '#f59e0b'}; font-weight: bold;">{status}</td>
                    </tr>
                </table>
                <h3 style="color: #1f2937; margin-top: 30px;">Scan Findings</h3>
                <ul style="color: #4b5563;">
                    {findings_li}
                </ul>
                <p style="margin-top: 40px; font-size: 12px; color: #9ca3af; text-align: center;">This is an automated security alert from DefaceGuard.</p>
            </div>
        </body>
        </html>
        """
        send_email_alert(email_recipient, subject, html_body)

    # 2. Slack Webhook
    if settings.SLACK_WEBHOOK_URL:
        send_slack_webhook(settings.SLACK_WEBHOOK_URL, asset_name, url, status, findings)

    # 3. Discord Webhook
    if settings.DISCORD_WEBHOOK_URL:
        send_discord_webhook(settings.DISCORD_WEBHOOK_URL, asset_name, url, status, findings)
