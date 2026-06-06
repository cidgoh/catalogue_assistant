import requests
from config.settings import Config

class CKANClient:
    """Handles interactions with CKAN API"""
    
    def __init__(self):
        self.headers = {'Authorization': Config.API_KEY}
        self.base_url = Config.CKAN_URL

    def search_linked_datasets(self, schema_id):
        """Finds all datasets linked to a specific schema ID"""
        url = f"{self.base_url}/api/3/action/package_search"
        params = {
            'q': f'conforms_to_schema:{schema_id}',  
            'rows': 1000  # Ensure we get all linked datasets
        }
        
        try:
            res = requests.get(url, headers=self.headers, params=params)
            if res.status_code == 200:
                return res.json()['result']['results']
            print(f"❌ Search failed: {res.text}")
            return []
        except Exception as e:
            print(f"❌ Connection error during search: {e}")
            return []

    def get_package(self, package_id):
        """Get current metadata for a package"""
        url = f"{self.base_url}/api/3/action/package_show"
        try:
            res = requests.get(url, headers=self.headers, params={'id': package_id})
            if res.status_code == 200:
                return res.json()['result']
            print(f"⚠ Could not find package: {package_id}")
            return None
        except Exception as e:
            print(f"❌ Error fetching package {package_id}: {e}")
            return None

    def patch_package_notes(self, package_id, notes):
        """Updates ONLY the notes (description) of a package"""
        url = f"{self.base_url}/api/3/action/package_patch"
        data = {'id': package_id, 'notes': notes}
        
        try:
            res = requests.post(url, headers=self.headers, json=data)
            if res.status_code == 200:
                print(f"   ✅ Updated description for: {package_id}")
                return True
            print(f"   ❌ Update failed for {package_id}: {res.text}")
            return False
        except Exception as e:
            print(f"   ❌ Patch error: {e}")
            return False