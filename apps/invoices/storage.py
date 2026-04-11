from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
import os

class InvoiceStorageService:
    """
    Pluggable storage service for invoice files.
    Defaults to the project's default storage (Cloudinary or FileSystem).
    """
    @staticmethod
    def save_file(filename: str, content: bytes) -> str:
        """
        Saves the file to storage and returns the URL.
        """
        file_name = f"invoices/{filename}"
        path = default_storage.save(file_name, ContentFile(content))
        
        # Return the public URL
        return default_storage.url(path)

    @staticmethod
    def delete_file(path: str):
        """
        Removes the file from storage.
        """
        if default_storage.exists(path):
            default_storage.delete(path)
