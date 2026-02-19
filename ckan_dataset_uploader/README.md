# CKAN Dataset Uploader

A Python tool to bulk upload datasets to a CKAN data portal. It automatically handles metadata creation and can link datasets to a parent OCA Schema to establish data lineage.

------------------------------------------------------------------------

## 🚀 Features

-   **Batch Processing:** Upload multiple datasets at once using a
    simple JSON manifest.
-   **Schema Linking:** Automatically creates `links_to` relationships
    with a parent schema, enabling traceability.

## 📋 Prerequisites

-   Python 3.8 or higher
-   Access to a CKAN instance (API Key required)

------------------------------------------------------------------------

## 🛠️ Installation

### 1️⃣ Navigate to the project directory

``` bash
cd ckan_dataset_uploader
```

### 2️⃣ Create a virtual environment (Recommended)

``` bash
# Create the environment
python3 -m venv venv

# Activate it (Linux/Mac)
source venv/bin/activate

# Activate it (Windows)
# venv\Scripts\activate
```

### 3️⃣ Install dependencies

``` bash
pip install -r requirements.txt
```

------------------------------------------------------------------------

## ⚙️ Configuration

⚠️ **IMPORTANT:** Never commit your credentials to GitHub.

### Create your environment file

``` bash
cp .env.example .env
```

Edit `.env`:

``` ini
CKAN_URL=https://ckan.climatesmartagrifood.ca
CKAN_API_KEY=your-secret-api-key-here
CKAN_ORGANIZATION=cidgoh
```

------------------------------------------------------------------------

## 💻 Usage

### Option A: Batch Mode (Recommended)

Edit `datasets.json`:

``` json
[
  {
    "file": "data/soil_samples_ontario.csv",
    "title": "Ontario Soil Samples 2025",
    "description": "Bulk density and carbon analysis."
  }
]
```

Run:

``` bash
python upload_datasets.py
```

Link to schema:

``` bash
python upload_datasets.py --schema-id schema-benefit-soil-metadata
```

------------------------------------------------------------------------

### Option B: Single File Mode

``` bash
python upload_datasets.py \
  --file data/new_survey.csv \
  --title "New Survey Data" \
  --desc "Survey data from Q1 2026" \
  --schema-id schema-benefit-soil-metadata
```

------------------------------------------------------------------------

## ❓ Troubleshooting

### "Missing CKAN_API_KEY"

Ensure `.env` exists and contains your API key.

### "File not found"

Verify file paths in `datasets.json`.

### "Connection Error"

-   Check internet/VPN connection.
-   Ensure `CKAN_URL` has no trailing slash.
