#!/usr/bin/env python3

import argparse
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings import Config
from core.api_client import CKANClient
from core.linker import SchemaLinker
from utils.helpers import print_banner

def main():
    print_banner()
    
    parser = argparse.ArgumentParser(description="CKAN Schema Linker")
    parser.add_argument('--schema-id', required=True, 
                        help="The ID of the Schema (Dataset) to update (e.g., schema-benefit-soil)")
    
    args = parser.parse_args()

    # Validate Config
    try:
        Config.validate()
    except ValueError as e:
        print(f"\n{e}\n")
        sys.exit(1)

    # Initialize
    client = CKANClient()
    linker = SchemaLinker(client)

    # Run Updates
    print(f"🎯 Target Schema: {args.schema_id}")
    
    # 1. Update the Schema Page (The List)
    linker.update_schema_listing(args.schema_id)
    
    # 2. Update the Datasets (The Backlinks)
    linker.update_dataset_backlinks(args.schema_id)
    
    print("\n✨ UI UPDATE COMPLETE! Refresh your browser to see changes.")

if __name__ == "__main__":
    main()