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
    parent: Optional['BusinessCapability'] = None

    def __repr__(self):
        parent_str = f", parent='{self.parent.name}'" if self.parent else ""
        return f"BusinessCapability(name='{self.name}'{parent_str})"


def read_business_capabilities(csv_path: str) -> list[BusinessCapability]:
    """
    Read business capabilities from a CSV file and parse them into a list.
    
    Args:
        csv_path: Path to the CSV file
        
    Returns:
        List of BusinessCapability objects with parent relationships established
    """
    df = pd.read_csv(csv_path)
    
    # First pass: create all capabilities without parent references
    capabilities_dict = {}
    for _, row in df.iterrows():
        capability = BusinessCapability(
            name=row['Name'],
            description=row['Description'],
            parent=None
        )
        capabilities_dict[row['Name']] = capability
    
    # Second pass: establish parent relationships
    for _, row in df.iterrows():
        if pd.notna(row['Parent']) and row['Parent'] in capabilities_dict:
            capabilities_dict[row['Name']].parent = capabilities_dict[row['Parent']]
    
    return list(capabilities_dict.values())

def display_capabilities(capabilities):
    """Display business capabilities in a tree format."""
    print(f"\nLoaded {len(capabilities)} business capabilities:\n")
    
    # Find root capabilities (those without parents)
    roots = [cap for cap in capabilities if cap.parent is None]
    
    # Build a children map for efficient lookup
    children_map = {}
    for cap in capabilities:
        if cap.parent:
            parent_name = cap.parent.name
            if parent_name not in children_map:
                children_map[parent_name] = []
            children_map[parent_name].append(cap)
    
    def print_tree(capability, prefix="", is_last=True):
        """Recursively print the tree structure."""
        # Print current capability
        connector = "└── " if is_last else "├── "
        print(f"{prefix}{connector}{capability.name}")
        
        # Get children of current capability
        children = children_map.get(capability.name, [])
        
        # Print children
        for i, child in enumerate(children):
            is_last_child = (i == len(children) - 1)
            extension = "    " if is_last else "│   "
            print_tree(child, prefix + extension, is_last_child)
    
    # Print each root and its descendants
    for i, root in enumerate(roots):
        is_last_root = (i == len(roots) - 1)
        print_tree(root, "", is_last_root)

def main():
    print("Welcome to the Business Capabilities Builder!")
    
    # Read and parse business capabilities
    capabilities = read_business_capabilities('data/test.csv')    
    display_capabilities(capabilities)

if __name__ == "__main__":
    main()
