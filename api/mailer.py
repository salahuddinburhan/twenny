import logging
import smtplib
import ssl
from email.message import EmailMessage
from html import escape

from api.config import get_settings

log = logging.getLogger("uvicorn.error")


def reset_link(token: str) -> str:
    return f"{get_settings().frontend_url.rstrip('/')}/reset-password?token={token}"


def _html(username: str, link: str) -> str:
    u, l = escape(username), escape(link, quote=True)
    return f"""\
<div style="background:#2B1B17;padding:32px 12px;font-family:Arial,Helvetica,sans-serif">
  <div style="max-width:480px;margin:0 auto;background:#F4E1C1;border:6px solid #F2B134;border-radius:20px;overflow:hidden">
    <div style="background:#C1440E;padding:18px;text-align:center;color:#F2B134;font-size:26px;font-weight:bold;letter-spacing:1px">
      &#9733; TWENNY! &#9733;
    </div>
    <div style="padding:24px;color:#2B1B17;font-size:16px;line-height:1.5">
      <p>Hey <b>{u}</b>, contestant!</p>
      <p>Someone asked to reset the password for your account. Hit the big button to pick a new one.</p>
      <p style="text-align:center;margin:28px 0">
        <a href="{l}" style="background:#E8702A;color:#ffffff;text-decoration:none;font-weight:bold;padding:14px 28px;border-radius:999px;border:3px solid #2B1B17;display:inline-block">RESET MY PASSWORD</a>
      </p>
      <p style="font-size:14px">This link works <b>once</b> and expires in <b>30 minutes</b>.
      If you didn't ask for this, you can ignore this email and your password stays the same.</p>
      <p style="font-size:12px;color:#7a5a40;word-break:break-all">Button not working? Paste this into your browser:<br>{l}</p>
    </div>
  </div>
</div>"""


def send_reset_email(to: str, username: str, link: str) -> None:
    s = get_settings()
    if not s.smtp_ready:
        log.warning("SMTP is not configured (SMTP_USER/SMTP_PASSWORD). Password reset link for %s: %s", to, link)
        return
    msg = EmailMessage()
    msg["Subject"] = "Reset your Twenny password"
    msg["From"] = s.smtp_from or s.smtp_user
    msg["To"] = to
    msg.set_content(
        f"Hi {username},\n\nReset your Twenny password with this link "
        f"(single use, expires in 30 minutes):\n{link}\n\nIf you didn't ask for this, ignore this email."
    )
    msg.add_alternative(_html(username, link), subtype="html")
    try:
        deliver(msg, s.smtp_host, s.smtp_port, s.smtp_user, s.smtp_password)
    except Exception:
        log.exception("Could not send the password reset email to %s", to)


def deliver(msg: EmailMessage, host: str, port: int, user: str, password: str) -> None:
    """Send one message. Port 465 uses SSL from the start; other ports upgrade with STARTTLS."""
    context = ssl.create_default_context()
    if int(port) == 465:
        with smtplib.SMTP_SSL(host, port, timeout=20, context=context) as smtp:
            smtp.login(user, password)
            smtp.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=20) as smtp:
            smtp.starttls(context=context)
            smtp.login(user, password)
            smtp.send_message(msg)


def send_test_email(address: str, host: str, port: int, password: str) -> None:
    """The pop-up's "Test email" button: send a short message from the address to itself."""
    msg = EmailMessage()
    msg["Subject"] = "Twenny: your email works!"
    msg["From"] = f"Twenny <{address}>"
    msg["To"] = address
    msg.set_content("Good news: Twenny can send password-reset emails from this address. Have fun playing!")
    deliver(msg, host, port, address, password)
