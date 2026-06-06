#!/usr/bin/env python3
"""
CKAN Schema Puller - Download specific versions, commits, or UUIDs.
"""
import sys
import os
import argparse
import requests

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config.settings import Config

def main():
    print("======================================================================")
    print("CKAN SCHEMA PULLER")
    print("======================================================================")

    parser = argparse.ArgumentParser(description="Pull a specific schema snapshot from CKAN.")
    parser.add_argument("dataset_id", help="The name or ID of the dataset (e.g., schema-soil-core-analysis-schema)")
    parser.add_argument("resource_name", help="The exact name of the file (e.g., 'Soil Core Analysis Schema.json')")
    parser.add_argument("--version", type=str, help="The formal version to pull (e.g., v1.0.4)")
    parser.add_argument("--commit", type=str, help="The draft commit hash to pull (e.g., 212b6f9)")
    parser.add_argument("--uuid", type=str, help="The exact 36-character UUID of the snapshot")
    
    args = parser.parse_args()

    # Require at least one targeting method
    if not args.version and not args.commit and not args.uuid:
        print("❌ Please specify --version, --commit, or --uuid to target a file.")
        return

    headers = {'Authorization': Config.API_KEY}
    base_url = Config.CKAN_URL

    # 1. Find the parent Resource ID
    print(f"\n🔍 Searching for dataset: {args.dataset_id}...")
    try:
        pkg_res = requests.get(f"{base_url}/api/3/action/package_show?id={args.dataset_id}", headers=headers)
        if pkg_res.status_code != 200:
            print(f"❌ Dataset not found.")
            return
            
        resources = pkg_res.json()['result'].get('resources', [])
        resource_id = None
        for res in resources:
            if res['name'] == args.resource_name:
                resource_id = res['id']
                break
                
        if not resource_id:
            print(f"❌ File '{args.resource_name}' not found in this dataset.")
            return
            
    except Exception as e:
        print(f"❌ API Error: {e}")
        return

    # 2. Verify and Map the Target (Version, Commit, or UUID)
    print(f"🔍 Verifying target snapshot in the history log...")
    target_version_id = None
    save_name_prefix = "snapshot"
    
    try:
        ver_res = requests.get(f"{base_url}/api/3/action/resource_version_list?resource_id={resource_id}", headers=headers)
        versions = ver_res.json().get('result', [])
        
        if args.uuid:
            # Absolute precision: Target by exact UUID
            for v in versions:
                if v['id'] == args.uuid:
                    target_version_id = v['id']
                    save_name_prefix = v['name']  # Grab the real name for the file save
                    break
        else:
            # Target by semantic name or git-hash
            target_name = f"draft-{args.commit}" if args.commit else args.version
            for v in versions:
                if v['name'] == target_name:
                    target_version_id = v['id']
                    save_name_prefix = v['name']
                    break
                
        if not target_version_id:
            print(f"❌ Could not find the requested record in the CKAN history log.")
            return
            
    except Exception as e:
        print(f"❌ API Error: {e}")
        return

    # 3. Download the specific historical file using the UUID
    download_url = f"{base_url}/dataset/{args.dataset_id}/resource/{resource_id}/download?resource_version_id={target_version_id}"
    
    # Clean up the prefix so the file looks nice (e.g., pulled_v1.0.4_schema.json)
    safe_prefix = save_name_prefix.replace('draft-', 'commit-')
    save_path = f"pulled_{safe_prefix}_{args.resource_name}"
    
    print(f"📥 Pulling exact UUID ({target_version_id})...")
    try:
        file_res = requests.get(download_url, headers=headers)
        if file_res.status_code == 200:
            with open(save_path, 'wb') as f:
                f.write(file_res.content)
            print(f"✅ Successfully saved to: {save_path}")
        else:
            print(f"❌ Failed to download file. Server responded with {file_res.status_code}")
    except Exception as e:
        print(f"❌ Download Error: {e}")
        
    print("======================================================================")

if __name__ == "__main__":
    main()