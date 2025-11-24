#!/usr/bin/env python3
"""
CSV Converter Script

This script reads data/private.csv and creates a new CSV file where:
- All columns are copied as-is except the last column
- For the last column (Parent): if it contains a '/' character, 
  split by '/' and keep only the last segment
"""

import csv
import os


def convert_csv(input_file, output_file):
    """
    Convert CSV file by processing the last column.
    
    Args:
        input_file (str): Path to input CSV file
        output_file (str): Path to output CSV file
    """
    with open(input_file, 'r', encoding='utf-8') as infile:
        with open(output_file, 'w', encoding='utf-8', newline='') as outfile:
            # Use semicolon as delimiter based on the file format
            reader = csv.reader(infile, delimiter=';')
            writer = csv.writer(outfile, delimiter=';')
            
            for row in reader:
                if len(row) > 0:
                    # Process all columns except the last one normally
                    processed_row = row[:-1] if len(row) > 1 else []
                    
                    # Process the last column if it exists
                    if len(row) > 0:
                        last_column = row[-1].strip()
                        
                        # If contains '/', split and keep the last segment
                        if '/' in last_column:
                            last_column = last_column.split('/')[-1].strip()
                        
                        processed_row.append(last_column)
                    
                    writer.writerow(processed_row)


def main():
    """Main function to execute the conversion."""
    # Define file paths
    script_dir = os.path.dirname(os.path.abspath(__file__))
    input_file = os.path.join(script_dir, 'data', 'private.csv')
    output_file = os.path.join(script_dir, 'data', 'private_converted.csv')
    
    # Check if input file exists
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' does not exist.")
        return 1
    
    try:
        # Convert the CSV file
        convert_csv(input_file, output_file)
        print(f"Successfully converted '{input_file}' to '{output_file}'")
        
        # Show some statistics
        with open(input_file, 'r', encoding='utf-8') as f:
            input_lines = sum(1 for _ in f)
        
        with open(output_file, 'r', encoding='utf-8') as f:
            output_lines = sum(1 for _ in f)
        
        print(f"Input file: {input_lines} rows")
        print(f"Output file: {output_lines} rows")
        
        return 0
        
    except Exception as e:
        print(f"Error during conversion: {e}")
        return 1


if __name__ == "__main__":
    exit(main())