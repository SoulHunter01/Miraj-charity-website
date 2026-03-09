"""
Step 7 — Admin: list donations by risk, filter by risk_level, mark as fraud/legit (labeling).
"""
from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html
from .models import DonationEvent


@admin.register(DonationEvent)
class DonationEventAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "amount",
        "risk_level_badge",
        "risk_score",
        "user",
        "campaign",
        "payment_method",
        "status",
        "label_badge",
        "created_at",
    ]
    list_filter = ["risk_level", "status", "label", "payment_method"]
    search_fields = ["user__email", "device_id", "ip_address", "campaign__title"]
    ordering = ["-created_at"]
    readonly_fields = [
        "risk_score",
        "risk_level",
        "reasons",
        "model_version",
        "created_at",
    ]
    actions = ["mark_as_fraud", "mark_as_legit"]

    def risk_level_badge(self, obj):
        if not obj.risk_level:
            return "—"
        colors = {"HIGH": "red", "MED": "orange", "LOW": "green"}
        color = colors.get(obj.risk_level, "gray")
        return format_html(
            '<span style="background: {}; color: white; padding: 3px 8px; border-radius: 4px;">{}</span>',
            color,
            obj.risk_level,
        )

    risk_level_badge.short_description = "Risk"

    def label_badge(self, obj):
        if obj.label is None:
            return "—"
        if obj.label == 1:
            return format_html('<span style="color: red;">Fraud</span>')
        return format_html('<span style="color: green;">Legit</span>')

    label_badge.short_description = "Label"

    @admin.action(description="Mark selected as fraud")
    def mark_as_fraud(self, request, queryset):
        n = queryset.update(
            label=1,
            label_reason="Marked as fraud in admin",
            labeled_by=request.user,
            labeled_at=timezone.now(),
        )
        self.message_user(request, f"{n} event(s) marked as fraud.")

    @admin.action(description="Mark selected as legit")
    def mark_as_legit(self, request, queryset):
        n = queryset.update(
            label=0,
            label_reason="Marked as legit in admin",
            labeled_by=request.user,
            labeled_at=timezone.now(),
        )
        self.message_user(request, f"{n} event(s) marked as legit.")
