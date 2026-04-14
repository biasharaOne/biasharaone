from django.forms.models import model_to_dict

def get_snapshot(instance):
    """Returns a dictionary representation of the model instance."""
    return model_to_dict(instance)

def get_changeset(old_snapshot, new_snapshot):
    """
    Compares two model snapshots and returns a dictionary of changes.
    Format: {field_name: [old_value, new_value]}
    """
    changes = {}
    # Combine all keys to ensure we check every field
    all_fields = set(old_snapshot.keys()) | set(new_snapshot.keys())
    
    for field in all_fields:
        old_val = old_snapshot.get(field)
        new_val = new_snapshot.get(field)
        
        if old_val != new_val:
            # Store as strings for JSON serialization consistency
            changes[field] = [
                str(old_val) if old_val is not None else None,
                str(new_val) if new_val is not None else None
            ]
            
    return changes
