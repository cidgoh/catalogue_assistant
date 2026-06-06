import matplotlib
matplotlib.use('Agg')  # Required for headless environments
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import base64
from io import BytesIO
import warnings
import textwrap
import numpy as np
from typing import Tuple, List, Dict, Any
import datetime
from collections import Counter
import math

warnings.filterwarnings('ignore', category=UserWarning)

class TreeDiagramGenerator:
    """Creative Tree Diagram Generator with Clean White Background"""
    
    def __init__(self):
        self._setup_colors()
    
    def _setup_colors(self):
        """Initialize color palette"""
        self.colors = {
            'background': '#FFFFFF',    # White background
            'root': '#2E7D32',          # Green for root
            'capture_base': '#1565C0',  # Blue for capture base/slots
            'overlays': '#6A1B9A',      # Purple for overlays
            'mandatory': '#D32F2F',     # Red for mandatory
            'optional': '#0277BD',      # Blue for optional
            'entry_code': '#F57C00',    # Orange for entry codes
            'edge_base': '#64B5F6',     # Light blue edges
            'edge_overlay': '#BA68C8',  # Light purple edges
            'text_light': '#FFFFFF',
            'text_dark': '#212121',     # Dark text for white background
            'legend_bg': '#F5F5F5',     # Light gray for panels
            'border': '#BDBDBD',        # Light gray border
            'summary_bg': '#F5F5F5',
            'glow': '#1976D2',          # Blue glow
            'accent': '#C2185B',        # Pink accent
            'grid': '#E0E0E0',          # Very light grid
            'shadow': '#CCCCCC'         # Light gray shadow
        }
        
        self.depth_colors = [
            '#1B5E20', '#0D47A1', '#4A148C', '#006064', '#BF360C'
        ]
    
    def _get_display_attributes(self, attributes: dict, conformance: dict, 
                               ordering: List[str], display_limit: int = 16) -> List[str]:
        """Get attributes to display, ensuring all mandatory ones are included."""
        mandatory_attrs = [attr for attr, conf in conformance.items() if conf == 'M']
        optional_attrs = [attr for attr in ordering if attr not in mandatory_attrs]
        
        if len(mandatory_attrs) > display_limit:
            return mandatory_attrs[:display_limit]
        
        num_optional_needed = display_limit - len(mandatory_attrs)
        display_attrs = mandatory_attrs + optional_attrs[:num_optional_needed]
        display_attrs = sorted(display_attrs, 
                              key=lambda x: ordering.index(x) if x in ordering else len(ordering))
        
        return display_attrs
    
    def _create_bezier_curve(self, start, end, control_height=0.3, num_points=50):
        """Create a smooth bezier curve for connections."""
        control1 = (start[0] + (end[0] - start[0]) * 0.3, 
                   start[1] + control_height * (end[1] - start[1]))
        control2 = (start[0] + (end[0] - start[0]) * 0.7, 
                   end[1] - control_height * (end[1] - start[1]))
        
        t = np.linspace(0, 1, num_points)
        curve_x = (1-t)**3 * start[0] + 3*(1-t)**2*t * control1[0] + 3*(1-t)*t**2 * control2[0] + t**3 * end[0]
        curve_y = (1-t)**3 * start[1] + 3*(1-t)**2*t * control1[1] + 3*(1-t)*t**2 * control2[1] + t**3 * end[1]
        
        return curve_x, curve_y
    
    def _truncate_text(self, text, max_chars):
        """Truncate text and add ellipsis if too long."""
        if len(text) > max_chars:
            return text[:max_chars-3] + "..."
        return text
    
    def _extract_schema_data(self, schema_data: dict) -> Dict[str, Any]:
        """Extract and process schema data for visualization (supports OCA and LinkML)."""
        
        # --- LINKML PARSING ---
        if 'slots' in schema_data or 'classes' in schema_data:
            schema_name = schema_data.get('title', schema_data.get('name', 'LinkML Schema'))
            meta = {'name': schema_name, 'description': schema_data.get('description', '')}
            
            slots = schema_data.get('slots', {})
            enums = schema_data.get('enums', {})
            
            attributes = {}
            conformance = {}
            entry_codes = {}
            
            for slot_name, slot_def in slots.items():
                if isinstance(slot_def, dict):
                    rng = slot_def.get('range', 'Text')
                    
                    if rng in ['decimal', 'integer', 'float']:
                        attributes[slot_name] = 'Numeric'
                    elif rng in ['DateTime', 'date', 'time']:
                        attributes[slot_name] = 'DateTime'
                    elif rng in ['boolean', 'bool']:
                        attributes[slot_name] = 'Boolean'
                    else:
                        attributes[slot_name] = 'Text'
                        
                    conformance[slot_name] = 'M' if slot_def.get('required', False) else 'O'
                    
                    if rng in enums:
                        entry_codes[slot_name] = list(enums[rng].get('permissible_values', {}).keys())
                    if 'any_of' in slot_def:
                        for condition in slot_def['any_of']:
                            if condition.get('range') in enums:
                                entry_codes[slot_name] = list(enums[condition['range']].get('permissible_values', {}).keys())
                else:
                    attributes[slot_name] = 'Text'
                    conformance[slot_name] = 'O'
            
            ordering = sorted(attributes.keys())
            
            return {
                'schema_format': 'LinkML',
                'attributes': attributes,
                'conformance': conformance,
                'entry_codes': entry_codes,
                'meta': meta,
                'ordering': ordering,
                'total_attrs': len(attributes),
                'mandatory': sum(1 for v in conformance.values() if v == 'M'),
                'optional': sum(1 for v in conformance.values() if v == 'O'),
                'schema_name': schema_name,
                'created_date': datetime.datetime.now().strftime('%Y-%m-%d'),
                'entry_code_count': len(entry_codes),
                'overlay_types': 0, 
                'text_attrs': sum(1 for v in attributes.values() if v == 'Text'),
                'numeric_attrs': sum(1 for v in attributes.values() if v == 'Numeric'),
                'boolean_attrs': sum(1 for v in attributes.values() if v == 'Boolean'),
                'datetime_attrs': sum(1 for v in attributes.values() if v == 'DateTime')
            }

        # --- OCA PARSING ---
        bundle = schema_data.get('oca_bundle', {}).get('bundle', {})
        capture_base = bundle.get('capture_base', {})
        attributes = capture_base.get('attributes', {})
        overlays = bundle.get('overlays', {})
        conformance = overlays.get('conformance', {}).get('attribute_conformance', {})
        entry_codes = overlays.get('entry_code', {}).get('attribute_entry_codes', {})
        meta = overlays.get('meta', [{}])[0] if overlays.get('meta') else {}
        
        ext = schema_data.get('extensions', {}).get('adc', {})
        cb_id = list(ext.keys())[0] if ext else ""
        ordering = ext.get(cb_id, {}).get('overlays', {}).get('ordering', {}).get('attribute_ordering', 
                  sorted(attributes.keys()))
        
        total_attrs = len(attributes)
        mandatory = sum(1 for v in conformance.values() if v == 'M')
        optional = total_attrs - mandatory
        
        schema_name = meta.get('name', 'Unnamed Schema')
        created_date = meta.get('created', datetime.datetime.now().strftime('%Y-%m-%d'))
        
        entry_code_count = len(entry_codes)
        overlay_types = len(overlays) if isinstance(overlays, dict) else 0
        text_attrs = sum(1 for v in attributes.values() if v == 'Text')
        numeric_attrs = sum(1 for v in attributes.values() if v == 'Numeric')
        boolean_attrs = sum(1 for v in attributes.values() if v == 'Boolean')
        datetime_attrs = sum(1 for v in attributes.values() if v == 'DateTime')
        
        return {
            'schema_format': 'OCA',
            'attributes': attributes,
            'conformance': conformance,
            'entry_codes': entry_codes,
            'meta': meta,
            'ordering': ordering,
            'total_attrs': total_attrs,
            'mandatory': mandatory,
            'optional': optional,
            'schema_name': schema_name,
            'created_date': created_date,
            'entry_code_count': entry_code_count,
            'overlay_types': overlay_types,
            'text_attrs': text_attrs,
            'numeric_attrs': numeric_attrs,
            'boolean_attrs': boolean_attrs,
            'datetime_attrs': datetime_attrs
        }
    
    def _setup_figure_layout(self):
        """Create and configure the main figure layout."""
        fig = plt.figure(figsize=(22, 12), facecolor=self.colors['background'], dpi=120)
        gs = fig.add_gridspec(1, 2, width_ratios=[2.8, 1.2], wspace=0.05)
        
        ax_tree = fig.add_subplot(gs[0, 0])
        ax_info = fig.add_subplot(gs[0, 1])
        
        for ax in [ax_tree, ax_info]:
            ax.set_facecolor(self.colors['background'])
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_visible(False)
        
        return fig, ax_tree, ax_info
    
    def _calculate_attribute_positions(self, sample_attrs, conformance, center_x=0, center_y=0):
        """Calculate positions for attribute nodes in a fan layout."""
        num_attrs = len(sample_attrs)
        base_radius = 8
        spread_angle = math.pi * 1.5  # 270 degrees
        
        attribute_positions = []
        
        for i, attr in enumerate(sample_attrs):
            is_mandatory = conformance.get(attr) == 'M'
            
            # Calculate position in fan layout
            angle = -spread_angle/2 + (i/(num_attrs-1 if num_attrs > 1 else 1)) * spread_angle
            
            # Minimal jitter for clean look
            jitter_radius = np.random.uniform(-0.2, 0.2)
            jitter_angle = np.random.uniform(-0.03, 0.03)
            
            radius = base_radius + jitter_radius
            angle += jitter_angle
            
            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            
            attribute_positions.append({
                'pos': (x, y), 
                'attr': attr, 
                'angle': angle,
                'is_mandatory': is_mandatory
            })
        
        return attribute_positions, base_radius
    
    def _draw_main_nodes(self, ax_tree, center_x=0, center_y=0, schema_format='OCA'):
        """Draw the main structure nodes based on schema format."""
        main_nodes = {}
        
        if schema_format == 'LinkML':
            main_nodes = {
                'root': {'pos': (center_x, center_y), 'radius': 1.2, 'label': "Schema\nRoot"},
                'slots': {'pos': (center_x - 5, center_y), 'radius': 1.0, 'label': "SLOTS"}
            }
            targets = ['slots']
        else:
            main_nodes = {
                'root': {'pos': (center_x, center_y), 'radius': 1.2, 'label': "Schema\nRoot"},
                'capture_base': {'pos': (center_x - 5, center_y - 3), 'radius': 1.0, 'label': "CAPTURE\nBASE"},
                'overlays': {'pos': (center_x - 5, center_y + 3), 'radius': 1.0, 'label': "OVERLAYS"}
            }
            targets = ['capture_base', 'overlays']
            
        # Draw main connections
        for target in targets:
            curve_x, curve_y = self._create_bezier_curve(
                main_nodes['root']['pos'], 
                main_nodes[target]['pos'],
                control_height=0.5
            )
            ax_tree.plot(curve_x, curve_y, color=self.colors['border'], 
                       linewidth=2.5, alpha=0.7, zorder=2)
        
        # Draw main nodes
        for node_name, node_info in main_nodes.items():
            pos = node_info['pos']
            radius = node_info['radius']
            
            # Node color
            if node_name == 'root':
                node_color = self.colors['root']
            elif node_name in ['capture_base', 'slots']:
                node_color = self.colors['capture_base']
            else:
                node_color = self.colors['overlays']
            
            # Draw shadow
            shadow = plt.Circle((pos[0] + 0.08, pos[1] - 0.08), 
                              radius, 
                              color=self.colors['shadow'], 
                              alpha=0.3, 
                              zorder=4)
            ax_tree.add_patch(shadow)
            
            # Draw node
            node = plt.Circle(pos, radius, 
                            color=node_color,
                            linewidth=2.5,
                            edgecolor='white',
                            alpha=0.95,
                            zorder=5)
            ax_tree.add_patch(node)
            
            # Node label
            ax_tree.text(pos[0], pos[1], node_info['label'],
                       fontsize=8.5, fontweight='bold',
                       color='white',
                       ha='center', va='center', zorder=6)
        
        return main_nodes
    
    def _draw_attribute_connections(self, ax_tree, attribute_positions, source_pos):
        """Draw connections from main nodes to attributes."""
        for attr_info in attribute_positions:
            attr_pos = attr_info['pos']
            edge_color = self.colors['edge_base']
            
            # Draw curved connection
            curve_x, curve_y = self._create_bezier_curve(
                source_pos, attr_pos,
                control_height=0.3
            )
            
            ax_tree.plot(curve_x, curve_y, color=edge_color, 
                       linewidth=1.8, alpha=0.5, 
                       linestyle='-', zorder=2)
    
    def _draw_attribute_node(self, ax_tree, attr_info, attributes, entry_codes, base_radius):
        """Draw an individual attribute node with its entry codes if present."""
        attr = attr_info['attr']
        attr_pos = attr_info['pos']
        is_mandatory = attr_info['is_mandatory']
        
        # Determine node properties
        if is_mandatory:
            node_color = self.colors['mandatory']
            node_radius = 0.65
            border_width = 2.0
            text_color = 'white'
        else:
            node_color = self.colors['optional']
            node_radius = 0.6
            border_width = 1.5
            text_color = 'white'
        
        # Draw node
        node = plt.Circle(attr_pos, node_radius, 
                        color=node_color, 
                        linewidth=border_width,
                        edgecolor='white',
                        alpha=0.95,
                        zorder=4)
        ax_tree.add_patch(node)
        
        # Add subtle shadow
        shadow = plt.Circle((attr_pos[0] + 0.05, attr_pos[1] - 0.05), 
                          node_radius, 
                          color=self.colors['shadow'], 
                          alpha=0.2, 
                          zorder=3)
        ax_tree.add_patch(shadow)
        
        # Prepare text label
        attr_type = attributes.get(attr, 'Text')[:3]
        label = self._create_attribute_label(attr, attr_type)
        
        # Draw text
        font_size = 7.0 if is_mandatory else 6.5
        ax_tree.text(attr_pos[0], attr_pos[1], label,
                   fontsize=font_size, fontweight='bold',
                   color=text_color,
                   ha='center', va='center', zorder=5)
        
        # Add entry codes if present
        if attr in entry_codes:
            self._draw_entry_code(ax_tree, attr_info, attr_pos, entry_codes[attr], 
                                base_radius, center_x=0, center_y=0)
    
    def _create_attribute_label(self, attr_name, attr_type):
        """Create formatted label for attribute nodes."""
        if '_' in attr_name:
            parts = attr_name.split('_')
            if len(parts) >= 2:
                line1 = parts[0]
                remaining = '_'.join(parts[1:])
                if len(remaining) > 8:
                    line2 = remaining[:6] + '..'
                else:
                    line2 = remaining
                return f"{line1}_{line2}\n({attr_type})"
        
        # Single word attribute
        if len(attr_name) > 10:
            return f"{attr_name[:8]}..\n({attr_type})"
        return f"{attr_name}\n({attr_type})"
    
    def _draw_entry_code(self, ax_tree, attr_info, attr_pos, entry_vals, 
                        base_radius, center_x=0, center_y=0):
        """Draw entry code box with connecting line."""
        angle = attr_info['angle']
        code_radius = base_radius + 2.2
        code_x = center_x + code_radius * math.cos(angle)
        code_y = center_y + code_radius * math.sin(angle)
        
        # Draw connecting line
        ax_tree.plot([attr_pos[0], code_x], [attr_pos[1], code_y],
                   color=self.colors['entry_code'], alpha=0.5,
                   linewidth=1.2, linestyle='-', zorder=2)
        
        # Draw entry code box
        box_width, box_height = 2.0, 1.2
        box = patches.FancyBboxPatch(
            (code_x - box_width/2, code_y - box_height/2),
            box_width, box_height,
            boxstyle="round,pad=0.1",
            facecolor=self.colors['entry_code'],
            edgecolor='white',
            linewidth=1.2,
            alpha=0.9,
            zorder=4
        )
        ax_tree.add_patch(box)
        
        # Create entry code text
        if len(entry_vals) > 2:
            code_text = f"{self._truncate_text(str(entry_vals[0]), 8)}\n" \
                       f"{self._truncate_text(str(entry_vals[1]), 8)}\n..."
        else:
            code_lines = [self._truncate_text(str(v), 10) for v in entry_vals]
            code_text = "\n".join(code_lines)
        
        # Add text
        font_size = 5.5 if len(code_text) > 15 else 6.0
        ax_tree.text(code_x, code_y, code_text,
                   fontsize=font_size, fontweight='bold',
                   color=self.colors['text_dark'],
                   ha='center', va='center', zorder=5)
    
    def _add_tree_title(self, ax_tree, schema_name, total_attrs, mandatory, optional, 
                       center_x=0, center_y=0, base_radius=8):
        """Add title and subtitle to the tree diagram."""
        # Title
        title_text = f"{schema_name.upper()}"
        ax_tree.text(center_x, center_y + base_radius + 2.1, title_text,
                   fontsize=16, fontweight='bold',
                   color=self.colors['text_dark'],
                   ha='center', va='center',
                   zorder=8)
    
    def _setup_info_panel(self, ax_info):
        """Setup the info panel background and boundaries."""
        ax_info.set_xlim(0, 1)
        ax_info.set_ylim(0, 1)
        
        # Create light background panel
        info_bg = patches.FancyBboxPatch((0.02, 0.02), 0.96, 0.96,
                                       boxstyle="round,pad=0.02",
                                       facecolor=self.colors['legend_bg'],
                                       edgecolor=self.colors['border'],
                                       linewidth=1.5,
                                       alpha=0.95,
                                       zorder=1)
        ax_info.add_patch(info_bg)
        
        # Panel title
        ax_info.text(0.5, 0.96, "📊 SCHEMA STATISTICS", 
                   fontsize=13, fontweight='bold',
                   color=self.colors['text_dark'],
                   ha='center', va='center', zorder=3)
    
    def _add_legend(self, ax_info, start_y=0.91):
            """Add visual legend and return the next available Y-position."""
            legend_items = [
                (self.colors['mandatory'], "● Mandatory Attribute"),
                (self.colors['optional'], "● Optional Attribute"),
                (self.colors['entry_code'], "■ Entry Codes"),
            ]
            
            current_y = start_y
            spacing = 0.045

            for i, (color, label) in enumerate(legend_items):
                current_y = start_y - i * spacing
                if '●' in label:
                    # Draw Circle
                    legend_circle = plt.Circle((0.1, current_y), 0.012,
                                            color=color, alpha=0.9, zorder=3)
                    ax_info.add_patch(legend_circle)
                elif '■' in label:
                    # Draw Square
                    legend_rect = patches.Rectangle((0.088, current_y - 0.01), 0.024, 0.024,
                                                color=color, alpha=0.9, zorder=3)
                    ax_info.add_patch(legend_rect)
                
                label_text = label.replace('●', '').replace('■', '').strip()
                ax_info.text(0.14, current_y, label_text,
                        fontsize=9, color=self.colors['text_dark'],
                        ha='left', va='center', zorder=3)
            
            # Calculate divider position
            divider_y = current_y - 0.04
            
            ax_info.plot([0.1, 0.9], [divider_y, divider_y], 
                    color=self.colors['border'], 
                    alpha=0.7, 
                    linewidth=1, zorder=3,
                    linestyle='--')
            
            return divider_y - 0.04

    def _add_summary_statistics(self, ax_info, data, start_y=0.72):
        """Add summary statistics section to info panel."""
        # Section title
        ax_info.text(0.1, start_y, "📈 ATTRIBUTE SUMMARY",
                   fontsize=10, fontweight='bold',
                   color=self.colors['text_dark'],
                   ha='left', va='center', zorder=3)
        
        # Calculate percentages
        total_attrs = data['total_attrs']
        mandatory_pct = (data['mandatory']/total_attrs*100) if total_attrs > 0 else 0
        optional_pct = (data['optional']/total_attrs*100) if total_attrs > 0 else 0
        
        # Statistics items
        stats_items = [
            (f"Total Attributes", f"{total_attrs}"),
            (f"Mandatory Attributes", f"{data['mandatory']} ({mandatory_pct:.0f}%)"),
            (f"Optional Attributes", f"{data['optional']} ({optional_pct:.0f}%)"),
            ("", ""),
            (f"Entry Codes", f"{data['entry_code_count']} attributes"),
        ]
        
        # Draw statistics
        for i, (label, value) in enumerate(stats_items):
            y_pos = start_y - (i + 1) * 0.04
            if not label:
                continue
                
            if '🏷️' in label or label == "Schema Info":
                ax_info.text(0.1, y_pos, label,
                           fontsize=9, fontweight='bold',
                           color=self.colors['capture_base'],
                           ha='left', va='center', zorder=3)
            else:
                ax_info.text(0.1, y_pos, label,
                           fontsize=8.5, color=self.colors['text_dark'],
                           ha='left', va='center', zorder=3)
            
            if value:
                if 'Mandatory' in label:
                    value_color = self.colors['mandatory']
                elif 'Optional' in label:
                    value_color = self.colors['optional']
                else:
                    value_color = self.colors['text_dark']
                
                ax_info.text(0.85, y_pos, value,
                           fontsize=8.5, fontweight='bold',
                           color=value_color,
                           ha='right', va='center', zorder=3)
        
        return y_pos - 0.05

    def _add_data_type_distribution(self, ax_info, data, start_y=0.45):
        """Add data type distribution section to info panel."""
        ax_info.text(0.1, start_y, "📊 DATA TYPE DISTRIBUTION",
                   fontsize=10, fontweight='bold',
                   color=self.colors['text_dark'],
                   ha='left', va='center', zorder=3)
        
        # Data type stats
        data_type_stats = [
            (f"Text Attributes", f"{data['text_attrs']}"),
            (f"Numeric Attributes", f"{data['numeric_attrs']}"),
            (f"Boolean Attributes", f"{data['boolean_attrs']}"),
            (f"DateTime Attributes", f"{data['datetime_attrs']}"),
        ]
        
        # Draw data types with colored dots
        for i, (label, value) in enumerate(data_type_stats):
            y_pos = start_y - (i + 1) * 0.038
            
            # Determine dot color
            if 'Text' in label:
                dot_color = self.colors['optional']
            elif 'Numeric' in label:
                dot_color = self.colors['mandatory']
            elif 'Boolean' in label:
                dot_color = '#7B1FA2'  # Purple
            else:
                dot_color = '#0097A7'  # Teal
            
            # Draw dot
            dot = plt.Circle((0.11, y_pos), 0.006,
                           color=dot_color, alpha=0.8, zorder=3)
            ax_info.add_patch(dot)
            
            # Draw labels
            ax_info.text(0.13, y_pos, label,
                       fontsize=8, color=self.colors['text_dark'],
                       ha='left', va='center', zorder=3)
            ax_info.text(0.85, y_pos, value,
                       fontsize=8, fontweight='bold',
                       color=dot_color,
                       ha='right', va='center', zorder=3)
        
        # Add percentage bars
        self._add_percentage_bars(ax_info, data, start_y - 5 * 0.038)
    
    def _add_percentage_bars(self, ax_info, data, start_y):
        """Add percentage visualization bars to info panel."""
        total_attrs = data['total_attrs']
        if total_attrs <= 0:
            return
            
        ax_info.text(0.1, start_y, "Type Percentages:",
                   fontsize=8, fontweight='bold',
                   color=self.colors['text_dark'],
                   ha='left', va='center', zorder=3)
        
        # Calculate percentages
        percentages = {
            'Text': (data['text_attrs'] / total_attrs * 100),
            'Numeric': (data['numeric_attrs'] / total_attrs * 100),
            'Boolean': (data['boolean_attrs'] / total_attrs * 100),
            'DateTime': (data['datetime_attrs'] / total_attrs * 100)
        }
        
        # Show top 2 percentages
        sorted_percentages = sorted(percentages.items(), key=lambda x: x[1], reverse=True)
        for i, (dtype, pct) in enumerate(sorted_percentages[:2]):
            y_pos = start_y - (i + 1) * 0.035
            bar_width = 0.6 * (pct / 100)
            
            # Draw bar
            bar_color = self.colors['optional'] if dtype == 'Text' else self.colors['mandatory']
            bar = patches.Rectangle((0.13, y_pos - 0.01), bar_width, 0.02,
                                  color=bar_color,
                                  alpha=0.6, zorder=3)
            ax_info.add_patch(bar)
            
            # Draw labels
            ax_info.text(0.13, y_pos, f"{dtype}:",
                       fontsize=7.5, color=self.colors['text_dark'],
                       ha='left', va='center', zorder=4)
            ax_info.text(0.85, y_pos, f"{pct:.0f}%",
                       fontsize=7.5, fontweight='bold',
                       color=self.colors['text_dark'],
                       ha='right', va='center', zorder=4)
    
    def _add_footer(self, ax_info):
        """Add footer with timestamp to info panel."""
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
        
        # Footer background
        footer_bg = patches.FancyBboxPatch(
            (0.1, 0.02),
            0.8, 0.04,
            boxstyle="round,pad=0.01",
            facecolor=self.colors['background'],
            edgecolor=self.colors['border'],
            linewidth=1,
            alpha=0.8,
            zorder=3
        )
        ax_info.add_patch(footer_bg)
        
        # Footer text
        ax_info.text(0.5, 0.04, f"Generated: {timestamp}",
                   fontsize=7, color=self.colors['text_dark'],
                   ha='center', va='center', zorder=4,
                   alpha=0.7)
    
    def _create_text_summary(self, data, conformance):
        """Create detailed text summary of the schema."""
        total_attrs = data['total_attrs']
        mandatory_list = [a for a, c in conformance.items() if c == 'M']
        
        # Calculate percentages
        text_pct = (data['text_attrs']/total_attrs*100) if total_attrs > 0 else 0
        numeric_pct = (data['numeric_attrs']/total_attrs*100) if total_attrs > 0 else 0
        boolean_pct = (data['boolean_attrs']/total_attrs*100) if total_attrs > 0 else 0
        datetime_pct = (data['datetime_attrs']/total_attrs*100) if total_attrs > 0 else 0
        mandatory_pct = (data['mandatory']/total_attrs*100) if total_attrs > 0 else 0
        optional_pct = (data['optional']/total_attrs*100) if total_attrs > 0 else 0
        
        overlay_stat = f"\n  • Overlay Types: {data['overlay_types']}" if data.get('overlay_types', 0) > 0 else ""
        
        summary = f"""SCHEMA: {data['schema_name']}
TOTAL ATTRIBUTES: {total_attrs}
  • Mandatory: {data['mandatory']} ({mandatory_pct:.0f}%)
  • Optional: {data['optional']} ({optional_pct:.0f}%)

DATA TYPE DISTRIBUTION:
  • Text: {data['text_attrs']} ({text_pct:.0f}%)
  • Numeric: {data['numeric_attrs']} ({numeric_pct:.0f}%)
  • Boolean: {data['boolean_attrs']} ({boolean_pct:.0f}%)
  • DateTime: {data['datetime_attrs']} ({datetime_pct:.0f}%)

ADDITIONAL STATS:
  • Entry Codes: {data['entry_code_count']} attributes{overlay_stat}

MANDATORY ATTRIBUTES: {', '.join(sorted(mandatory_list))}

Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}"""
        
        return summary
    
    def _render_to_base64(self, fig):
        """Render figure to base64 encoded PNG."""
        buf = BytesIO()
        fig.savefig(buf, format='png', dpi=200, bbox_inches='tight',
                  facecolor=self.colors['background'],
                  edgecolor='none',
                  pad_inches=0.2,
                  transparent=False)
        buf.seek(0)
        
        img_base64 = base64.b64encode(buf.read()).decode('utf-8')
        plt.close(fig)
        
        return img_base64
    
    def create_tree_diagram(self, schema_data: dict) -> Tuple[str, str, int, int, int]:
        """Main method to create the tree diagram visualization."""
        try:
            # 1. Extract and process data
            extracted_data = self._extract_schema_data(schema_data)
            schema_format = extracted_data.get('schema_format', 'OCA')
            
            attributes = extracted_data['attributes']
            conformance = extracted_data['conformance']
            entry_codes = extracted_data['entry_codes']
            ordering = extracted_data['ordering']
            
            # 2. Setup figure and layout
            fig, ax_tree, ax_info = self._setup_figure_layout()
            
            # 3. Create tree diagram
            center_x, center_y = 0, 0
            
            # Draw main structure
            main_nodes = self._draw_main_nodes(ax_tree, center_x, center_y, schema_format)
            
            # Get attributes to display
            sample_attrs = self._get_display_attributes(attributes, conformance, ordering, 16)
            
            # Calculate attribute positions
            attribute_positions, base_radius = self._calculate_attribute_positions(
                sample_attrs, conformance, center_x, center_y
            )
            
            # Draw connections from base to attributes
            source_pos = main_nodes['slots']['pos'] if schema_format == 'LinkML' else main_nodes['capture_base']['pos']
            self._draw_attribute_connections(
                ax_tree, attribute_positions, source_pos
            )
            
            # Draw attribute nodes
            for attr_info in attribute_positions:
                self._draw_attribute_node(
                    ax_tree, attr_info, attributes, entry_codes, base_radius
                )
            
            # Add title
            self._add_tree_title(
                ax_tree, extracted_data['schema_name'],
                extracted_data['total_attrs'], extracted_data['mandatory'], 
                extracted_data['optional'], center_x, center_y, base_radius
            )
            
            # Set tree bounds
            padding = 2
            ax_tree.set_xlim(center_x - base_radius - padding, center_x + base_radius + 4)
            ax_tree.set_ylim(center_y - base_radius - padding, center_y + base_radius + padding)
            
            # 4. Create info panel
            self._setup_info_panel(ax_info)
            summary_y = self._add_legend(ax_info)
            self._add_summary_statistics(ax_info, extracted_data, start_y=summary_y)
            self._add_data_type_distribution(ax_info, extracted_data)
            
            # 5. Render and create output
            plt.tight_layout(pad=1.0)
            fig.canvas.draw()
            
            img_base64 = self._render_to_base64(fig)
            text_summary = self._create_text_summary(extracted_data, conformance)
            
            return (img_base64, text_summary, 
                    extracted_data['total_attrs'], 
                    extracted_data['mandatory'], 
                    extracted_data['optional'])
            
        except Exception as e:
            print(f"🎨 Enhanced Visualization Error: {e}")
            import traceback
            traceback.print_exc()
            return None, "", 0, 0, 0