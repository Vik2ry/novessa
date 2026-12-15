from django.contrib import admin

from apps.donations.models import Donation, DonationPlan, PaymentWebhookEvent


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    list_display = (
        "reference",
        "donor_email",
        "amount_display",
        "provider",
        "frequency",
        "status",
        "campaign_slug",
        "created_at",
    )
    list_filter = ("provider", "frequency", "status", "currency", "campaign_slug")
    search_fields = ("reference", "provider_reference", "paystack_plan_code", "donor_email", "donor_name")
    readonly_fields = (
        "reference",
        "provider_reference",
        "paystack_plan_code",
        "paystack_subscription_code",
        "checkout_url",
        "created_at",
        "updated_at",
    )
    list_editable = ("status",)


@admin.register(DonationPlan)
class DonationPlanAdmin(admin.ModelAdmin):
    list_display = ("name", "amount_display", "currency", "interval", "paystack_plan_code", "active", "created_at")
    list_filter = ("currency", "interval", "active")
    search_fields = ("name", "paystack_plan_code")
    readonly_fields = ("paystack_plan_code", "created_at",)

    @admin.display(description="Amount")
    def amount_display(self, plan: DonationPlan) -> str:
        return f"{plan.currency} {plan.amount_minor / 100:,.2f}"


@admin.register(PaymentWebhookEvent)
class PaymentWebhookEventAdmin(admin.ModelAdmin):
    list_display = ("provider", "event_type", "signature_valid", "processed", "donation", "created_at")
    list_filter = ("provider", "event_type", "signature_valid", "processed")
    search_fields = ("event_id", "donation__reference", "error")
    readonly_fields = (
        "provider",
        "event_type",
        "event_id",
        "signature_valid",
        "processed",
        "payload",
        "error",
        "donation",
        "created_at",
    )

    def has_add_permission(self, request):
        return False
