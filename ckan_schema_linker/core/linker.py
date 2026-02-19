from config.settings import Config

class SchemaLinker:
    """Logic to generate markdown cross-links between Schemas and Datasets"""
    
    def __init__(self, client):
        self.client = client

    def update_schema_listing(self, schema_id):
        """Updates the Schema page to list all linked datasets"""
        print(f"\n🔄 Updating Schema Page: {schema_id}")
        
        # 1. Find Linked Datasets
        datasets = self.client.search_linked_datasets(schema_id)
        if not datasets:
            print("   ℹ️  No datasets found linking to this schema.")
            return

        # 2. Build Markdown List
        print(f"   Found {len(datasets)} linked datasets.")
        md_list = f"\n\n{Config.LINK_HEADER}\n"
        md_list += f"_Auto-generated list of datasets implementing this schema._\n\n"
        
        for ds in datasets:
            link = f"{Config.CKAN_URL}/dataset/{ds['name']}"
            md_list += f"* 📊 **[{ds['title']}]({link})** (Status: ✅ Linked)\n"

        # 3. Get Current Schema Notes
        schema_pkg = self.client.get_package(schema_id)
        if not schema_pkg:
            return

        # 4. Safely Replace Old List (Avoid duplicates)
        current_notes = schema_pkg.get('notes', '') or ''
        # Split at the header to remove previous auto-generated content
        clean_notes = current_notes.split(Config.LINK_HEADER)[0].strip()
        
        # 5. Patch
        new_notes = clean_notes + md_list
        self.client.patch_package_notes(schema_id, new_notes)

    def update_dataset_backlinks(self, schema_id):
        """Updates all linked datasets to point back to the Schema"""
        print(f"\n🔗 Updating Dataset Backlinks...")
        
        datasets = self.client.search_linked_datasets(schema_id)
        schema_url = f"{Config.CKAN_URL}/dataset/{schema_id}"
        
        backlink_md = f"\n\n{Config.BACKLINK_SEPARATOR}\n"
        backlink_md += f"**⚙️ Schema Reference:** This dataset follows the [{schema_id}]({schema_url}) standard."

        for ds in datasets:
            current_notes = ds.get('notes', '') or ''
            
            # Check if already updated to avoid spamming the logs
            if schema_id in current_notes and Config.BACKLINK_SEPARATOR in current_notes:
                # We could skip here, but let's refresh just in case
                pass

            # Strip old backlink
            clean_notes = current_notes.split(Config.BACKLINK_SEPARATOR)[0].strip()
            
            # Append new backlink
            new_notes = clean_notes + backlink_md
            
            print(f"   -> Linking '{ds['title']}'")
            self.client.patch_package_notes(ds['id'], new_notes)