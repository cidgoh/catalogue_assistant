# Install dependencies
pip install -r requirements.txt

# Copy environment file and edit it
cp .env.example .env
# Edit .env with your CKAN API key

# Run with default schema
python upload_schema.py

# Run with specific schema file
python upload_schema.py my_schema.json
python upload_schema.py --schema-file path/to/schema.json

# Run with custom organization
python upload_schema.py --org my-organization

# Skip visualization
python upload_schema.py --no-vis

# Test connection only
python upload_schema.py --test

# Show help
python upload_schema.py --help