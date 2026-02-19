"""
CKAN API client for interacting with the CKAN instance.
"""
import requests
from typing import Dict, List, Optional, Any
from datetime import datetime  # Add this import
from config.settings import Config


class CKANClient:
    """Client for CKAN API operations"""
    
    def __init__(self):
        self.base_url = Config.CKAN_URL
        self.headers = {'Authorization': Config.API_KEY}
    
    def check_api_key_validity(self) -> Any:
        """Check if API key is valid and has proper permissions"""
        print("🔐 Checking API key validity...")
        
        # Test 1: Simple status check
        try:
            status_response = requests.get(
                f"{self.base_url}/api/3/action/status_show",
                headers=self.headers,
                timeout=10
            )
            
            if status_response.status_code == 200:
                print("✅ CKAN API is accessible")
            else:
                print(f"⚠ CKAN API status: {status_response.status_code}")
        except Exception as e:
            print(f"❌ Cannot connect to CKAN: {e}")
            return False
        
        # Test 2: Check available organizations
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
                if orgs_data['success']:
                    organizations = orgs_data['result']
                    return self._process_organizations(organizations)
                else:
                    print(f"❌ API error: {orgs_data.get('error', 'Unknown')}")
                    return False
            else:
                print(f"❌ HTTP error: {orgs_response.status_code}")
                print(f"   Trying fallback method...")
                return self._check_organization_access_fallback()
                
        except Exception as e:
            print(f"⚠ Error checking organizations: {e}")
            return self._check_organization_access_fallback()
    
    def _process_organizations(self, organizations: List[Dict]) -> Any:
        """Process organization list"""
        if organizations:
            print("✅ You have permission to create datasets in:")
            for org in organizations:
                org_name = org.get('name', org.get('id', 'Unknown'))
                org_title = org.get('title', org_name)
                print(f"   - {org_title} ({org_name})")
            
            # Check if target org is in the list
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
    
    def _check_organization_access_fallback(self) -> Any:
        """Fallback method to check organization access"""
        try:
            # Try organization_show for the target org
            org_response = requests.get(
                f"{self.base_url}/api/3/action/organization_show",
                headers=self.headers,
                params={'id': Config.ORGANIZATION_NAME},
                timeout=10
            )
            
            if org_response.status_code == 200:
                print(f"✅ Organization '{Config.ORGANIZATION_NAME}' exists")
                return True
            else:
                print(f"⚠ Organization '{Config.ORGANIZATION_NAME}' not found or no access")
                
                # Try to list all public organizations
                public_orgs_response = requests.get(
                    f"{self.base_url}/api/3/action/organization_list",
                    headers=self.headers,
                    params={'all_fields': False},
                    timeout=10
                )
                
                if public_orgs_response.status_code == 200:
                    orgs = public_orgs_response.json()['result']
                    if orgs:
                        print(f"   Public organizations: {', '.join(orgs[:3])}")
                        if len(orgs) > 0:
                            return orgs[0]
                return False
                
        except Exception as e:
            print(f"⚠ Fallback check error: {e}")
            return False
    
    def create_dataset(self, dataset_data: Dict) -> Optional[str]:
        """Create a new dataset in CKAN"""
        try:
            response = requests.post(
                f"{self.base_url}/api/3/action/package_create",
                headers=self.headers,
                json=dataset_data,
                timeout=30
            )
            
            response_data = response.json()
            
            if response.status_code == 200 and response_data.get('success'):
                return response_data['result']['id']
            elif response.status_code == 409:  # Conflict - dataset already exists
                print(f"⚠ Dataset already exists, updating instead...")
                return self._update_dataset(dataset_data)
            else:
                print(f"❌ Error creating dataset: {response.status_code}")
                print(f"   Response: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Request failed: {e}")
            return None
    
    def _update_dataset(self, dataset_data: Dict) -> Optional[str]:
        """Update an existing dataset"""
        dataset_data['id'] = dataset_data['name']
        try:
            update_response = requests.post(
                f"{self.base_url}/api/3/action/package_update",
                headers=self.headers,
                json=dataset_data,
                timeout=30
            )
            
            if update_response.status_code == 200:
                return dataset_data['name']
            else:
                print(f"❌ Update failed: {update_response.text}")
                return None
        except Exception as e:
            print(f"❌ Update request failed: {e}")
            return None
    
    def upload_resource(self, package_id: str, resource_data: Dict, file_path: str) -> bool:
        """Upload a resource/file to a dataset"""
        try:
            with open(file_path, 'rb') as f:
                files = {'upload': f}
                response = requests.post(
                    f"{self.base_url}/api/3/action/resource_create",
                    headers=self.headers,
                    data=resource_data,
                    files=files,
                    timeout=30
                )
                
                if response.status_code == 200:
                    print(f"✅ File uploaded successfully: {resource_data['name']}")
                    return True
                else:
                    print(f"⚠ File upload issue: {response.text}")
                    return False
                    
        except Exception as e:
            print(f"⚠ File upload error: {e}")
            return False
    
    def test_connection(self) -> bool:
        """Test connection to CKAN"""
        try:
            response = requests.post(
                f"{self.base_url}/api/3/action/package_create",
                headers=self.headers,
                json={
                    'name': 'test-connection-' + datetime.now().strftime('%Y%m%d%H%M%S'),
                    'title': 'Test Connection',
                    'owner_org': Config.ORGANIZATION_NAME
                },
                timeout=10
            )
            return response.status_code in [200, 409]  # 409 means exists, but API works
        except Exception:
            return False