"""
Main entry point for the business capabilities builder application.
"""

import pandas as pd
from dataclasses import dataclass
from typing import Optional
import graphviz
import re
import subprocess
import os
import urllib.request
from pathlib import Path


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

def ensure_plantuml_jar():
    """
    Ensure PlantUML JAR file is available. Download if not present.
    
    Returns:
        str: Path to the PlantUML JAR file
    """
    jar_path = Path("plantuml.jar")
    
    if not jar_path.exists():
        print("PlantUML JAR not found. Downloading...")
        try:
            # Download PlantUML JAR from official GitHub releases
            url = "https://github.com/plantuml/plantuml/releases/download/v1.2024.8/plantuml-1.2024.8.jar"
            urllib.request.urlretrieve(url, jar_path)
            print(f"Downloaded PlantUML JAR to {jar_path}")
        except Exception as e:
            print(f"Error downloading PlantUML JAR: {e}")
            return None
    
    return str(jar_path)

def generate_image_from_puml(puml_file: str, output_format: str = "png"):
    """
    Generate an image file from a PlantUML file using Java.
    
    Args:
        puml_file: Path to the .puml file
        output_format: Output format (png, svg, etc.)
    """
    jar_path = ensure_plantuml_jar()
    if not jar_path:
        print("Could not obtain PlantUML JAR file")
        return False
    
    try:
        # Run PlantUML to generate the image
        cmd = ["java", "-jar", jar_path, f"-t{output_format}", puml_file]
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=os.getcwd())
        
        if result.returncode == 0:
            # Get the expected output filename
            puml_path = Path(puml_file)
            output_file = puml_path.with_suffix(f'.{output_format}')
            print(f"Generated {output_format.upper()} image: {output_file}")
            return True
        else:
            print(f"Error generating image from {puml_file}:")
            print(result.stderr)
            return False
    except Exception as e:
        print(f"Error running PlantUML: {e}")
        return False

def render_capability_wbs(capability: BusinessCapability, output_filename: str):
    """
    Render a business capability tree as a PlantUML WBS (Work Breakdown Structure) diagram.
    Uses Creole syntax to display both name and description.
    Also generates PNG and SVG images from the PlantUML file.
    
    Args:
        capability: The root business capability to render
        output_filename: The name of the output file (without extension)
    """
    
    def escape_creole(text: str) -> str:
        """Escape special characters for Creole markup."""
        if not text or pd.isna(text):
            return ""
        # Escape characters that have special meaning in Creole
        return str(text).replace('**', '\\*\\*').replace('//', '\\/\\/').replace('__', '\\_\\_')
    
    def generate_wbs_node(cap: BusinessCapability, depth: int = 0) -> str:
        """Recursively generate WBS nodes with proper indentation."""
        indent = "*" * (depth + 1)
        
        # Create the node label with name and description using Creole
        escaped_name = escape_creole(cap.name)
        
        if cap.description and pd.notna(cap.description):
            escaped_description = escape_creole(cap.description)
            # Use Creole syntax: ** for bold name, // for italic description
            node_label = f"**{escaped_name}**\\n//{escaped_description}//"
        else:
            node_label = f"**{escaped_name}**"
        
        # Start with the current node
        result = f"{indent} {node_label}\n"
        
        # Add children recursively
        for child in cap.children:
            result += generate_wbs_node(child, depth + 1)
        
        return result
    
    # Generate the PlantUML WBS content
    plantuml_content = "@startwbs\n"
    plantuml_content += "!theme plain\n\n"
    plantuml_content += "<style>\n"
    plantuml_content += "node {\n"
    plantuml_content += "    Padding 12\n"
    plantuml_content += "    Margin 15\n"
    plantuml_content += "    BackgroundColor #e3f2fd\n"
    plantuml_content += "    MaximumWidth 200\n"
    plantuml_content += "    MinimumWidth 250\n"
    plantuml_content += "    Shadowing 3.0\n"
    plantuml_content += "}\n\n"
    plantuml_content += "rootNode {\n"
    plantuml_content += "    BackgroundColor #164b73\n"
    plantuml_content += "    FontColor white\n"
    plantuml_content += "    LineThickness 1.0\n"
    plantuml_content += "    Shadowing 3.0\n"
    plantuml_content += "    MaximumWidth 400\n"
    plantuml_content += "}\n"
    plantuml_content += "</style>\n\n"
    
    # Add the capability hierarchy
    plantuml_content += generate_wbs_node(capability)
    
    plantuml_content += "@endwbs\n"
    
    # Write to file
    puml_filename = f"{output_filename}.puml"
    try:
        with open(puml_filename, "w", encoding="utf-8") as f:
            f.write(plantuml_content)
        print(f"Generated PlantUML WBS to {puml_filename}")
        
        # Generate PNG and SVG images from the PlantUML file
        print(f"Generating images for {puml_filename}...")
        generate_image_from_puml(puml_filename, "png")
        
        #generate_image_from_puml(puml_filename, "svg")
        
    except Exception as e:
        print(f"Error generating PlantUML WBS: {e}")

def main():
    print("Welcome to the Business Capabilities Builder!")
    
    # Read and parse business capabilities
    capabilities = read_business_capabilities('data/private_converted.csv')    
    #display_capabilities(capabilities)
    
    # Render each top-level capability tree to an image
    #print("\nRendering capability trees...")
    #for capability in capabilities:
        # Create filename from capability name
    #    filename = re.sub(r'[^a-zA-Z0-9]', '_', capability.name).lower()
    #    render_capability_tree(capability, f'output/{filename}')
    
    # Render each top-level capability as PlantUML WBS
    print("\nGenerating PlantUML WBS diagrams...")
    for capability in capabilities:
        # Create filename from capability name
        filename = re.sub(r'[^a-zA-Z0-9]', '_', capability.name).lower()
        render_capability_wbs(capability, f'output/{filename}_wbs')

if __name__ == "__main__":
    main()
