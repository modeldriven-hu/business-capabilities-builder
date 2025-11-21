"""
Main entry point for the business capabilities builder application.
"""

import pandas as pd
from dataclasses import dataclass
from typing import Optional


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
    df = pd.read_csv(csv_path)
    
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

def main():
    print("Welcome to the Business Capabilities Builder!")
    
    # Read and parse business capabilities
    capabilities = read_business_capabilities('data/test.csv')    
    display_capabilities(capabilities)

if __name__ == "__main__":
    main()
