"""
Main entry point for the business capabilities builder application.
"""

import pandas as pd
from dataclasses import dataclass
from typing import Optional
import graphviz
import re


@dataclass
class BusinessCapability:
    """Represents a business capability with its properties."""
    name: str
    description: str
    children: list['BusinessCapability'] = None

    def __post_init__(self):
        if self.children is None:
            self.children = []

    def __repr__(self):
        children_str = f", children={len(self.children)}" if self.children else ""
        return f"BusinessCapability(name='{self.name}'{children_str})"


def read_business_capabilities(csv_path: str) -> list[BusinessCapability]:
    """
    Read business capabilities from a CSV file and parse them into a hierarchical structure.
    
    Args:
        csv_path: Path to the CSV file
        
    Returns:
        List of top-level BusinessCapability objects with their children hierarchically organized
    """
    df = pd.read_csv(csv_path, sep=';')
    
    # First pass: create all capabilities without children references
    capabilities_dict = {}
    for _, row in df.iterrows():
        capability = BusinessCapability(
            name=row['Name'],
            description=row['Description']
        )
        capabilities_dict[row['Name']] = capability
    
    # Second pass: establish parent-child relationships
    root_capabilities = []
    for _, row in df.iterrows():
        capability = capabilities_dict[row['Name']]
        if pd.notna(row['Parent']) and row['Parent'] in capabilities_dict:
            # Add this capability as a child of its parent
            parent = capabilities_dict[row['Parent']]
            parent.children.append(capability)
        else:
            # No parent means this is a root capability
            root_capabilities.append(capability)
    
    return root_capabilities

def display_capabilities(capabilities):
    """Display business capabilities in a tree format."""
    print(f"\nLoaded {len(capabilities)} top-level business capabilities:\n")
    
    def print_tree(capability, prefix="", is_last=True):
        """Recursively print the tree structure."""
        # Print current capability
        connector = "└── " if is_last else "├── "
        print(f"{prefix}{connector}{capability.name}")
        
        # Print children
        for i, child in enumerate(capability.children):
            is_last_child = (i == len(capability.children) - 1)
            extension = "    " if is_last else "│   "
            print_tree(child, prefix + extension, is_last_child)
    
    # Print each root and its descendants
    for i, root in enumerate(capabilities):
        is_last_root = (i == len(capabilities) - 1)
        print_tree(root, "", is_last_root)

def render_capability_tree(capability: BusinessCapability, output_filename: str):
    """
    Render a business capability tree as a Graphviz image.
    
    Args:
        capability: The root business capability to render
        output_filename: The name of the output file (without extension)
    """
    # Create a new directed graph
    dot = graphviz.Digraph('capabilities', format='png')
    
    # Set graph attributes
    dot.attr('graph', rankdir='TB')
    dot.attr('node', shape='box', style='filled', 
             fontname='Helvetica')
    
    # Helper function to create a safe node ID from name
    def get_node_id(name: str) -> str:
        # Replace spaces and special characters with underscores
        return re.sub(r'[^a-zA-Z0-9]', '_', name).upper()
    
    # Helper function to calculate depth of a capability
    def get_depth(cap: BusinessCapability, depth: int = 0) -> int:
        if not cap.children:
            return depth
        return max(get_depth(child, depth + 1) for child in cap.children)
    
    # Helper function to get color based on depth
    def get_node_color(depth: int) -> tuple:
        if depth == 0:
            # L1: Dark blue background
            return ('#164B73', '#164B73', 'white')
        else:
            # L2+: Light blue background
            return ('#E3F2FD', '#164B73', '#000000')
    
    # Recursive function to add nodes and edges
    def add_nodes_and_edges(cap: BusinessCapability, depth: int = 0):
        node_id = get_node_id(cap.name)
        fillcolor, color, fontcolor = get_node_color(depth)
        
        # Create label with name and description
        # HTML escape the name to handle special characters
        escaped_name = cap.name.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&#39;')

        escaped_description = ""

        if (cap.description and pd.notna(cap.description)):
            escaped_description = cap.description.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&#39;')
        
        label = f'''<
            <table border="0" cellborder="0" cellspacing="0">
            <tr>
             <td><b>{escaped_name}</b></td>
            </tr>
            <tr>
            <td><FONT POINT-SIZE="10">{escaped_description}</FONT></td>
            </tr>
            </table>
        >'''
        
        # Add node with styling
        dot.node(node_id, label=label, fillcolor=fillcolor, 
                color=color, fontcolor=fontcolor)
        
        # Add edges to children
        for child in cap.children:
            child_id = get_node_id(child.name)
            dot.edge(node_id, child_id)
            add_nodes_and_edges(child, depth + 1)
    
    # Build the graph starting from the root capability
    add_nodes_and_edges(capability)
    
    # Render to file
    try:
        dot.render(output_filename, cleanup=False)
        print(f"Rendered capability tree to {output_filename}.png")
    except Exception as e:
        print(f"Error rendering graph: {e}")

def main():
    print("Welcome to the Business Capabilities Builder!")
    
    # Read and parse business capabilities
    capabilities = read_business_capabilities('data/private_converted.csv')    
    display_capabilities(capabilities)
    
    # Render each top-level capability tree to an image
    print("\nRendering capability trees...")
    for capability in capabilities:
        # Create filename from capability name
        filename = re.sub(r'[^a-zA-Z0-9]', '_', capability.name).lower()
        render_capability_tree(capability, f'output/{filename}')

if __name__ == "__main__":
    main()
