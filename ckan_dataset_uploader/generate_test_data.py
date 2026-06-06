#!/usr/bin/env python3
import json
import os
import random

def generate_test_batch():
    """Generates 25 dummy CSVs and a JSON manifest for CKAN bulk upload."""
    
    # Create a directory to hold the generated CSVs
    data_dir = "example_datasets/bulk_test_data"
    os.makedirs(data_dir, exist_ok=True)
    
    manifest = []
    
    print(f"Generating 25 datasets in ./{data_dir}...")
    
    for i in range(1, 26):
        # 1. Create a dummy CSV file
        filename = f"{data_dir}/soil_sample_batch_{i:03d}.csv"
        with open(filename, 'w') as f:
            f.write("Plot_ID,Nitrogen_Weight,Percent_Moisture,Soil_pH\n")
            # Generate 5 rows of random mock data per file
            for row in range(5):
                n_weight = round(random.uniform(0.5, 2.0), 2)
                moisture = round(random.uniform(15.0, 30.0), 1)
                ph = round(random.uniform(5.5, 7.5), 1)
                f.write(f"PLOT-{i*100+row},{n_weight},{moisture},{ph}\n")
        
        # 2. Add entry to the manifest
        manifest.append({
            "file": filename,
            "title": f"Soil Core Analysis - Sector {i}",
            "description": f"Automated test dataset #{i} for bulk upload validation. Contains nitrogen and moisture readings.",
            "schema_id": "schema-soil", # Make sure this ID matches an actual schema in your database!
            "version": "1.0.0"
        })

    # 3. Write the JSON manifest file
    manifest_path = "datasets_bulk.json"
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
        
    print(f"✅ Success! Run your uploader using: python upload_datasets.py --manifest {manifest_path}")

if __name__ == "__main__":
    generate_test_batch()