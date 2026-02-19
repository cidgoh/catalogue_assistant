# CKAN Schema Linker

A maintenance tool that "glues" your Schemas and Datasets together in
the CKAN UI.

It automatically updates the **Description (Notes)** fields of your
datasets to create a bidirectional navigation system:

1.  **Schema Page:** Displays a dynamic, auto-updating list of all
    datasets that use that schema.\
2.  **Dataset Pages:** Adds a standard footer linking back to the parent
    schema.

------------------------------------------------------------------------


## 🛠️ Installation

### 1️⃣ Install Dependencies

``` bash
pip install -r requirements.txt
```

### 2️⃣ Configure Environment

Copy `.env.example` to `.env`:

``` bash
cp .env.example .env
```

Edit `.env` and add your API key:

``` ini
CKAN_URL=https://ckan.climatesmartagrifood.ca
CKAN_API_KEY=your-key-here
```

------------------------------------------------------------------------

## 💻 Usage

Run the script and specify which schema you want to refresh:

``` bash
python link_schema.py --schema-id schema-benefit-soil-metadata
```

------------------------------------------------------------------------

## ⚙️ What Happens When You Run This?

1.  The script searches CKAN for all datasets linked to
    `schema-benefit-soil-metadata`.
2.  It edits the **Schema dataset's description** to automatically add:

```{=html}
<!-- -->
```
    📂 Registered Datasets

    📊 Ontario Soil Samples
    📊 Western Wheat Data

3.  It updates each dataset found and appends a footer:

```{=html}
<!-- -->
```
    ⚙️ Schema Reference:
    This dataset follows the schema-benefit-soil-metadata standard.

------------------------------------------------------------------------

## 🔄 When Should You Run This?

Run this script whenever:

-   You upload a batch of new datasets (e.g., using
    `ckan_dataset_uploader`).
-   You want to refresh the dataset list shown on a Schema page.
-   You modify dataset-schema relationships.

------------------------------------------------------------------------

## 🌎 Environment Example (`.env.example`)

``` ini
CKAN_URL=https://ckan.climatesmartagrifood.ca
CKAN_API_KEY=your_api_key_here
```

------------------------------------------------------------------------

## 🎯 Purpose

This tool keeps your CKAN portal organized and navigable by ensuring:

-   Schemas always show the datasets that use them.
-   Datasets always link back to their governing schema.
-   Navigation remains consistent and automatically maintained.
