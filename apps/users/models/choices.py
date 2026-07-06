from django.db import models
from django.utils.translation import gettext_lazy as _


class UserRole(models.TextChoices):
    OWNER = "owner", _("Owner")
    ADMIN = "admin", _("Admin")
    STAFF_MANAGER = "staff_manager", _("Manager")
    STAFF_CASHIER = "staff_cashier", _("Cashier")
    CUSTOMER = "customer", _("Customer")
