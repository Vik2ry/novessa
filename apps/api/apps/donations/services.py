import hmac
import json
from hashlib import sha512

import requests
from django.conf import settings

from apps.donations.models import Donation, DonationPlan, make_reference
from apps.mailer.services import MailgunEmailService


class PaymentError(RuntimeError):
    pass


def _paystack_headers() -> dict:
    return {"Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}"}


def _paystack_configured() -> bool:
    return bool(settings.PAYSTACK_SECRET_KEY) and not settings.PAYSTACK_SECRET_KEY.startswith("sk_test_replace")


def get_or_create_paystack_plan(amount_minor: int, currency: str, name: str) -> DonationPlan:
    """Return the Paystack plan for this amount/currency, creating it once if needed."""
    plan, _ = DonationPlan.objects.get_or_create(
        amount_minor=amount_minor,
        currency=currency,
        interval="monthly",
        defaults={"name": name},
    )
    if plan.paystack_plan_code:
        return plan

    response = requests.post(
        f"{settings.PAYSTACK_BASE_URL}/plan",
        headers=_paystack_headers(),
        json={
            "name": name,
            "amount": amount_minor,
            "interval": "monthly",
            "currency": currency,
        },
        timeout=15,
    )
    response.raise_for_status()
    payload = response.json()
    if not payload.get("status"):
        raise PaymentError(payload.get("message", "Unable to create Paystack plan"))

    plan.name = name
    plan.paystack_plan_code = payload["data"]["plan_code"]
    plan.save(update_fields=["name", "paystack_plan_code"])
    return plan


def initialize_paystack_checkout(donation: Donation) -> str:
    callback_url = f"{settings.FRONTEND_URL}/donate/success?reference={donation.reference}"
    if not _paystack_configured():
        return callback_url

    body = {
        "email": donation.donor_email,
        "amount": donation.amount_minor,
        "currency": donation.currency,
        "reference": donation.reference,
        "callback_url": callback_url,
        "channels": settings.PAYSTACK_CHANNELS,
        "metadata": {
            "donor_name": donation.donor_name,
            "campaign_slug": donation.campaign_slug,
            "frequency": donation.frequency,
            **donation.metadata,
        },
    }

    # Recurring gifts are driven by a Paystack plan: attaching the plan code makes
    # Paystack set up the subscription and keep charging the donor every month.
    if donation.is_recurring:
        plan = get_or_create_paystack_plan(
            amount_minor=donation.amount_minor,
            currency=donation.currency,
            name=f"Novessa Monthly {donation.currency} {donation.amount_minor / 100:,.0f}",
        )
        body["plan"] = plan.paystack_plan_code
        donation.paystack_plan_code = plan.paystack_plan_code
        donation.save(update_fields=["paystack_plan_code"])

    response = requests.post(
        f"{settings.PAYSTACK_BASE_URL}/transaction/initialize",
        headers=_paystack_headers(),
        json=body,
        timeout=15,
    )
    response.raise_for_status()
    payload = response.json()
    if not payload.get("status"):
        raise PaymentError(payload.get("message", "Unable to initialize Paystack checkout"))
    return payload["data"]["authorization_url"]


def is_valid_paystack_signature(raw_body: bytes, signature: str) -> bool:
    if not settings.PAYSTACK_SECRET_KEY or not signature:
        return False
    expected = hmac.new(settings.PAYSTACK_SECRET_KEY.encode(), raw_body, sha512).hexdigest()
    return hmac.compare_digest(expected, signature)


def _plan_code_from(data: dict) -> str:
    plan = data.get("plan")
    if isinstance(plan, dict):
        return plan.get("plan_code", "")
    if isinstance(plan, str):
        return plan
    return ""


def _customer_email_from(data: dict) -> str:
    customer = data.get("customer") or {}
    return customer.get("email") or data.get("email", "")


def _resolve_donation(event_type: str, data: dict):
    """Map a Paystack event to a Donation, materialising recurring charges.

    The first monthly payment carries our own reference, but every follow-up
    charge arrives with a new Paystack reference. Those are matched back to the
    donor's plan and recorded as their own completed donations.
    """
    donation = Donation.objects.filter(reference=data.get("reference")).first()
    if donation:
        return donation

    plan_code = _plan_code_from(data)
    if not plan_code:
        return None

    source = Donation.objects.filter(paystack_plan_code=plan_code)
    email = _customer_email_from(data)
    if email:
        source = source.filter(donor_email=email)
    source = source.order_by("created_at").first()
    if not source:
        return None

    if event_type == "charge.success":
        return Donation.objects.create(
            provider=Donation.Provider.PAYSTACK,
            donor_name=source.donor_name,
            donor_email=source.donor_email,
            amount_minor=int(data.get("amount") or source.amount_minor),
            currency=(data.get("currency") or source.currency).upper(),
            campaign_slug=source.campaign_slug,
            frequency=Donation.Frequency.MONTHLY,
            reference=data.get("reference") or make_reference(),
            paystack_plan_code=plan_code,
            metadata={
                **(source.metadata or {}),
                "recurring": True,
                "parentReference": source.reference,
            },
        )
    return source


def apply_paystack_event(raw_body: bytes, signature: str):
    from apps.donations.models import PaymentWebhookEvent

    payload = json.loads(raw_body.decode("utf-8") or "{}")
    data = payload.get("data", {})
    event_type = payload.get("event", "unknown")
    signature_valid = is_valid_paystack_signature(raw_body, signature)
    webhook = PaymentWebhookEvent.objects.create(
        provider="paystack",
        event_type=event_type,
        event_id=str(
            data.get("id", data.get("reference", data.get("subscription_code", "")))
        ),
        signature_valid=signature_valid,
        payload=payload,
    )
    if not signature_valid:
        webhook.error = "Invalid Paystack signature"
        webhook.save(update_fields=["error"])
        return webhook

    donation = _resolve_donation(event_type, data)
    if not donation:
        webhook.error = "Donation not found"
        webhook.save(update_fields=["error"])
        return webhook

    webhook.donation = donation
    if event_type == "charge.success":
        donation.status = Donation.Status.COMPLETED
        donation.provider_reference = data.get("reference", donation.reference)
        donation.save(update_fields=["status", "provider_reference", "updated_at"])
        MailgunEmailService.donation_receipt(
            donation.donor_email,
            donation.donor_name,
            donation.amount_display,
            donation.reference,
        )
    elif event_type in {"charge.failed", "charge.abandoned"}:
        donation.status = Donation.Status.FAILED
        donation.save(update_fields=["status", "updated_at"])
    elif event_type == "refund.processed":
        donation.status = Donation.Status.REFUNDED
        donation.save(update_fields=["status", "updated_at"])
    elif event_type == "subscription.create":
        subscription_code = data.get("subscription_code", "")
        if subscription_code:
            donation.paystack_subscription_code = subscription_code
            donation.save(update_fields=["paystack_subscription_code", "updated_at"])
    elif event_type in {"subscription.disable", "subscription.not_renew"}:
        donation.metadata = {**(donation.metadata or {}), "subscriptionStatus": event_type}
        donation.save(update_fields=["metadata", "updated_at"])

    webhook.processed = True
    webhook.save(update_fields=["donation", "processed"])
    return webhook
