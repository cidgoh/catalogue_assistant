# RO-Crate to Neo4j Importer

This Python script parses RO-Crate metadata files
(`ro-crate-metadata.json`) and imports the structural entities and
relationships directly into a Neo4j graph database.

It automatically applies dynamic labels to nodes (e.g., `Project`,
`Dataset`, `Schema`, `CatalogueRecord`) based on their JSON-LD `@type`
and file extensions, allowing for easy color-coding and querying in the
Neo4j Browser.

------------------------------------------------------------------------

## Setup

### 1. Install Dependencies

``` bash
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file in the root directory with your Neo4j credentials:

    NEO4J_URI=bolt://localhost:7687
    NEO4J_USER=neo4j
    NEO4J_PASSWORD=your_password

------------------------------------------------------------------------

## Usage

Run the script by pointing it to the root directory containing your
RO-Crate folders.

``` bash
python import_rocrate_neo4j.py -i /path/to/rocrate/data
```

------------------------------------------------------------------------

## Graph Structure

The script extracts the following relationships:

-   `[:IS_BASED_ON]` / `[:IS_VERSION_OF]`\
    Lineage relationships between different versions of datasets or
    resources.

-   `[:CONFORMS_TO]`\
    Links datasets to the schemas they conform to.

-   `[:DESCRIBES]`\
    Connects catalogue records to the actual files they describe.

-   `[:HAS_PART]`\
    Connects the project root node to all contained files and resources.

------------------------------------------------------------------------

## Notes

-   Node labels are dynamically assigned based on JSON-LD `@type`
    values.
-   Additional labels may be inferred from file extensions to help with
    graph visualization.
-   This design allows easy styling (color-coding) of nodes in the Neo4j
    Browser.

------------------------------------------------------------------------

## Example Workflow

1.  Prepare RO-Crate directories containing `ro-crate-metadata.json`.
2.  Configure Neo4j credentials in `.env`.
3.  Run the importer script.
4.  Explore the resulting graph using the Neo4j Browser.

------------------------------------------------------------------------

## License

MIT License.
