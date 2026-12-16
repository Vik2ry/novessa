from django.db import migrations

WHATSAPP_NUMBER = "+234 702 559 4783"

# Second-half-of-year donation growth, completing the January-December series
# shown on the impact dashboard graph.
GROWTH = [
    {"month": "Jan", "value": 22},
    {"month": "Feb", "value": 31},
    {"month": "Mar", "value": 44},
    {"month": "Apr", "value": 42},
    {"month": "May", "value": 58},
    {"month": "Jun", "value": 67},
    {"month": "Jul", "value": 71},
    {"month": "Aug", "value": 76},
    {"month": "Sep", "value": 81},
    {"month": "Oct", "value": 86},
    {"month": "Nov", "value": 92},
    {"month": "Dec", "value": 98},
]


def update_site_summary(apps, schema_editor):
    SiteSetting = apps.get_model("content", "SiteSetting")
    setting = SiteSetting.objects.filter(key="site_summary").first()
    if not setting:
        return
    value = setting.value or {}

    contact = value.get("contact")
    if isinstance(contact, dict):
        contact["whatsapp"] = WHATSAPP_NUMBER
        value["contact"] = contact

    dashboard = value.get("dashboard")
    if isinstance(dashboard, dict):
        dashboard["growth"] = GROWTH
        value["dashboard"] = dashboard

    setting.value = value
    setting.save(update_fields=["value"])


class Migration(migrations.Migration):

    dependencies = [("content", "0002_site_summary_whatsapp")]

    operations = [migrations.RunPython(update_site_summary, migrations.RunPython.noop)]
