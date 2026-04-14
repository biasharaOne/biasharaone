import os
import django
from django.core.cache import cache

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")
django.setup()

from apps.core.cache import BoutikaCacheService

def test_cache_logic():
    tenant_id = "test-tenant-123"
    
    print(f"Testing cache for tenant: {tenant_id}")
    
    # Set a dummy cache key simulating our pattern
    key = f"tenant:{tenant_id}:api:test-path"
    cache.set(key, "cached-data", 60)
    
    print(f"Key set: {key}")
    print(f"Value before invalidation: {cache.get(key)}")
    
    # Test invalidation
    print("Invalidating tenant cache...")
    BoutikaCacheService.clear_tenant_cache(tenant_id, "api")
    
    val = cache.get(key)
    print(f"Value after invalidation: {val}")
    
    if val is None:
        print("SUCCESS: Cache invalidated correctly.")
    else:
        print("FAILURE: Cache still exists.")

if __name__ == "__main__":
    test_cache_logic()
