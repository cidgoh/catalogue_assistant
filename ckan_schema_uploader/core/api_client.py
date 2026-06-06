"""
CKAN API client for interacting with the CKAN instance.
"""
import requests
from typing import Dict, List, Optional, Any
from datetime import datetime
from config.settings import Config


class CKANClient:
    """Client for CKAN API operations"""
    
    def __init__(self):
        self.base_url = Config.CKAN_URL
        self.headers = {'Authorization': Config.API_KEY}
    
    def check_api_key_validity(self) -> Any:
        """Check if API key is valid. Returns None if no org access, which allows unowned creation."""
        print("🔐 Checking API key validity...")
        
        try:
            status_response = requests.get(
                f"{self.base_url}/api/3/action/status_show",
                headers=self.headers,
                timeout=10
            )
            if status_response.status_code != 200:
                print("❌ CKAN API is unreachable.")
                return False
        except Exception as e:
            print(f"❌ Cannot connect to CKAN: {e}")
            return False
        
        print("\n📋 Checking available organizations...")
        try:
            orgs_response = requests.post(
                f"{self.base_url}/api/3/action/organization_list_for_user",
                headers=self.headers,
                json={'permission': 'create_dataset'},
                timeout=10
            )
            if orgs_response.status_code == 200:
                orgs_data = orgs_response.json()
                if orgs_data['success'] and orgs_data['result']:
                    return self._process_organizations(orgs_data['result'])
            
            print("ℹ️  No specific organization access found. Creating as unowned dataset.")
            return None
        except Exception as e:
            print(f"⚠ Error checking organizations: {e}")
            return None
    
    def _process_organizations(self, organizations: List[Dict]) -> Any:
        """Process organization list"""
        if organizations:
            print("✅ You have permission to create datasets in:")
            for org in organizations:
                org_name = org.get('name', org.get('id', 'Unknown'))
                org_title = org.get('title', org_name)
                print(f"   - {org_title} ({org_name})")
            
            org_names = [org.get('name') for org in organizations]
            if Config.ORGANIZATION_NAME in org_names:
                print(f"\n✅ You have permission to create in '{Config.ORGANIZATION_NAME}'")
                return True
            else:
                print(f"\n⚠ You DON'T have permission to create in '{Config.ORGANIZATION_NAME}'")
                print("   Using first available organization instead...")
                new_org = organizations[0]['name']
                print(f"   Will use: {new_org}")
                return new_org
        else:
            print("❌ You don't have permission to create datasets in any organization")
            return False
    
    def create_dataset(self, metadata) -> Optional[str]:
        """Create or update a dataset while safely preserving existing resources"""
        dataset_name = metadata.get('name')
        check_url = f"{self.base_url}/api/3/action/package_show?id={dataset_name}"
        
        try:
            # 1. Safely check if the dataset already exists FIRST
            check_res = requests.get(check_url, headers=self.headers, timeout=10)
            
            if check_res.status_code == 200:
                # DATASET EXISTS: We must update it carefully
                existing_pkg = check_res.json()['result']
                
                # ⚠️ THE CRITICAL FIX: CKAN deletes all files if you don't send them back during an update!
                # We must grab the existing files and attach them to our update payload.
                if 'resources' in existing_pkg:
                    metadata['resources'] = existing_pkg['resources']
                    
                metadata['id'] = existing_pkg['id']
                
                update_res = requests.post(
                    f"{self.base_url}/api/3/action/package_update",
                    headers=self.headers, json=metadata, timeout=30
                )
                
                if update_res.status_code == 200:
                    return update_res.json()['result']['id']
                else:
                    print(f"❌ Update failed: {update_res.text}")
                    return None
                    
            else:
                # DATASET DOES NOT EXIST: Create it brand new
                url = f"{self.base_url}/api/3/action/package_create"
                response = requests.post(url, headers=self.headers, json=metadata, timeout=30)
                response_data = response.json()
                
                if response.status_code == 200 and response_data.get('success'):
                    return response_data['result']['id']
                else:
                    print(f"❌ Error creating dataset: {response.text}")
                    return None
                    
        except Exception as e:
            print(f"❌ Request failed: {e}")
            return None

    def upload_resource(self, package_id: str, resource_data: Dict, file_path: str) -> Optional[str]:
        """Upload a resource/file. Updates existing resource if name matches, else creates new."""
        resource_id = None
        
        # 1. Check if a file with this name already exists
        try:
            pkg_req = requests.get(f"{self.base_url}/api/3/action/package_show?id={package_id}", headers=self.headers)
            if pkg_req.status_code == 200:
                resources = pkg_req.json().get('result', {}).get('resources', [])
                for res in resources:
                    if res.get('name') == resource_data['name']:
                        resource_id = res['id']
                        break
        except Exception:
            pass 

        # 2. Decide whether to create or update
        if resource_id:
            print(f"🔄 Updating existing file: {resource_data['name']}...")
            endpoint = "resource_update"
            resource_data['id'] = resource_id  
        else:
            print(f"📎 Uploading new file: {resource_data['name']}...")
            endpoint = "resource_create"

        # 3. Post the file to CKAN
        try:
            with open(file_path, 'rb') as f:
                files = {'upload': f}
                response = requests.post(
                    f"{self.base_url}/api/3/action/{endpoint}",
                    headers=self.headers,
                    data=resource_data,
                    files=files,
                    timeout=30
                )
                
                if response.status_code == 200:
                    res_json = response.json()
                    if res_json.get('success'):
                        print(f"✅ File uploaded successfully.")
                        return res_json['result']['id']
                print(f"⚠ File upload issue: {response.text}")
                return None
        except Exception as e:
            print(f"⚠ File upload error: {e}")
            return None
    
    def create_json_view(self, resource_id: str):
        """Attaches a text/JSON view to a resource."""
        url = f"{self.base_url}/api/3/action/resource_view_create"
        payload = {
            "resource_id": resource_id,
            "title": "Interactive Schema Explorer",
            "view_type": "text_view",
            "description": "Interactive view of the JSON schema"
        }
        try:
            response = requests.post(url, headers=self.headers, json=payload, timeout=10)
            if response.status_code == 200:
                print("🎨 Interactive JSON view created successfully.")
        except Exception:
            pass

    def test_connection(self) -> bool:
        """Test connection to CKAN"""
        try:
            response = requests.post(
                f"{self.base_url}/api/3/action/package_create",
                headers=self.headers,
                json={
                    'name': 'test-conn-' + datetime.now().strftime('%Y%m%d%H%M%S'),
                    'owner_org': Config.ORGANIZATION_NAME
                },
                timeout=10
            )
            return response.status_code in [200, 409]
        except Exception:
            return False
    
    def create_version(self, resource_id: str, version_name: str, notes: str = "") -> bool:
        """Create a version snapshot using ckanext-versions against a specific resource"""
        print(f"\n🏷️  Tagging formal version: {version_name}...")
        
        dataset_id = None
        try:
            res_req = requests.get(f"{self.base_url}/api/3/action/resource_show?id={resource_id}", headers=self.headers)
            if res_req.status_code == 200:
                dataset_id = res_req.json()['result']['package_id']
                pkg_req = requests.get(f"{self.base_url}/api/3/action/package_show?id={dataset_id}", headers=self.headers)
                if pkg_req.status_code == 200:
                    pkg_data = pkg_req.json()['result']
                    requests.post(f"{self.base_url}/api/3/action/package_update", headers=self.headers, json=pkg_data)
        except Exception as e:
            print(f"⚠ Minor warning during snapshot flush: {e}")
        
        url = f"{self.base_url}/api/3/action/resource_version_create"
        payload = {
            "resource_id": resource_id,
            "name": version_name,
            "notes": notes or f"Official Release: {version_name}"
        }
        if dataset_id:
            payload["dataset_id"] = dataset_id
            payload["package_id"] = dataset_id
            
        try:
            response = requests.post(url, headers=self.headers, json=payload, timeout=30)
            if response.status_code == 200 and response.json().get('success'):
                print(f"✅ Version '{version_name}' successfully frozen in time!")
                return True
            else:
                print(f"❌ Failed to tag version: {response.text}")
                return False
        except Exception as e:
            print(f"❌ Version request failed: {e}")
            return False
    
    def squash_drafts(self, resource_id: str):
        """Finds and deletes all temporary draft commits for a resource."""
        print(f"\n🧹 Squashing draft history for resource...")
        try:
            # 1. Fetch all versions
            res = requests.get(f"{self.base_url}/api/3/action/resource_version_list?resource_id={resource_id}", headers=self.headers)
            if res.status_code == 200:
                versions = res.json().get('result', [])
                
                # 2. Filter for our Git-like draft commits
                drafts = [v for v in versions if v['name'].startswith('draft-')]
                
                if not drafts:
                    print("   No draft commits found to squash.")
                    return
                
                # 3. Delete them one by one
                for draft in drafts:
                    payload = {"id": draft['id']}
                    del_res = requests.post(f"{self.base_url}/api/3/action/resource_version_delete", headers=self.headers, json=payload)
                    if del_res.status_code == 200:
                        print(f"   🗑️ Squashed commit: {draft['name'].replace('draft-', '')}")
                    else:
                        print(f"   ⚠ Could not delete {draft['name']}. Your CKAN plugin may not support version deletion.")
        except Exception as e:
            print(f"   ⚠ Error during squash: {e}")