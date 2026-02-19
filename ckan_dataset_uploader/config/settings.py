import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    """Application configuration"""
    
    # CKAN Settings
    CKAN_URL = os.getenv('CKAN_URL', 'https://ckan.climatesmartagrifood.ca').rstrip('/')
    API_KEY = os.getenv('CKAN_API_KEY')
    ORGANIZATION = os.getenv('CKAN_ORGANIZATION', 'cidgoh')

    @classmethod
    def validate(cls):
        """Validate critical configuration"""
        if not cls.API_KEY:
            raise ValueError("❌ Missing CKAN_API_KEY in .env file")
        
        if not cls.CKAN_URL:
            raise ValueError("❌ Missing CKAN_URL in .env file")