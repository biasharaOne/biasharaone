from django.db import migrations

def bootstrap_plans(apps, schema_editor):
    SubscriptionPlan = apps.get_model("billing", "SubscriptionPlan")
    Tenant = apps.get_model("tenants", "Tenant")
    Subscription = apps.get_model("billing", "Subscription")

    # 1. Create Free Plan
    free_plan, _ = SubscriptionPlan.objects.get_or_create(
        slug="free",
        defaults={
            "name": "Free Plan",
            "price_monthly": 0,
            "max_products": 50,
            "allow_images": False,
            "restricted_capabilities": ["reports.financials.view", "reports.export.view"]
        }
    )

    # 2. Create Pro Plan
    pro_plan, _ = SubscriptionPlan.objects.get_or_create(
        slug="pro",
        defaults={
            "name": "Pro Plan",
            "price_monthly": 49.99,
            "max_products": 0,  # Unlimited
            "allow_images": True,
            "restricted_capabilities": []
        }
    )

    # 3. Assign all existing tenants to Pro Plan
    for tenant in Tenant.objects.all():
        if not hasattr(tenant, "subscription"):
            Subscription.objects.get_or_create(
                tenant=tenant,
                defaults={"plan": pro_plan, "status": "ACTIVE"}
            )

def reverse_bootstrap(apps, schema_editor):
    SubscriptionPlan = apps.get_model("billing", "SubscriptionPlan")
    SubscriptionPlan.objects.filter(slug__in=["free", "pro"]).delete()

class Migration(migrations.Migration):
    dependencies = [
        ("billing", "0001_initial"),
        ("tenants", "0001_initial"),  # Ensure tenants exists
    ]

    operations = [
        migrations.RunPython(bootstrap_plans, reverse_bootstrap),
    ]
