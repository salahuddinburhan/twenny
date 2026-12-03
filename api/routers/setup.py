"""First-run setup: the player's own OpenAI key (BYOK) and optional email for password resets.

Local only: these endpoints answer requests from this computer (127.0.0.1 / ::1) and, for
writes, only from the game's own page. They can write only the settings file (api/userconfig.py)
and never send a saved secret back to the browser: the key is shown masked (last four characters).
"""
import logging
from ipaddress import ip_address
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field

from api import mailer, userconfig
from api.config import get_settings

router = APIRouter(prefix="/api/setup", tags=["setup"])
log = logging.getLogger("uvicorn.error")

# The mail server is guessed from the address; "Other provider" sends host and port itself.
PROVIDERS = {
    "gmail.com": ("smtp.gmail.com", 587),
    "googlemail.com": ("smtp.gmail.com", 587),
    "outlook.com": ("smtp-mail.outlook.com", 587),
    "hotmail.com": ("smtp-mail.outlook.com", 587),
    "live.com": ("smtp-mail.outlook.com", 587),
    "msn.com": ("smtp-mail.outlook.com", 587),
    "yahoo.com": ("smtp.mail.yahoo.com", 465),
    "ymail.com": ("smtp.mail.yahoo.com", 465),
}


def local_only(request: Request) -> None:
    """Refuse anyone who is not on this computer (the test client counts as local)."""
    host = request.client.host if request.client else ""
    if host in ("testclient",):
        return
    try:
        if ip_address(host).is_loopback:
            return
    except ValueError:
        pass
    raise HTTPException(403, "Setup is only available on this computer.")


def guess_server(address: str) -> tuple[str, int] | None:
    domain = address.rsplit("@", 1)[-1].lower()
    return PROVIDERS.get(domain)


class SetupStatus(BaseModel):
    configured: bool  # a key is saved (or set by a developer's environment)
    key_hint: str | None  # masked, e.g. ••••••••abcd
    key_source: Literal["env", "file", "none"]
    model: str
    email_enabled: bool
    email_address: str | None
    smtp_host: str | None
    smtp_port: int | None


class KeyTestIn(BaseModel):
    api_key: str | None = Field(default=None, max_length=400)  # omit to test the saved key
    model: str | None = Field(default=None, max_length=100)


class EmailTestIn(BaseModel):
    address: EmailStr
    app_password: str = Field(min_length=1, max_length=200)
    smtp_host: str | None = Field(default=None, max_length=200)
    smtp_port: int | None = Field(default=None, ge=1, le=65535)


class SaveIn(BaseModel):
    api_key: str | None = Field(default=None, max_length=400)  # omit to keep the saved key
    model: str | None = Field(default=None, max_length=100)
    skip_email: bool = False
    address: EmailStr | None = None
    app_password: str | None = Field(default=None, max_length=200)  # omit to keep the saved one
    smtp_host: str | None = Field(default=None, max_length=200)
    smtp_port: int | None = Field(default=None, ge=1, le=65535)


class Result(BaseModel):
    ok: bool
    message: str


def _status() -> dict:
    s = get_settings()
    return {
        "configured": s.key_ready,
        "key_hint": userconfig.mask(s.openai_api_key),
        "key_source": userconfig.source_of("OPENAI_API_KEY"),
        "model": s.model,
        "email_enabled": s.smtp_ready,
        "email_address": s.smtp_user or None,
        "smtp_host": s.smtp_host if s.smtp_ready else None,
        "smtp_port": s.smtp_port if s.smtp_ready else None,
    }


