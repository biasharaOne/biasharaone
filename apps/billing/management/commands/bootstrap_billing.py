from django.core.management.base import BaseCommand

from apps.billing.models.subscription import SubscriptionPlan


class Command(BaseCommand):
    help = "Seed the database with default subscription plans."

    def handle(self, *args, **options):
        plans = [
            {
                "name": "Free",
                "slug": "free",
                "description": "Basic features for small shops.",
                "price_monthly": 0.00,
                "max_products": 50,
                "max_staff": 2,
                "allow_images": False,
                "max_storage_mb": 100,
                "restricted_capabilities": ["reports.view", "inventory.advanced"],
            },
            {
                "name": "Pro",
                "slug": "pro",
                "description": "Advanced features for growing businesses.",
                "price_monthly": 29.99,
                "max_products": 500,
                "max_staff": 10,
                "allow_images": True,
                "max_storage_mb": 5120,
                "restricted_capabilities": [],
            },
            {
                "name": "Enterprise",
                "slug": "enterprise",
                "description": "Unlimited performance for large scale operations.",
                "price_monthly": 99.99,
                "max_products": 0,
                "max_staff": 0,
                "allow_images": True,
                "max_storage_mb": 0,
                "restricted_capabilities": [],
            },
        ]

        for plan_data in plans:
            plan, created = SubscriptionPlan.objects.update_or_create(
                slug=plan_data["slug"],
                defaults=plan_data,
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created plan: {plan.name}"))
            else:
                self.stdout.write(self.style.SUCCESS(f"Updated plan: {plan.name}"))

        self.stdout.write(self.style.SUCCESS("Billing bootstrap complete."))
