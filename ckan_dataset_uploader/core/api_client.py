import requests
import os
import json
from config.settings import Config

class CKANClient:
    """Client for interacting with CKAN API"""
    
    def __init__(self):
        self.headers = {'Authorization': Config.API_KEY}
        self.base_url = Config.CKAN_URL

    def create_dataset(self, metadata):
        """Creates a new dataset (package)"""
        url = f"{self.base_url}/api/3/action/package_create"
        
        try:
            response = requests.post(url, headers=self.headers, json=metadata)
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    print(f"   ✅ Dataset created: {result['result']['name']}")
                    return result['result']['id']
            elif response.status_code == 409:
                print(f"   ⚠ Dataset already exists. Skipping creation.")
                # Optional: Logic to update existing dataset could go here
                return None
            else:
                print(f"   ❌ API Error ({response.status_code}): {response.text}")
                return None
                
        except Exception as e:
            print(f"   ❌ Connection Error: {e}")
            return None

    def upload_resource(self, package_id, file_path):
        """Uploads a file resource to a dataset"""
        url = f"{self.base_url}/api/3/action/resource_create"
        file_name = os.path.basename(file_path)
        
        if not os.path.exists(file_path):
            print(f"   ❌ File not found: {file_path}")
            return False
            
        try:
            with open(file_path, 'rb') as f:
                # Determine format based on extension
                file_ext = file_name.split('.')[-1].upper()
                
                data = {
                    'package_id': package_id,
                    'name': file_name,
                    'format': file_ext
                }
                files = {'upload': f}
                
                response = requests.post(url, headers=self.headers, data=data, files=files)
                
                if response.status_code == 200:
                    print(f"   📎 Resource uploaded: {file_name}")
                    return True
                else:
                    print(f"   ❌ Upload failed: {response.text}")
                    return False
        except Exception as e:
            print(f"   ❌ Upload Error: {e}")
            return False

    def create_relationship(self, subject_id, object_id, type="links_to", comment=""):
        """Creates a relationship between two datasets"""
        url = f"{self.base_url}/api/3/action/package_relationship_create"
        
        data = {
            'subject': subject_id,
            'object': object_id,
            'type': type,
            'comment': comment
        }
        
        try:
            response = requests.post(url, headers=self.headers, json=data)
            
            if response.status_code == 200:
                print(f"   🔗 Relationship created: Linked to {object_id}")
                return True
            else:
                # 409 often means relationship already exists
                if response.status_code == 409:
                    print(f"   ℹ️  Relationship already exists")
                else:
                    print(f"   ⚠ Relationship Warning: {response.text}")
                return False
        except Exception as e:
            print(f"   ❌ Relationship Error: {e}")
            return False