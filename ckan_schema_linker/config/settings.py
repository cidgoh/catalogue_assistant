import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Application Configuration"""
    CKAN_URL = os.getenv('CKAN_URL', 'https://ckan.climatesmartagrifood.ca').rstrip('/')
    API_KEY = os.getenv('CKAN_API_KEY')
    
    # Marker strings to identify where auto-generated content starts/ends
    # This prevents the script from overwriting your manual descriptions
    LINK_HEADER = "### 📂 Registered Datasets"
    BACKLINK_SEPARATOR = "---"

    @classmethod
    def validate(cls):
        if not cls.API_KEY:
            raise ValueError("❌ Missing CKAN_API_KEY in .env file")
        if not cls.CKAN_URL:
            raise ValueError("❌ Missing CKAN_URL in .env file")