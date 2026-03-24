import json
import os
import glob
import argparse
from dotenv import load_dotenv
from neo4j import GraphDatabase

class ROCrateGraphImporter:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def create_entity(self, tx, entity_id, name, version, labels):
        # Cypher requires labels to be hardcoded in the query string
        # e.g., "Entity:Dataset" or "Entity:Project"
        label_string = ":".join(labels)
        
        query = f"""
        MERGE (e:{label_string} {{id: $id}})
        SET e.name = $name,
            e.version = $version
        """
        tx.run(query, id=entity_id, name=name, version=version)

    def create_relationship(self, tx, source_id, target_id, rel_type):
        query = f"""
        MATCH (a:Entity {{id: $source_id}})
        MATCH (b:Entity {{id: $target_id}})
        MERGE (a)-[:{rel_type}]->(b)
        """
        tx.run(query, source_id=source_id, target_id=target_id)

    def process_crate_graph(self, graph_data, project_name):
        with self.driver.session() as session:
            for item in graph_data:
                item_id = item.get("@id")
                
                # Skip the raw ro-crate metadata files themselves
                if item_id in ["ro-crate-metadata-schema.json", "ro-crate-metadata-dataset.json", "ro-crate-metadata.json"]:
                    continue

                name = item.get("name", item_id)
                version = item.get("version", "unknown")
                item_type = item.get("@type", "")
                if isinstance(item_type, list):
                    item_type = item_type[0]

                # --- DYNAMIC LABELING LOGIC ---
                labels = ["Entity"] # Base label so we can query everything easily
                
                if item_id == "./":
                    labels.append("Project")
                elif item_type == "Catalogue Record":
                    # Check dcterms to see if it describes a schema or a dataset
                    dcterms_type = item.get("dcterms", {}).get("type", "").lower()
                    if dcterms_type == "schema":
                        labels.append("SchemaDescription")
                    elif dcterms_type == "dataset":
                        labels.append("DatasetDescription")
                    else:
                        labels.append("CatalogueRecord")
                elif item_id.endswith(".json"):
                    labels.append("Schema")
                elif item_id.endswith(".csv"):
                    labels.append("Dataset")

                # Namespace IDs to avoid cross-project collisions (e.g., cow::./)
                unique_id = f"{project_name}::{item_id}"

                # 1. Create the Node
                session.execute_write(self.create_entity, unique_id, name, version, labels)

                # 2. Extract and create relationships
                
                if "isBasedOn" in item:
                    base = item["isBasedOn"]
                    base_ids = [base] if isinstance(base, dict) else base
                    for b in base_ids:
                        if b.get("@id"):
                            session.execute_write(self.create_relationship, unique_id, f"{project_name}::{b['@id']}", "IS_BASED_ON")

                if "isVersionOf" in item:
                    ver = item["isVersionOf"]
                    ver_ids = [ver] if isinstance(ver, dict) else ver
                    for v in ver_ids:
                        if v.get("@id"):
                            session.execute_write(self.create_relationship, unique_id, f"{project_name}::{v['@id']}", "IS_VERSION_OF")

                if "dct:conformsTo" in item:
                    conforms_to = item["dct:conformsTo"]
                    conforms_list = [conforms_to] if isinstance(conforms_to, dict) else conforms_to
                    for target in conforms_list:
                        if target.get("@id"):
                            session.execute_write(self.create_relationship, unique_id, f"{project_name}::{target['@id']}", "CONFORMS_TO")

                if "about" in item:
                    about = item["about"]
                    about_ids = [about] if isinstance(about, dict) else about
                    for a in about_ids:
                        about_id = a.get("@id")
                        if about_id and about_id != "./":
                            session.execute_write(self.create_relationship, unique_id, f"{project_name}::{about_id}", "DESCRIBES")
                
                # Link the Project root to its parts
                if "hasPart" in item:
                    parts = item["hasPart"]
                    parts_list = [parts] if isinstance(parts, dict) else parts
                    for part in parts_list:
                        if part.get("@id"):
                            session.execute_write(self.create_relationship, unique_id, f"{project_name}::{part['@id']}", "HAS_PART")

def main():
    load_dotenv()
    
    parser = argparse.ArgumentParser(description="Ingest RO-Crate metadata into Neo4j with dynamic labels.")
    parser.add_argument("-i", "--input", required=True, help="Path to the root folder containing RO-Crate data.")
    args = parser.parse_args()

    uri = os.getenv("NEO4J_URI")
    user = os.getenv("NEO4J_USER")
    password = os.getenv("NEO4J_PASSWORD")

    if not all([uri, user, password]):
        print("Error: Missing Neo4j credentials. Please check your .env file.")
        return

    importer = ROCrateGraphImporter(uri, user, password)
    base_dir = args.input

    try:
        search_pattern = os.path.join(base_dir, "**", "ro-crate-metadata*.json")
        crate_files = glob.glob(search_pattern, recursive=True)
        
        if not crate_files:
            print(f"No RO-Crate metadata files found in '{base_dir}'.")
            return

        for filepath in crate_files:
            project_name = os.path.basename(os.path.dirname(filepath))
            print(f"Processing {filepath} for project namespace: [{project_name}]...")
            
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if "@graph" in data:
                    importer.process_crate_graph(data["@graph"], project_name)
                    
        print("Graph ingestion complete! Open Neo4j Browser to assign colors to your new labels.")
        
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        importer.close()

if __name__ == "__main__":
    main()