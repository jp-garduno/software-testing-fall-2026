"""Notification gateway for email and SMS.

Both channels talk to an external provider, which is exactly the kind of
dependency a unit or integration test must not reach. The service takes its
two clients by injection, and it also takes the sleep function used between
retries so a test can exercise the retry loop without spending real seconds.

A delivery that fails on every attempt raises :class:`NotificationError`;
callers decide whether that is fatal. :class:`TaskService` treats it as
non-fatal, because a task that was saved is saved whether the e-mail left or
not.
"""

import logging
import time
from typing import Any, Callable

LOGGER = logging.getLogger(__name__)

RETRY_DELAY_SECONDS = 0.5
SMS_MIN_LENGTH = 8


class NotificationError(RuntimeError):
    """Raised when a notification could not be delivered."""


class NotificationService:
    """Sends notifications through external email and SMS clients."""

    def __init__(
        self,
        email_client: Any,
        sms_client: Any,
        max_attempts: int = 3,
        sleep: Callable[[float], Any] = time.sleep,
    ) -> None:
        """Store the gateway clients, the retry budget and the sleep function."""
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        self.email_client = email_client
        self.sms_client = sms_client
        self.max_attempts = max_attempts
        self.sleep = sleep

    def send_email(self, recipient: str, subject: str, body: str) -> bool:
        """Send an email notification.

        Raises:
            NotificationError: when the recipient is missing or every attempt
                to reach the provider fails.
        """
        if not recipient or "@" not in recipient:
            raise NotificationError("A valid recipient address is required")
        return self._deliver(
            "email", lambda: self.email_client.send(recipient, subject, body)
        )

    def send_sms(self, phone_number: str, message: str) -> bool:
        """Send an SMS notification.

        Raises:
            NotificationError: when the number is too short or every attempt
                to reach the provider fails.
        """
        if not phone_number or len(phone_number) < SMS_MIN_LENGTH:
            raise NotificationError("A valid phone number is required")
        if not message:
            raise NotificationError("An SMS message cannot be empty")
        return self._deliver("sms", lambda: self.sms_client.send(phone_number, message))

    def _deliver(self, channel: str, send: Callable[[], Any]) -> bool:
        """Call ``send`` until it succeeds or the retry budget runs out."""
        last_error = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                send()
                return True
            except (ConnectionError, TimeoutError, OSError) as error:
                last_error = error
                LOGGER.warning(
                    "%s attempt %d of %d failed: %s",
                    channel,
                    attempt,
                    self.max_attempts,
                    error,
                )
                if attempt < self.max_attempts:
                    self.sleep(RETRY_DELAY_SECONDS * attempt)
        raise NotificationError(
            "{0} delivery failed after {1} attempts".format(channel, self.max_attempts)
        ) from last_error
