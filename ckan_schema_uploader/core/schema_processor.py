"""
Process OCA schema files and prepare for upload.
"""
import json
from typing import Dict, Tuple, Any
from collections import Counter
from datetime import datetime


class SchemaProcessor:
    """Process OCA schema files"""
    
    def __init__(self, schema_file: str):
        self.schema_file = schema_file
        self.schema_data = None
        self.load_schema()
    
    def load_schema(self) -> bool:
        """Load schema from JSON file"""
        try:
            with open(self.schema_file, 'r') as f:
                self.schema_data = json.load(f)
            print(f"✅ Schema loaded successfully from {self.schema_file}")
            return True
        except Exception as e:
            print(f"❌ Error reading schema: {e}")
            return False
    
    def extract_schema_info(self) -> Dict[str, Any]:
        """Extract information from schema"""
        if not self.schema_data:
            return {}
        
        oca_bundle = self.schema_data.get('oca_bundle', {})
        bundle = oca_bundle.get('bundle', {})
        capture_base = bundle.get('capture_base', {})
        overlays = bundle.get('overlays', {})
        
        attributes = capture_base.get('attributes', {})
        conformance = overlays.get('conformance', {}).get('attribute_conformance', {})
        
        meta_info = overlays.get('meta', [{}])[0] if overlays.get('meta') else {}
        
        return {
            'schema_name': meta_info.get('name', 'OCA Schema'),
            'schema_description': meta_info.get('description', ''),
            'attributes': attributes,
            'conformance': conformance,
            'total_attributes': len(attributes),
            'mandatory': sum(1 for v in conformance.values() if v == 'M'),
            'optional': sum(1 for v in conformance.values() if v == 'O'),
            'overlays': overlays,
            'capture_base': capture_base,
            'meta_info': meta_info
        }
    
    def create_dataset_data(self, organization: str) -> Dict:
        """Create dataset data for CKAN upload"""
        info = self.extract_schema_info()
        
        # Clean schema name for URL
        clean_name = info['schema_name'].lower().replace(' ', '-').replace('_', '-')
        clean_name = ''.join(c for c in clean_name if c.isalnum() or c == '-')
        dataset_name = f"schema-{clean_name[:40]}"
        
        # Create description with statistics
        total = info['total_attributes']
        mandatory = info['mandatory']
        optional = info['optional']
        
        #description = f"""# {info['schema_name']}
        description = f"""

## Overview
{info['schema_description']}

## Schema Statistics
- **Total Attributes:** {total}
- **Mandatory Attributes:** {mandatory}
- **Optional Attributes:** {optional}
- **Data Types:** {', '.join(sorted(set(info['attributes'].values())))}

*Uploaded from: {self.schema_file}*
*Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""

        return {
            'name': dataset_name,     
            'title': info['schema_name'],  #info['schema_name']
            'notes': description,
            'owner_org': organization,
            'tags': [
                {'name': 'oca-schema'},
                {'name': 'schema-catalog'},
                {'name': 'soil-science'},
                {'name': 'benefit-project'},
                {'name': 'geospatial'},
                {'name': 'canada'},
                {'name': 'metadata-standard'}
            ],
            'extras': [
                {'key': 'total_attributes', 'value': str(total)},
                {'key': 'mandatory_attributes', 'value': str(mandatory)},
                {'key': 'optional_attributes', 'value': str(optional)},
                {'key': 'schema_format', 'value': 'OCA/1.0'},
                {'key': 'source_project', 'value': 'BENEFIT Project'},
                {'key': 'upload_date', 'value': datetime.now().strftime('%Y-%m-%d')},
                {'key': 'schema_file', 'value': self.schema_file}
            ]
        }
    
    def get_attribute_summary(self) -> str:
        """Generate text summary of attributes"""
        info = self.extract_schema_info()
        attributes = info['attributes']
        conformance = info['conformance']
        
        attr_list = []
        attr_list.append(f"{'ATTRIBUTE':<25} {'TYPE':<10} {'REQUIRED':<10}")
        attr_list.append("─" * 50)
        
        for attr_name, attr_type in sorted(attributes.items()):
            req = "MANDATORY" if conformance.get(attr_name) == 'M' else "OPTIONAL"
            attr_list.append(f"{attr_name:<25} {attr_type:<10} {req:<10}")
        
        return "\n".join(attr_list)