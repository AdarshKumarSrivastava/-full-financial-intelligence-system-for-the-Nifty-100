import pandas as pd
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def extract_from_excel(input_dir, output_dir):
    """
    Reads Excel files from input_dir and extracts data into CSV files in output_dir.
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    files_mapping = {
        'companies.xlsx': 'companies',
        'analysis.xlsx': 'analysis',
        'balancesheet.xlsx': 'balancesheet',
        'profitandloss.xlsx': 'profitandloss',
        'cashflow.xlsx': 'cashflow',
        'prosandcons.xlsx': 'prosandcons',
        'documents.xlsx': 'documents'
    }

    for excel_file, table_name in files_mapping.items():
        file_path = os.path.join(input_dir, excel_file)
        if not os.path.exists(file_path):
            logging.warning(f"File not found: {file_path}")
            continue

        logging.info(f"Processing {excel_file}...")
        try:
            # Read excel, skipping the first row (metadata)
            df = pd.read_excel(file_path, header=1)
            
            # Rename 'id' to 'symbol' in companies
            if table_name == 'companies' and 'id' in df.columns:
                df = df.rename(columns={'id': 'symbol'})
            
            # Rename 'company_id' to 'symbol' in other tables
            if 'company_id' in df.columns:
                df = df.rename(columns={'company_id': 'symbol'})
            
            # Save to CSV
            output_path = os.path.join(output_dir, f"{table_name}.csv")
            df.to_csv(output_path, index=False)
            logging.info(f"Extracted {len(df)} rows for '{table_name}' to {output_path}")
            
        except Exception as e:
            logging.error(f"Error processing {excel_file}: {e}")

if __name__ == "__main__":
    INPUT_DIR = "n100/n100"
    OUTPUT_RAW_DIR = "data/raw"
    
    extract_from_excel(INPUT_DIR, OUTPUT_RAW_DIR)
