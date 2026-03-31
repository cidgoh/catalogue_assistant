import os
import streamlit as st
from neo4j import GraphDatabase, exceptions
from dotenv import load_dotenv

# --- Database Connection Setup ---
# Load credentials from the .env file
load_dotenv()

URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
USER = os.getenv("NEO4J_USER", "neo4j")
PASSWORD = os.getenv("NEO4J_PASSWORD", "mypassword")

@st.cache_resource
def init_driver():
    try:
        driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
        driver.verify_connectivity()
        return driver
    except exceptions.ServiceUnavailable:
        return None

driver = init_driver()

# --- Graph Database Query Functions ---

def search_graph(query_term, search_type):
    """Searches for nodes based on the dynamic labels created by the RO-Crate importer."""
    node_label = "Dataset" if search_type == "Datasets" else "Schema"
    
    # Matches the specific label and searches the name property
    cypher_query = f"""
    MATCH (n:{node_label})
    WHERE toLower(n.name) CONTAINS toLower($query_term)
    RETURN n.id AS id, n.name AS name, n.version AS version
    """
    with driver.session() as session:
        result = session.run(cypher_query, query_term=query_term)
        return [record.data() for record in result]

def get_schema_for_dataset(dataset_id):
    """Finds the schema a dataset conforms to based on RO-Crate relationships."""
    # Updated to use the CONFORMS_TO relationship generated from dct:conformsTo
    cypher_query = """
    MATCH (d:Dataset {id: $dataset_id})-[:CONFORMS_TO]->(s:Schema)
    RETURN s.id AS id, s.name AS name
    """
    with driver.session() as session:
        result = session.run(cypher_query, dataset_id=dataset_id)
        record = result.single()
        return record.data() if record else None

def get_datasets_for_schema(schema_id):
    """Finds all datasets that conform to a specific schema."""
    # Updated to trace the CONFORMS_TO relationship backwards
    cypher_query = """
    MATCH (d:Dataset)-[:CONFORMS_TO]->(s:Schema {id: $schema_id})
    RETURN d.id AS id, d.name AS name
    """
    with driver.session() as session:
        result = session.run(cypher_query, schema_id=schema_id)
        return [record.data() for record in result]

# --- Streamlit UI ---

st.set_page_config(page_title="CSDCC Data Catalog", page_icon="assets/logo.png")
col1, col2 = st.columns([1, 5]) 

with col1:
    # Display the logo image
    st.image("assets/logo.png", width=60) 

with col2:
    # Display the title
    st.title("CSDCC Data Catalog")

if not driver:
    st.error("🚨 Cannot connect to Neo4j. Check your .env file and ensure the database is running.")
    st.stop()

st.subheader("Search Explorer")
col1, col2 = st.columns([1, 3])

with col1:
    search_type = st.radio("Search against:", ["Datasets", "Schemas"])

with col2:
    search_term = st.text_input(f"Search {search_type.lower()} by name...")

st.divider()

if search_term:
    st.subheader(f"{search_type} Results for '{search_term}'")
    results = search_graph(search_term, search_type)
    
    if not results:
        st.info("No results found in the graph.")
    
    if search_type == "Datasets":
        for ds in results:
            with st.expander(f"📊 {ds['name']} (v: {ds.get('version', 'N/A')})"):
                st.write("**Namespaced ID:**", ds['id'])
                schema_info = get_schema_for_dataset(ds['id'])
                if schema_info:
                    st.markdown(f"**Conforms to Schema:** [{schema_info['name']}](/?schema={schema_info['id']})")
                else:
                    st.write("No schema conformance found in metadata.")

    elif search_type == "Schemas":
        for sch in results:
            with st.expander(f"📋 {sch['name']} (v: {sch.get('version', 'N/A')})"):
                st.write("**Namespaced ID:**", sch['id'])
                st.write("**Datasets conforming to this schema:**")
                linked_datasets = get_datasets_for_schema(sch['id'])
                
                if linked_datasets:
                    for linked_ds in linked_datasets:
                        st.markdown(f"- [{linked_ds['name']}](/?dataset={linked_ds['id']})")
                else:
                    st.write("No datasets currently conform to this schema.")