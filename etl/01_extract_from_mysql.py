import re
import pandas as pd
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def extract_tables_from_sql(sql_file_path, output_dir):
    """
    Parses a SQL dump file and extracts data for specified tables into CSV files.
    """
    if not os.path.exists(sql_file_path):
        logging.error(f"SQL file not found: {sql_file_path}")
        return

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Define the tables we are looking for
    tables = [
        'companies', 
        'analysis', 
        'balancesheet', 
        'profitandloss', 
        'cashflow', 
        'prosandcons', 
        'documents'
    ]
    
    table_data = {table: [] for table in tables}
    
    logging.info(f"Reading SQL file: {sql_file_path}")
    
    # Regex to find INSERT INTO statements
    # Pattern matches: INSERT INTO `table_name` VALUES (v1, v2, ...), (v3, v4, ...);
    insert_pattern = re.compile(r"INSERT INTO `?(\w+)`? VALUES\s*(.*?);", re.DOTALL | re.IGNORECASE)
    
    with open(sql_file_path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
        
        matches = insert_pattern.finditer(content)
        for match in matches:
            table_name = match.group(1).lower()
            if table_name in table_data:
                values_str = match.group(2)
                
                # Split values by finding row boundaries: ),(
                # We use a lookahead/lookbehind to avoid splitting inside strings
                rows = re.split(r"\s*\)\s*,\s*\(\s*", values_str.strip()[1:-1])
                
                for row in rows:
                    # Parse individual columns (CSV-like parsing for SQL values)
                    # Handles: 'string', 123, NULL, 'escaped\' quote'
                    row_values = []
                    # Simple regex to split by comma but respect quotes
                    # This is a bit complex for regex, so we use a simpler split and clean approach
                    items = re.findall(r"'((?:''|\\'|[^'])*)'|(\d+\.?\d*)|(NULL)", row)
                    
                    for item in items:
                        if item[0]: # String
                            val = item[0].replace("''", "'").replace("\\'", "'")
                            row_values.append(val)
                        elif item[1]: # Number
                            row_values.append(item[1])
                        elif item[2]: # NULL
                            row_values.append(None)
                    
                    if row_values:
                        table_data[table_name].append(row_values)

    # Save each table to CSV
    for table, data in table_data.items():
        if data:
            df = pd.DataFrame(data)
            output_path = os.path.join(output_dir, f"{table}.csv")
            df.to_csv(output_path, index=False)
            logging.info(f"Extracted {len(df)} rows for table '{table}' to {output_path}")
        else:
            logging.warning(f"No data found for table '{table}'")

if __name__ == "__main__":
    SQL_FILE = "scriptticker.sql"  # Expecting this in the root or current dir
    OUTPUT_RAW_DIR = "data/raw"
    
    extract_tables_from_sql(SQL_FILE, OUTPUT_RAW_DIR)
