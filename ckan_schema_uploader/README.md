# CKAN Schema Uploader

A Python tool designed to upload Overlays Capture Architecture (OCA) schemas to a CKAN data portal. It automatically parses schema files, creates corresponding datasets, and generates a diagram visualizations of the schema structure.

## 🚀 Features

* **Smart Upload:** Parses OCA bundles and uploads them as resources to CKAN.
* **Automatic Visualization:** Generates a diagram of the schema attributes, distinguishing between mandatory and optional fields.
* **Connection Testing:** Includes tools to verify API access and organization permissions before uploading.

## 📋 Prerequisites

* Python 3.8 or higher
* Access to a CKAN instance (API Key required)
* Git

## 🛠️ Installation

1.  **Navigate to the project directory:**
    ```bash
    cd ckan_schema_uploader
    ```

2.  **Create a virtual environment (Recommended):**
    Keeping dependencies isolated is a Python best practice.
    ```bash
    # Create the environment
    python3 -m venv venv

    # Activate it (Linux/Mac)
    source venv/bin/activate

    # Activate it (Windows)
    # venv\Scripts\activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

## ⚙️ Configuration

1.  **Create your environment file:**
    Copy the example file to a new file named `.env`:
    ```bash
    cp .env.example .env
    ```

2.  **Edit `.env` with your details:**
    Open the file and fill in your CKAN URL and API Key:
    ```ini
    CKAN_URL=[https://ckan.climatesmartagrifood.ca](https://ckan.climatesmartagrifood.ca)
    CKAN_API_KEY=your-secret-api-key-here
    CKAN_ORGANIZATION=cidgoh
    DEFAULT_SCHEMA_FILE=benefit_oca_package.json
    ```

## 💻 Usage

### Basic Upload
Run the script to upload the default schema defined in your `.env` file:
```bash
python upload_schema.py