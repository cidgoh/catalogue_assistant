#!/usr/bin/env python3
"""
Main CLI entry point for CKAN Schema Uploader.
"""
import sys
import os
import argparse
import uuid
from datetime import datetime
import base64
import tempfile

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings import Config
from core.api_client import CKANClient
from core.schema_processor import SchemaProcessor
from visualization.tree_diagram import TreeDiagramGenerator
from utils.helpers import (
    print_banner, print_help,
    get_schema_file, validate_file
)

def main():
    """Main function"""
    print_banner()
    
    # Use standard argparse to easily handle optional flags like --version
    parser = argparse.ArgumentParser(description="Upload an OCA schema to the CKAN Catalogue.")
    parser.add_argument("schema_file", nargs="?", help="Path to the OCA schema JSON file")
    parser.add_argument("--version", type=str, default=None, help="Formal version tag (e.g., v1.0.0). If omitted, saved as a working draft.")
    parser.add_argument("--organization", type=str, default=None, help="Override default organization")
    parser.add_argument("--no-visualization", action="store_true", help="Skip tree diagram generation")
    parser.add_argument("--test", action="store_true", help="Run connection test")

    args = parser.parse_args()
    
    # Validate configuration
    config_errors = Config.validate()
    if config_errors:
        print("❌ Configuration errors:")
        for error in config_errors:
            print(f"   - {error}")
        print("\nPlease check your .env file")
        return
    
    # Initialize clients
    ckan_client = CKANClient()
    
    if args.test:
        # Run connection test
        print("🧪 Running connection test...")
        if ckan_client.test_connection():
            print("✅ Connection test successful!")
        else:
            print("❌ Connection test failed!")
        return
    
    # Get schema file
    if args.schema_file:
        schema_file = args.schema_file
        if not validate_file(schema_file):
            return
    else:
        # Try to get from default or command line
        schema_file = get_schema_file(sys.argv)
        if not schema_file:
            print("❌ No schema file specified or found")
            parser.print_help()
            return
    
    # Check organization override
    organization = args.organization or Config.ORGANIZATION_NAME
    
    # Upload schema
    upload_schema_with_tree(
        schema_file=schema_file,
        organization=organization,
        ckan_client=ckan_client,
        create_visualization=not args.no_visualization,
        version=args.version  # Pass the optionally parsed version argument
    )


