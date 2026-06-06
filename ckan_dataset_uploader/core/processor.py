import json
from datetime import datetime
from config.settings import Config

class DatasetProcessor:
    """Orchestrates the dataset creation process"""
    
    def __init__(self, client):
        self.client = client

    def process_item(self, file_path, title, description, schema_id=None, version="1.0.0"):
        """
        Process a single dataset: Create -> Upload -> Link
        """
        print(f"\n📦 Processing: {title}")
        
        # 1. Generate Unique Name (slug)
        # Convert "My Title" to "dataset-my-title-1234"
        clean_title = title.lower().replace(' ', '-').replace('_', '-')
        clean_title = ''.join(c for c in clean_title if c.isalnum() or c == '-')
        timestamp = datetime.now().strftime('%M%S')
        dataset_name = f"dataset-{clean_title[:30]}-{timestamp}"

        # 2. Prepare Metadata
        # Notice: 'owner_org' is completely absent from this base dictionary
        metadata = {
            'name': dataset_name,
            'type': 'csdcc_data',             # Explicitly declare the new dataset type
            'title': title,
            'notes': description,
            'dataset_version': version,       # Mandatory version field
            'extras': [
                {'key': 'link_type', 'value': 'derived_data'},
                {'key': 'upload_tool', 'value': 'ckan_dataset_uploader'}
            ]
        }
        
        # THE BULLETPROOF FIX: Check for empty values AND the literal string "None"
        org = getattr(Config, 'ORGANIZATION', None)
        if org and str(org).strip().lower() != 'none':
            metadata['owner_org'] = str(org).strip()
        
        # Map schema ID to the custom field (not an extra)
        if schema_id:
            metadata['conforms_to_schema'] = schema_id
            
        # Debug Output: Verify the payload before sending
        print("\n--- DEBUG: OUTGOING PAYLOAD ---")
        print(json.dumps(metadata, indent=2))
        print("-------------------------------\n")

        # 3. Create Dataset
        dataset_id = self.client.create_dataset(metadata)
        
        if not dataset_id:
            print("   ⛔ Stopping process for this item.")
            return

        # 4. Upload File
        self.client.upload_resource(dataset_id, file_path)

        # 5. Link to Schema (Optional)
        if schema_id:
            self.client.create_relationship(
                subject_id=dataset_id,
                object_id=schema_id,
                type="links_to",
                comment="Dataset implements this LinkML/OCA Schema"
            )
        else:
            print("   ℹ️  Skipping schema linking (no Schema ID provided)")