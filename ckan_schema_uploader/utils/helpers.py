"""
Helper functions for the application.
"""
import sys
import os
from datetime import datetime
from typing import Optional


def print_banner():
    """Print application banner"""
    print("=" * 70)
    print("CKAN SCHEMA UPLOADER - MODULAR VERSION")
    print("=" * 70)


def validate_file(file_path: str) -> bool:
    """Validate that a file exists and is readable"""
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        return False
    
    if not os.access(file_path, os.R_OK):
        print(f"❌ File not readable: {file_path}")
        return False
    
    return True


def get_schema_file(args) -> Optional[str]:
    """Get schema file from arguments or use default"""
    if len(args) > 1 and not args[1].startswith('--'):
        # First argument is the schema file
        schema_file = args[1]
        if validate_file(schema_file):
            return schema_file
        else:
            return None
    
    # Check for --schema-file argument
    for i, arg in enumerate(args):
        if arg == '--schema-file' and i + 1 < len(args):
            schema_file = args[i + 1]
            if validate_file(schema_file):
                return schema_file
            else:
                return None
    
    # Use default
    from config.settings import Config
    default_file = Config.DEFAULT_SCHEMA_FILE
    if validate_file(default_file):
        print(f"📖 Using default schema file: {default_file}")
        return default_file
    else:
        print(f"❌ Default schema file not found: {default_file}")
        return None


def parse_arguments(args):
    """Parse command line arguments"""
    arguments = {
        'schema_file': None,
        'test': False,
        'help': False,
        'no_visualization': False,
        'organization': None,
        'version': None  # ADDED VERSION KEY
    }
    
    # Parse arguments
    i = 1
    while i < len(args):
        arg = args[i]
        
        if arg == '--test':
            arguments['test'] = True
        elif arg == '--help':
            arguments['help'] = True
        elif arg == '--no-vis':
            arguments['no_visualization'] = True
        elif arg == '--schema-file' and i + 1 < len(args):
            arguments['schema_file'] = args[i + 1]
            i += 1
        elif arg == '--org' and i + 1 < len(args):
            arguments['organization'] = args[i + 1]
            i += 1
        elif arg == '--version' and i + 1 < len(args):  # ADDED VERSION FLAG CHECK
            arguments['version'] = args[i + 1]
            i += 1
        elif not arg.startswith('--') and arguments['schema_file'] is None:
            # Assume it's the schema file if it's the first non-option argument
            arguments['schema_file'] = arg
        
        i += 1
    
    return arguments


def print_help():
    """Print help message"""
    help_text = """
    CKAN Schema Uploader - Modular Version
    
    Usage:
      python upload_schema.py [schema_file.json] [options]
      python upload_schema.py --schema-file path/to/schema.json
      python upload_schema.py --schema-file path/to/schema.json --version v1.0.0
      python upload_schema.py --test
      python upload_schema.py --help
    
    Arguments:
      schema_file.json          Path to OCA schema JSON file (optional, uses default)
    
    Options:
      --schema-file FILE       Specify schema file path
      --org ORGANIZATION       Override organization from config
      --version VERSION        Tag a formal release version (e.g., v1.0.0)
      --no-vis                 Skip visualization generation
      --test                   Run connection test only
      --help                   Show this help message
    
    Configuration:
      Create a .env file with the following variables:
        CKAN_URL=https://your-ckan-instance.ca
        CKAN_API_KEY=your_api_key_here
        CKAN_ORGANIZATION=your-org-name
        DEFAULT_SCHEMA_FILE=path/to/default/schema.json
    """
    print(help_text)