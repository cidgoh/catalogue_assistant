from datetime import datetime
from config.settings import Config

class DatasetProcessor:
    """Orchestrates the dataset creation process"""
    
    def __init__(self, client):
        self.client = client

    def process_item(self, file_path, title, description, schema_id=None):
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
        metadata = {
            'name': dataset_name,
            'title': title,
            'notes': description,
            'owner_org': Config.ORGANIZATION,
            'extras': [
                {'key': 'link_type', 'value': 'derived_data'},
                {'key': 'upload_tool', 'value': 'ckan_dataset_uploader'}
            ]
        }
        
        # Add schema reference to metadata if provided
        if schema_id:
            metadata['extras'].append({'key': 'oca_schema_reference', 'value': schema_id})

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
                comment="Dataset implements this OCA Schema"
            )
        else:
            print("   ℹ️  Skipping schema linking (no Schema ID provided)")