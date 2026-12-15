from django.db import migrations

WHATSAPP_NUMBER = "+234 702 559 4783"


def add_whatsapp_number(apps, schema_editor):
    SiteSetting = apps.get_model("content", "SiteSetting")
    setting = SiteSetting.objects.filter(key="site_summary").first()
    if not setting:
        return
    value = setting.value or {}
    contact = value.get("contact")
    if not isinstance(contact, dict):
        return
    contact["whatsapp"] = WHATSAPP_NUMBER
    value["contact"] = contact
    setting.value = value
    setting.save(update_fields=["value"])


def remove_whatsapp_number(apps, schema_editor):
    SiteSetting = apps.get_model("content", "SiteSetting")
    setting = SiteSetting.objects.filter(key="site_summary").first()
    if not setting:
        return
    value = setting.value or {}
    contact = value.get("contact")
    if not isinstance(contact, dict):
        return
    contact.pop("whatsapp", None)
    value["contact"] = contact
    setting.value = value
    setting.save(update_fields=["value"])


class Migration(migrations.Migration):
    dependencies = [("content", "0001_initial")]

    operations = [migrations.RunPython(add_whatsapp_number, remove_whatsapp_number)]