def upload_schema_with_tree(schema_file: str, organization: str, 
                           ckan_client: CKANClient, create_visualization: bool = True,
                           version: str = None):
    """Main upload function with optional tree diagram"""
    
    print(f"\n📖 Processing schema: {schema_file}")
    
    # Initialize processor
    processor = SchemaProcessor(schema_file)
    if not processor.schema_data:
        return
    
    # Extract info
    schema_info = processor.extract_schema_info()
    print(f"✅ Schema: {schema_info['schema_name']}")
    print(f"   Attributes: {schema_info['total_attributes']}")
    print(f"   Mandatory: {schema_info['mandatory']}")
    print(f"   Optional: {schema_info['optional']}")
    
    # Check API key and organization
    print("\n🔐 Verifying CKAN access...")
    org_check_result = ckan_client.check_api_key_validity()
    
    if org_check_result is False:
        print("\n❌ Cannot proceed - no organization access")
        return
    
    # Determine organization to use
    if org_check_result is True:
        selected_org = organization
    elif org_check_result is None:
        selected_org = None # This will result in an unowned dataset
    else:
        selected_org = org_check_result
    
    # Create dataset data
    print("\n📝 Preparing dataset...")
    dataset_data = processor.create_dataset_data(selected_org)
    
    print(f"   Dataset name: {dataset_data['name']}")
    print(f"   Organization: {selected_org}")
    
    # Create dataset
    print("\n🚀 Creating dataset in CKAN...")
    dataset_id = ckan_client.create_dataset(dataset_data)
    
    if not dataset_id:
        return
    
    print(f"✅ Dataset created successfully!")
    print(f"   ID: {dataset_id}")
    print(f"   URL: {Config.CKAN_URL}/dataset/{dataset_id}")
    
    # Upload schema file
    print("\n📎 Uploading schema file...")
    resource_data = {
        'package_id': dataset_id,
        'name': f"{schema_info['schema_name']}.json",
        'description': 'Complete OCA schema file',
        'format': 'JSON',
        'mimetype': 'application/json'
    }
    
    schema_resource_id = ckan_client.upload_resource(dataset_id, resource_data, schema_file)
    
    if schema_resource_id:
        ckan_client.create_json_view(schema_resource_id)
        
    # Create and upload visualization
    if create_visualization:
        print("\n🎨 Creating perfect tree diagram...")
        generator = TreeDiagramGenerator()
        
        result = generator.create_tree_diagram(processor.schema_data)
        
        if len(result) == 5:
            image_base64, attr_summary, total_attrs, mandatory, optional = result
        elif len(result) == 3:
            image_base64, attr_summary, stats = result
            if isinstance(stats, dict):
                total_attrs = stats.get('total_attributes', 0)
                mandatory = stats.get('mandatory', 0)
                optional = stats.get('optional', 0)
            else:
                total_attrs = mandatory = optional = 0
        else:
            print("⚠ Unexpected return value from tree diagram generator")
            image_base64 = None
        
        if image_base64:
            print("✅ Perfect tree diagram created")
            print(f"   Total attributes: {total_attrs}")
            print(f"   Mandatory: {mandatory}, Optional: {optional}")
            
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                tmp.write(base64.b64decode(image_base64))
                tmp_path = tmp.name
            
            print("📤 Uploading tree diagram...")
            viz_data = {
                'package_id': dataset_id,
                'name': 'schema_tree_diagram.png',
                'description': 'Perfect tree visualization of OCA schema',
                'format': 'PNG'
            }
            
            if ckan_client.upload_resource(dataset_id, viz_data, tmp_path):
                print("✅ Tree diagram uploaded successfully")
            
            os.unlink(tmp_path)
        else:
            print("⚠ Tree diagram creation failed or returned empty")

    # ==========================================
    # Trigger version tagging if requested
    # ==========================================
    if version and schema_resource_id:
        # IT IS A FORMAL RELEASE
        print(f"\n📦 Formal Release ({version}) triggered!")
        
        # Squash the draft commits first
        # ckan_client.squash_drafts(schema_resource_id)
        
        # Create the formal tag
        ckan_client.create_version(
            resource_id=schema_resource_id, 
            version_name=version, 
            notes=f"Official Release: {version}"
        )
        
    elif not version and schema_resource_id:
        # IT IS A DRAFT (Generate Git-like commit hash)
        commit_hash = uuid.uuid4().hex[:7]
        draft_name = f"draft-{commit_hash}"
        
        print(f"\n📝 Saving working draft...")
        ckan_client.create_version(
            resource_id=schema_resource_id,
            version_name=draft_name,
            notes="Working Draft Commit"
        )
        print(f"   Commit hash generated: {commit_hash}")
        print("   (To squash these commits into a formal release later, run with --version vX.X.X)")
        
    else:
        print("\n⚠ Could not tag version because the schema upload did not return a valid resource ID.")
    
    print(f"\n🎉 UPLOAD COMPLETE!")
    print(f"   View your schema at: {Config.CKAN_URL}/dataset/{dataset_id}")
    print("=" * 70)


if __name__ == "__main__":
    # Check dependencies
    try:
        import matplotlib
        import networkx as nx
        from dotenv import load_dotenv
        print("✅ Dependencies available")
    except ImportError as e:
        print(f"⚠ Missing dependency: {e}")
        print("   Install with: pip install matplotlib networkx python-dotenv")
        sys.exit(1)
    
    main()