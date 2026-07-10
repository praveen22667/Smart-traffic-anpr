"""
notifier.py
------------
Sends the e-challan to the vehicle owner via SMS and email.

- If Twilio credentials are set in config.py / environment variables, a real
  SMS is sent via the Twilio API.
- If SMTP credentials are set, a real email is sent.
- If credentials are missing, the system runs in DRY RUN mode: the message
  is written to logs/notifications.log instead of failing, so the full
  pipeline can still be demonstrated end-to-end without live accounts.
"""

import os
import smtplib
import datetime
from email.mime.text import MIMEText
import config
import database


def _log_dry_run(kind, to, subject, body):
    os.makedirs(config.LOG_DIR, exist_ok=True)
    log_path = os.path.join(config.LOG_DIR, "notifications.log")
    with open(log_path, "a") as f:
        f.write(f"\n--- {kind} DRY RUN [{datetime.datetime.now().isoformat()}] ---\n")
        f.write(f"To: {to}\nSubject: {subject}\n{body}\n")


def _build_message(challan):
    subject = f"Traffic e-Challan #{challan['challan_id']} - {challan['violation_type'].replace('_', ' ').title()}"
    body = (
        f"Dear vehicle owner,\n\n"
        f"An automatic traffic violation was detected for vehicle {challan['plate_number']}.\n"
        f"Violation type : {challan['violation_type'].replace('_', ' ').title()}\n"
        f"Location       : {challan['location']}\n"
        f"Fine amount    : Rs. {challan['fine_amount']}\n"
        f"Challan ID     : {challan['challan_id']}\n\n"
        f"Please pay the fine within 15 days to avoid penalty escalation.\n"
        f"This is an automated message from the Smart Traffic Enforcement System."
    )
    return subject, body


def send_sms(phone_number, challan):
    subject, body = _build_message(challan)
    sms_text = f"{subject}\n{body}"

    if config.TWILIO_ACCOUNT_SID and config.TWILIO_AUTH_TOKEN and phone_number:
        try:
            from twilio.rest import Client
            client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
            client.messages.create(body=sms_text, from_=config.TWILIO_FROM_NUMBER, to=phone_number)
            return True
        except Exception as e:
            _log_dry_run("SMS-ERROR", phone_number, subject, f"{body}\n\n[Error: {e}]")
            return False
    else:
        _log_dry_run("SMS", phone_number, subject, body)
        return False  # False = not actually sent (dry run), but logged


def send_email(email_address, challan):
    subject, body = _build_message(challan)

    if config.SMTP_USERNAME and config.SMTP_PASSWORD and email_address:
        try:
            msg = MIMEText(body)
            msg["Subject"] = subject
            msg["From"] = config.SMTP_FROM_ADDR
            msg["To"] = email_address

            with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as server:
                server.starttls()
                server.login(config.SMTP_USERNAME, config.SMTP_PASSWORD)
                server.sendmail(config.SMTP_FROM_ADDR, [email_address], msg.as_string())
            return True
        except Exception as e:
            _log_dry_run("EMAIL-ERROR", email_address, subject, f"{body}\n\n[Error: {e}]")
            return False
    else:
        _log_dry_run("EMAIL", email_address, subject, body)
        return False


def notify_owner(challan, owner):
    """
    owner: dict from database.lookup_vehicle() (may be None if plate was
    not recognized or not found in the registry).
    """
    sms_ok = False
    email_ok = False

    if owner:
        sms_ok = send_sms(owner.get("owner_phone"), challan)
        email_ok = send_email(owner.get("owner_email"), challan)
    else:
        _log_dry_run("SMS", "UNKNOWN OWNER", *_build_message(challan))
        _log_dry_run("EMAIL", "UNKNOWN OWNER", *_build_message(challan))

    database.mark_notification_sent(challan["challan_id"], sms=sms_ok, email=email_ok)
    return sms_ok, email_ok
