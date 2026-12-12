from apps.users.models.choices import UserRole

# Capability names follow the pattern 'app.action'
# Use '*' for universal access

ROLE_CAPABILITIES = {
    UserRole.TENANT_OWNER: [
        "*",
    ],
    UserRole.ADMIN: [
        "users.view",
        "users.manage",
        "tenants.view",
        "tenants.manage",
        "products.view",
        "products.manage",
        "inventory.view",
        "inventory.manage",
        "reports.view",
        "reports.summary.view",
        "reports.inventory.view",
        "reports.financials.view",
        "reports.export.view",
        "devices.view",
        "devices.manage",
        "sales.view",
        "sales.create",
        "sales.checkout",
    ],
    UserRole.STAFF_MANAGER: [
        "users.view",
        "products.view",
        "products.manage",
        "inventory.view",
        "inventory.manage",
        "sales.create",
        "sales.checkout",
        "sales.view",
        "customers.view",
        "customers.manage",
        "reports.view",
        "reports.summary.view",
        "reports.inventory.view",
        "devices.view",
        "devices.manage",
    ],
    UserRole.STAFF_CASHIER: [
        "users.view",
        "products.view",
        "inventory.view",
        "sales.create",
        "sales.checkout",
        "sales.view",
        "customers.view",
        "customers.manage",
    ],
    UserRole.CUSTOMER: [
        "products.view",
        "orders.create",
        "orders.view",
    ],
}


def get_capabilities_for_role(role):
    """Returns the list of capabilities assigned to a specific role."""
    return ROLE_CAPABILITIES.get(role, [])


def check_capability(role, capability):
    """
    Check if a role has a specific capability.
    Supports universal access via '*'
    """
    capabilities = get_capabilities_for_role(role)
    if "*" in capabilities:
        return True
    return capability in capabilities