def check_key(api_key: str, model: str) -> tuple[bool, str]:
    """One tiny request to OpenAI. Never logs the key."""
    import openai

    try:
        client = openai.OpenAI(api_key=api_key, timeout=20, max_retries=0)
        client.chat.completions.create(
            model=model, messages=[{"role": "user", "content": "Say OK."}], max_completion_tokens=16
        )
        return True, "Key works! You're ready to play."
    except openai.AuthenticationError:
        return False, "OpenAI rejected this key. Check that you copied all of it."
    except openai.PermissionDeniedError:
        return False, "This key isn't allowed to use that model."
    except openai.NotFoundError:
        return False, f"The model “{model}” wasn't found for this key. Try gpt-4o-mini."
    except openai.RateLimitError as e:
        if "insufficient_quota" in str(e):
            return False, "This key has no credit left. Add credit at platform.openai.com/settings/organization/billing."
        return True, "Key works (OpenAI is busy right now, but the key is valid)."
    except openai.BadRequestError as e:
        # Some models reject a tiny token limit; reaching this point means the key itself was accepted.
        log.info("Key test: model rejected the probe request (%s)", type(e).__name__)
        return True, "Key works! You're ready to play."
    except openai.APIConnectionError:
        return False, "Couldn't reach OpenAI. Check your internet connection."
    except Exception:
        log.warning("Key test failed with an unexpected error.")
        return False, "The key couldn't be checked. Please try again."


@router.get("/status", response_model=SetupStatus, dependencies=[Depends(local_only)])
def status():
    return _status()


@router.post("/test-key", response_model=Result, dependencies=[Depends(local_only)])
def test_key(body: KeyTestIn):
    s = get_settings()
    key = (body.api_key or "").strip() or s.openai_api_key
    if not key:
        return {"ok": False, "message": "Paste your OpenAI API key first."}
    ok, message = check_key(key, (body.model or "").strip() or s.model)
    return {"ok": ok, "message": message}


@router.post("/test-email", response_model=Result, dependencies=[Depends(local_only)])
def test_email(body: EmailTestIn):
    server = (body.smtp_host, body.smtp_port) if body.smtp_host and body.smtp_port else guess_server(body.address)
    if server is None:
        return {"ok": False, "message": "We don't know this email provider. Use “Other provider” to enter the server and port."}
    try:
        mailer.send_test_email(body.address, server[0], server[1], body.app_password)
    except Exception as e:
        log.warning("Test email failed: %s", type(e).__name__)
        return {
            "ok": False,
            "message": "Couldn't send the test email. Check the address and the app password "
            "(it's an app password, not your normal email password).",
        }
    return {"ok": True, "message": f"Test email sent to {body.address}. Check your inbox!"}


@router.post("/save", response_model=SetupStatus, dependencies=[Depends(local_only)])
def save(body: SaveIn):
    s = get_settings()
    updates: dict[str, str | None] = {}

    new_key = (body.api_key or "").strip()
    model = (body.model or "").strip() or s.model
    if new_key:
        ok, message = check_key(new_key, model)  # never store a key that doesn't work
        if not ok:
            raise HTTPException(400, message)
        updates["OPENAI_API_KEY"] = new_key
    elif not s.key_ready:
        raise HTTPException(400, "An OpenAI API key is required to play.")
    updates["OPENAI_MODEL"] = model

    if body.skip_email:
        updates.update(SMTP_USER=None, SMTP_PASSWORD=None, SMTP_HOST=None, SMTP_PORT=None, SMTP_FROM=None)
    elif body.address:
        password = (body.app_password or "").strip() or (s.smtp_password if s.smtp_user == body.address else "")
        if not password:
            raise HTTPException(400, "Add the email app password, or press Skip email.")
        server = (body.smtp_host, body.smtp_port) if body.smtp_host and body.smtp_port else guess_server(body.address)
        if server is None:
            raise HTTPException(400, "We don't know this email provider. Use “Other provider” to enter the server and port.")
        updates.update(
            SMTP_USER=str(body.address),
            SMTP_PASSWORD=password,
            SMTP_HOST=server[0],
            SMTP_PORT=str(server[1]),
            SMTP_FROM=f"Twenny <{body.address}>",
        )

    userconfig.save(updates)
    return _status()
