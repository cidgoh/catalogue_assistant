"""
Process OCA and LinkML schema files and prepare for upload.
"""
import json
import os
from typing import Dict, Tuple, Any
from collections import Counter
from datetime import datetime

try:
    import yaml
except ImportError:
    yaml = None


class SchemaProcessor:
    """Process OCA and LinkML schema files"""
    
    def __init__(self, schema_file: str):
        self.schema_file = schema_file
        self.schema_data = None
        self.load_schema()
    
    def load_schema(self) -> bool:
        """Load schema from JSON or YAML file"""
        try:
            with open(self.schema_file, 'r', encoding='utf-8') as f:
                # Handle YAML/LinkML files
                if self.schema_file.endswith(('.yaml', '.yml')):
                    if yaml is None:
                        print("❌ PyYAML is required for LinkML YAML files. Run: pip install PyYAML")
                        return False
                    self.schema_data = yaml.safe_load(f)
                # Handle JSON files
                else:
                    try:
                        self.schema_data = json.load(f)
                    except json.JSONDecodeError:
                        # Fallback just in case it's a YAML file without a yaml extension
                        if yaml is not None:
                            f.seek(0)
                            self.schema_data = yaml.safe_load(f)
                            
            print(f"✅ Schema loaded successfully from {self.schema_file}")
            return True
        except Exception as e:
            print(f"❌ Error reading schema: {e}")
            return False
    
    def extract_schema_info(self) -> Dict[str, Any]:
        """Route to the correct parser based on file structure"""
        if not self.schema_data:
            return {}
        
        # Detect OCA Schema
        if 'oca_bundle' in self.schema_data:
            return self._extract_oca()
        
        # Detect LinkML Schema
        elif 'slots' in self.schema_data or 'classes' in self.schema_data or 'id' in self.schema_data:
            return self._extract_linkml()
            
        else:
            print("❌ Unknown schema format. Must be a valid OCA JSON or LinkML YAML.")
            return {}

    def _extract_oca(self) -> Dict[str, Any]:
        """Extract data from OCA format"""
        oca_bundle = self.schema_data.get('oca_bundle', {})
        bundle = oca_bundle.get('bundle', {})
        capture_base = bundle.get('capture_base', {})
        overlays = bundle.get('overlays', {})
        
        attributes = capture_base.get('attributes', {})
        conformance = overlays.get('conformance', {}).get('attribute_conformance', {})
        
        meta_info = overlays.get('meta', [{}])[0] if overlays.get('meta') else {}
        
        return {
            'schema_format': 'OCA/1.0',
            'schema_name': meta_info.get('name', 'OCA Schema'),
            'schema_description': meta_info.get('description', ''),
            'schema_version': meta_info.get('version', '1.0.0'),
            'attributes': attributes,
            'conformance': conformance,
            'total_attributes': len(attributes),
            'mandatory': sum(1 for v in conformance.values() if v == 'M'),
            'optional': sum(1 for v in conformance.values() if v == 'O'),
            'meta_info': meta_info
        }

    def _extract_linkml(self) -> Dict[str, Any]:
        """Extract data from LinkML format and map it to our internal structure"""
        schema_name = self.schema_data.get('title', self.schema_data.get('name', 'LinkML Schema'))
        schema_description = self.schema_data.get('description', '')
        schema_version = str(self.schema_data.get('version', '1.0.0'))
        
        slots = self.schema_data.get('slots', {})
        
        attributes = {}
        conformance = {}
        
        # Parse LinkML slots into OCA-style attributes and conformance dictionaries
        for slot_name, slot_def in slots.items():
            if isinstance(slot_def, dict):
                # Get the data type (range) or default to 'string'
                attributes[slot_name] = slot_def.get('range', 'string')
                # Check if it is a mandatory field
                conformance[slot_name] = 'M' if slot_def.get('required', False) else 'O'
            else:
                attributes[slot_name] = 'string'
                conformance[slot_name] = 'O'
                
        return {
            'schema_format': 'LinkML',
            'schema_name': schema_name,
            'schema_description': schema_description,
            'schema_version': schema_version,
            'attributes': attributes,
            'conformance': conformance,
            'total_attributes': len(attributes),
            'mandatory': sum(1 for v in conformance.values() if v == 'M'),
            'optional': sum(1 for v in conformance.values() if v == 'O'),
            'meta_info': {'version': schema_version, 'name': schema_name, 'description': schema_description}
        }
    
    def create_dataset_data(self, organization: str) -> Dict:
        """Create dataset data for CKAN upload"""
        info = self.extract_schema_info()
        if not info:
            return {}
        
        # Clean schema name for URL
        clean_name = info['schema_name'].lower().replace(' ', '-').replace('_', '-')
        clean_name = ''.join(c for c in clean_name if c.isalnum() or c == '-')
        dataset_name = f"schema-{clean_name[:40]}"
        
        # Create description with statistics
        total = info['total_attributes']
        mandatory = info['mandatory']
        optional = info['optional']
        
        description = f"""
## Overview
{info['schema_description']}

## Schema Statistics
- **Format:** {info['schema_format']}
- **Total Attributes:** {total}
- **Mandatory Attributes:** {mandatory}
- **Optional Attributes:** {optional}
- **Data Types:** {', '.join(sorted(set(info['attributes'].values())))}

*Uploaded from: {self.schema_file}*
*Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""

        # Construct payload
        metadata = {
            'name': dataset_name,
            'type': 'csdcc_schema',     
            'title': info['schema_name'],
            'schema_version': info['schema_version'], 
            'notes': description,
            'tags': [
                {'name': 'schema-catalog'},
                {'name': info['schema_format'].lower().replace('/', '-')},
                {'name': 'metadata-standard'}
            ],
            'extras': [
                {'key': 'total_attributes', 'value': str(total)},
                {'key': 'mandatory_attributes', 'value': str(mandatory)},
                {'key': 'optional_attributes', 'value': str(optional)},
                {'key': 'schema_format', 'value': info['schema_format']},
                {'key': 'upload_date', 'value': datetime.now().strftime('%Y-%m-%d')},
                {'key': 'schema_file', 'value': self.schema_file}
            ]
        }
        
        # Conditionally add owner_org
        if organization:
            metadata['owner_org'] = organization
            
        return metadata
    
    def get_attribute_summary(self) -> str:
        """Generate text summary of attributes"""
        info = self.extract_schema_info()
        attributes = info['attributes']
        conformance = info['conformance']
        
        attr_list = []
        attr_list.append(f"{'ATTRIBUTE':<35} {'TYPE':<20} {'REQUIRED':<10}")
        attr_list.append("─" * 70)
        
        for attr_name, attr_type in sorted(attributes.items()):
            req = "MANDATORY" if conformance.get(attr_name) == 'M' else "OPTIONAL"
            attr_list.append(f"{attr_name:<35} {str(attr_type):<20} {req:<10}")
        
        return "\n".join(attr_list)