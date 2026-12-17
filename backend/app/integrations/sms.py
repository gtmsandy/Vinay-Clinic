"""Pluggable Nepal SMS delivery adapter (Sparrow SMS / Aakash SMS / Disabled)."""

from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger("vinay.sms")


@dataclass(frozen=True)
class SMSDeliveryResult:
    """Result of dispatching an SMS message."""

    delivered: bool
    provider: str
    detail: str


class NepalSMSProvider(Protocol):
    """Adapter interface for Nepalese SMS gateways."""

    async def send_sms(self, phone_e164: str, message: str) -> SMSDeliveryResult:
        """Deliver SMS without logging OTPs or sensitive contents."""
        ...


class DisabledSMSProvider:
    """Safe default when Nepal SMS credentials are not yet configured."""

    async def send_sms(self, phone_e164: str, message: str) -> SMSDeliveryResult:
        _ = (phone_e164, message)
        logger.info("sms_delivery_skipped_provider_disabled", provider="disabled")
        return SMSDeliveryResult(
            delivered=False,
            provider="disabled",
            detail="Nepal SMS provider is disabled until gateway credentials are configured.",
        )


class SparrowSMSProvider:
    """Sparrow SMS HTTP API adapter (credentials required)."""

    ENDPOINT = "https://api.sparrowsms.com/v2/sms/"

    def __init__(self, api_token: str, sender_id: str) -> None:
        self._api_token = api_token
        self._sender_id = sender_id

    async def send_sms(self, phone_e164: str, message: str) -> SMSDeliveryResult:
        local_number = phone_e164.removeprefix("+977")
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                self.ENDPOINT,
                data={
                    "token": self._api_token,
                    "from": self._sender_id,
                    "to": local_number,
                    "text": message,
                },
            )
        if resp.status_code == 200:
            logger.info("sms_delivered", provider="sparrow")
            return SMSDeliveryResult(delivered=True, provider="sparrow", detail="sent")
        logger.warning("sms_delivery_failed", provider="sparrow", status_code=resp.status_code)
        return SMSDeliveryResult(
            delivered=False, provider="sparrow", detail=f"http_{resp.status_code}"
        )


class AakashSMSProvider:
    """Aakash SMS HTTP API adapter (credentials required)."""

    ENDPOINT = "https://sms.aakashsms.com/sms/v3/send"

    def __init__(self, api_token: str) -> None:
        self._api_token = api_token

    async def send_sms(self, phone_e164: str, message: str) -> SMSDeliveryResult:
        local_number = phone_e164.removeprefix("+977")
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                self.ENDPOINT,
                data={
                    "auth_token": self._api_token,
                    "to": local_number,
                    "text": message,
                },
            )
        if resp.status_code == 200:
            logger.info("sms_delivered", provider="aakash")
            return SMSDeliveryResult(delivered=True, provider="aakash", detail="sent")
        logger.warning("sms_delivery_failed", provider="aakash", status_code=resp.status_code)
        return SMSDeliveryResult(
            delivered=False, provider="aakash", detail=f"http_{resp.status_code}"
        )


def get_sms_provider(settings: Settings) -> NepalSMSProvider:
    """Instantiate configured Nepal SMS adapter."""
    if settings.nepal_sms_provider == "sparrow":
        return SparrowSMSProvider(settings.nepal_sms_api_token, settings.nepal_sms_sender_id)
    if settings.nepal_sms_provider == "aakash":
        return AakashSMSProvider(settings.nepal_sms_api_token)
    return DisabledSMSProvider()
