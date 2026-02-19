#!/usr/bin/env python3
import argparse
import json
import os
import sys

# Add current directory to path so modules work
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings import Config
from core.api_client import CKANClient
from core.processor import DatasetProcessor
from utils.helpers import print_banner

def main():
    print_banner()
    
    parser = argparse.ArgumentParser(description="CKAN Dataset Uploader & Linker")
    
    # Input Options
    parser.add_argument('--manifest', default='datasets.json', help="Path to JSON manifest file (Batch Mode)")
    parser.add_argument('--file', help="Single file path (Single Mode)")
    parser.add_argument('--title', help="Title for the single file")
    parser.add_argument('--desc', default="", help="Description for single file")
    
    # Schema Linking
    parser.add_argument('--schema-id', 
                        help="ID of the Parent Schema to link datasets to (e.g., 'schema-benefit-soil')")

    args = parser.parse_args()

    # Validate Configuration
    try:
        Config.validate()
    except ValueError as e:
        print(f"\n{e}")
        print("Please check your .env file.\n")
        sys.exit(1)

    # Initialize Components
    client = CKANClient()
    processor = DatasetProcessor(client)
    
    # MODE 1: Single File Upload
    if args.file and args.title:
        processor.process_item(args.file, args.title, args.desc, args.schema_id)

    # MODE 2: Batch Upload (from JSON)
    elif os.path.exists(args.manifest):
        print(f"🚀 Running in Batch Mode using {args.manifest}")
        
        if args.schema_id:
            print(f"🔗 Global Schema ID provided: {args.schema_id}")
        
        try:
            with open(args.manifest, 'r') as f:
                items = json.load(f)
                
            print(f"Found {len(items)} datasets to process.")
            
            for item in items:
                # Use schema_id from JSON if exists, otherwise use CLI arg
                item_schema = item.get('schema_id', args.schema_id)
                
                processor.process_item(
                    file_path=item['file'], 
                    title=item['title'], 
                    description=item.get('description', ''), 
                    schema_id=item_schema
                )
        except json.JSONDecodeError:
            print(f"❌ Error: Invalid JSON in {args.manifest}")
        except Exception as e:
            print(f"❌ Error reading manifest: {e}")
            
    else:
        print("❌ Error: Invalid arguments.")
        print("   Usage 1 (Batch):  python upload_datasets.py --manifest datasets.json")
        print("   Usage 2 (Single): python upload_datasets.py --file data.csv --title 'My Data'")
        parser.print_help()

if __name__ == "__main__":
    main()