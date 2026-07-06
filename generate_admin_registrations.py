import os
import django
import sys

# Setup Django environment
sys.path.append('/home/bonheur/biashara_platform/biashara_backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.local')
django.setup()

from django.apps import apps

# We want to process only local apps located in biashara_backend/apps/
APPS_DIR = '/home/bonheur/biashara_platform/biashara_backend/apps'
local_app_configs = [app for app in apps.get_app_configs() if app.path.startswith(APPS_DIR)]

for app_config in local_app_configs:
    app_name = app_config.name.split('.')[-1]
    admin_file_path = os.path.join(app_config.path, 'admin.py')
    
    models = app_config.get_models()
    models_to_add = []
    
    existing_content = ""
    if os.path.exists(admin_file_path):
        with open(admin_file_path, 'r') as f:
            existing_content = f.read()
    else:
        existing_content = "from django.contrib import admin\n"
        with open(admin_file_path, 'w') as f:
            f.write(existing_content)

    for model in models:
        model_name = model.__name__
        # Check if the model is already in the file
        if f"@admin.register({model_name})" not in existing_content and f"admin.site.register({model_name})" not in existing_content:
            models_to_add.append(model_name)

    if not models_to_add:
        continue

    # Figure out how to import models_to_add
    # We can just do: from .models import ModelA, ModelB (if they aren't already imported)
    
    imports_to_add = []
    for model_name in models_to_add:
        if f"import {model_name}" not in existing_content and f"{model_name} " not in existing_content and f"{model_name}\n" not in existing_content and f"{model_name}," not in existing_content:
            imports_to_add.append(model_name)

    with open(admin_file_path, 'a') as f:
        f.write("\n")
        if imports_to_add:
            f.write(f"from .models import {', '.join(imports_to_add)}\n\n")
        
        for model_name in models_to_add:
            f.write(f"@admin.register({model_name})\n")
            f.write(f"class {model_name}Admin(admin.ModelAdmin):\n")
            f.write(f"    pass\n\n")

    print(f"Added explicit registrations for {app_name}: {', '.join(models_to_add)}")
