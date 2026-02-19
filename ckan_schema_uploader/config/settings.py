"""
Configuration management for CKAN Schema Uploader.
Uses environment variables for sensitive data.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)


class Config:
    """Application configuration"""
    
    # CKAN Configuration
    CKAN_URL = os.getenv('CKAN_URL', 'https://ckan.climatesmartagrifood.ca')
    API_KEY = os.getenv('CKAN_API_KEY', '')
    
    # Organization
    ORGANIZATION_NAME = os.getenv('CKAN_ORGANIZATION', 'cidgoh')
    
    # Default schema file
    DEFAULT_SCHEMA_FILE = os.getenv('DEFAULT_SCHEMA_FILE', 'benefit_oca_package.json')
    
    # Visualization settings
    VISUALIZATION_COLORS = {
        'primary': '#2D4059',
        'secondary': '#3B6978',
        'accent': '#84A9AC',
        'background': '#F9F7F7',
        'border': '#C9C9C9',
        'mandatory': '#F26A8D',
        'optional': '#6AD8E7',
        'identifiers': '#FF9A76',
        'geospatial': '#A7D2CB',
        'soil_data': '#C6B4CE',
        'temporal': '#FFD3B6',
        'activity': '#FAD6A5',
        'descriptive': '#B8DEB3',
        'rectangle': '#2D4059',
        'circle_bg': '#FFFFFF',
        'text_primary': '#2D4059',
        'text_secondary': '#6C757D',
        'text_on_dark': '#FFFFFF',
        'text_on_light': '#2D4059',
        'edge_primary': '#84A9AC',
        'edge_secondary': '#C6C6C6',
    }
    
    @classmethod
    def validate(cls):
        """Validate required configuration"""
        errors = []
        
        if not cls.API_KEY:
            errors.append("CKAN_API_KEY is required in .env file")
        
        if not cls.CKAN_URL:
            errors.append("CKAN_URL is required in .env file")
        
        return errors