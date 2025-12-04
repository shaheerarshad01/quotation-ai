import pandas as pd
import numpy as np
from pathlib import Path
import os

def read_file(file_path):
    """
    Read a file based on its extension (.xlsx, .xls, .csv).
    
    Parameters:
    file_path (str): Path to the file
    
    Returns:
    pandas.DataFrame: Loaded dataframe
    """
    file_extension = os.path.splitext(file_path.lower())[1]
    
    try:
        if file_extension == '.csv':
            # Try different encodings and separators for CSV files
            try:
                df = pd.read_csv(file_path, encoding='utf-8')
            except UnicodeDecodeError:
                try:
                    df = pd.read_csv(file_path, encoding='latin-1')
                except UnicodeDecodeError:
                    df = pd.read_csv(file_path, encoding='cp1252')
            
            # If comma doesn't work, try semicolon separator
            if len(df.columns) == 1:
                try:
                    df = pd.read_csv(file_path, sep=';', encoding='utf-8')
                except:
                    pass
                    
        elif file_extension in ['.xlsx', '.xls']:
            # For Excel files, try to read the first sheet
            df = pd.read_excel(file_path, engine='openpyxl' if file_extension == '.xlsx' else 'xlrd')
        else:
            raise ValueError(f"Unsupported file format: {file_extension}. Supported formats: .xlsx, .xls, .csv")
        
        print(f"Successfully read {file_path} ({file_extension}) - Shape: {df.shape}")
        return df
        
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        raise

def combine_files_from_list(file_list, output_path=None, output_format='xlsx'):
    """
    Combine files from a list with success status tracking.
    This is the main function for handling your specific use case.
    
    Parameters:
    file_list (list): List of dictionaries with format:
                     [{"success": True/False, "output_file_path": "path/to/file.ext"}, ...]
    output_path (str, optional): Path for combined output file
    output_format (str): Output format - 'xlsx', 'csv', or 'xls'
    
    Returns:
    dict: {"success": True/False, "output_file_path": path or None}
    """
    
    try:
        print("=== COMBINING FILES FROM LIST ===")
        print(f"Input list contains {len(file_list)} entries")
        
        # Filter successful files only
        successful_files = [item for item in file_list if item.get("success", False)]
        failed_files = [item for item in file_list if not item.get("success", False)]
        
        print(f"✓ Successful files: {len(successful_files)}")
        print(f"✗ Failed files (will skip): {len(failed_files)}")
        
        if len(successful_files) < 1:
            print("Error: No successful files to combine")
            return {"success": False, "output_file_path": None}
        
        if len(successful_files) < 2:
            print("Warning: Only one successful file found. Nothing to combine.")
            return {"success": False, "output_file_path": None}
        
        # Extract file paths from successful entries
        file_paths = [item["output_file_path"] for item in successful_files]
        
        print(f"\nFiles to combine:")
        for i, path in enumerate(file_paths, 1):
            print(f"  {i}. {path}")
        
        # Read all successful files
        dataframes = []
        for i, file_path in enumerate(file_paths):
            print(f"\nReading file {i+1}/{len(file_paths)}: {file_path}")
            
            if not os.path.exists(file_path):
                print(f"Warning: File not found: {file_path} - skipping")
                continue
                
            try:
                df = read_file(file_path)
                # Add source file tracking
                file_name = os.path.splitext(os.path.basename(file_path))[0]
                df['source_file'] = file_name
                dataframes.append(df)
                print(f"✓ Added {len(df)} records from {file_name}")
            except Exception as e:
                print(f"✗ Error reading {file_path}: {e} - skipping")
                continue
        
        if len(dataframes) < 2:
            print("Error: Need at least 2 readable files to combine")
            return {"success": False, "output_file_path": None}
        
        # Get all unique columns from all dataframes
        all_columns = set()
        for df in dataframes:
            # Clean column names
            df.columns = df.columns.str.strip()
            all_columns.update(df.columns)
        all_columns = list(all_columns)
        
        print(f"\nFound {len(all_columns)} unique columns across all files")
        
        # Standardize all dataframes to have the same columns
        for i, df in enumerate(dataframes):
            for col in all_columns:
                if col not in df.columns:
                    df[col] = np.nan
            # Reorder columns consistently
            dataframes[i] = df[all_columns]
        
        # Combine all dataframes
        combined_df = pd.concat(dataframes, ignore_index=True, sort=False)
        
        print(f"\n=== COMBINATION RESULTS ===")
        print(f"Combined dataframe shape: {combined_df.shape}")
        print(f"Total records: {len(combined_df)}")
        
        # Show breakdown by source file
        if 'source_file' in combined_df.columns:
            print(f"\nRecords by source file:")
            source_counts = combined_df['source_file'].value_counts()
            for source, count in source_counts.items():
                print(f"  {source}: {count} records")
        

        base_name, ext = os.path.splitext(file_list[0]['output_file_path'])
        # output_file = f"{base_name}_standardized{ext}"

        # Set output path if not provided
        if output_path is None:
            output_path = f'{base_name}_combined_files.{output_format}'
        
        # Save the combined file
        save_result = save_file(combined_df, output_path, output_format)
        if not save_result:
            return {"success": False, "output_file_path": None}
        
        print(f"\n✅ SUCCESS: Combined file saved as {output_path}")
        
        # Display summary statistics
        display_summary_stats(combined_df)
        
        return {"success": True, "output_file_path": output_path}
        
    except Exception as e:
        print(f"❌ ERROR: Failed to combine files: {e}")
        return {"success": False, "output_file_path": None}

def combine_files(file1_path, file2_path, output_path=None, output_format='xlsx'):
    """
    Combine two files with similar structures. Supports .xlsx, .xls, and .csv files.
    
    Parameters:
    file1_path (str): Path to the first file
    file2_path (str): Path to the second file
    output_path (str, optional): Path for the combined output file. 
                                If None, will create 'combined_file.xlsx'
    output_format (str): Output format - 'xlsx', 'csv', or 'xls'
    
    Returns:
    dict: {"success": True/False, "output_file_path": path or None}
    """
    
    try:
        # Read both files
        print("Reading files...")
        df1 = read_file(file1_path)
        df2 = read_file(file2_path)
        
        print(f"File 1 shape: {df1.shape}")
        print(f"File 2 shape: {df2.shape}")
        print(f"File 1 columns: {list(df1.columns)}")
        print(f"File 2 columns: {list(df2.columns)}")
        
        # Clean column names (remove extra spaces, handle special characters)
        df1.columns = df1.columns.str.strip()
        df2.columns = df2.columns.str.strip()
        
        # Get all unique columns from both files
        all_columns = list(set(df1.columns.tolist() + df2.columns.tolist()))
        
        # Add missing columns to each dataframe with NaN values
        for col in all_columns:
            if col not in df1.columns:
                df1[col] = np.nan
                print(f"Added missing column '{col}' to File 1")
            if col not in df2.columns:
                df2[col] = np.nan
                print(f"Added missing column '{col}' to File 2")
        
        # Reorder columns to match
        df1 = df1[all_columns]
        df2 = df2[all_columns]
        
        # Add a source column to track which file each row came from
        file1_name = os.path.splitext(os.path.basename(file1_path))[0]
        file2_name = os.path.splitext(os.path.basename(file2_path))[0]
        df1['source_file'] = file1_name
        df2['source_file'] = file2_name
        
        # Combine the dataframes
        combined_df = pd.concat([df1, df2], ignore_index=True, sort=False)
        
        print(f"\nCombined file shape: {combined_df.shape}")
        print(f"Total records: {len(combined_df)}")
        print(f"Records from File 1: {len(df1)}")
        print(f"Records from File 2: {len(df2)}")
        
        # Save the combined file in the specified format
        if output_path is None:
            output_path = f'combined_file.{output_format}'
        
        save_result = save_file(combined_df, output_path, output_format)
        if not save_result:
            return {"success": False, "output_file_path": None}
        
        print(f"\nCombined file saved as: {output_path}")
        
        # Display summary statistics
        display_summary_stats(combined_df)
        
        return {"success": True, "output_file_path": output_path}
        
    except FileNotFoundError as e:
        print(f"Error: File not found - {e}")
        return {"success": False, "output_file_path": None}
    except Exception as e:
        print(f"Error occurred: {e}")
        return {"success": False, "output_file_path": None}

def save_file(df, output_path, output_format):
    """
    Save dataframe to file in the specified format.
    
    Parameters:
    df (pandas.DataFrame): Dataframe to save
    output_path (str): Output file path
    output_format (str): File format ('xlsx', 'xls', 'csv')
    
    Returns:
    bool: True if successful, False otherwise
    """
    try:
        if output_format.lower() == 'csv':
            df.to_csv(output_path, index=False, encoding='utf-8')
        elif output_format.lower() in ['xlsx', 'xls']:
            # Use openpyxl for .xlsx and xlwt for .xls
            engine = 'openpyxl' if output_format.lower() == 'xlsx' else 'xlwt'
            df.to_excel(output_path, index=False, engine=engine)
        else:
            raise ValueError(f"Unsupported output format: {output_format}")
            
        print(f"File successfully saved in {output_format.upper()} format")
        return True
        
    except Exception as e:
        print(f"Error saving file: {e}")
        # Fallback to CSV if Excel save fails
        if output_format.lower() != 'csv':
            print("Attempting to save as CSV instead...")
            try:
                csv_path = os.path.splitext(output_path)[0] + '.csv'
                df.to_csv(csv_path, index=False, encoding='utf-8')
                print(f"Saved as CSV: {csv_path}")
                return True
            except Exception as csv_error:
                print(f"CSV fallback also failed: {csv_error}")
        return False

def display_summary_stats(df):
    """
    Display summary statistics for the combined dataframe.
    
    Parameters:
    df (pandas.DataFrame): The dataframe to analyze
    """
    print("\n=== SUMMARY STATISTICS ===")
    
    # Common columns to analyze
    columns_to_analyze = ['category', 'relation', 'gender', 'status', 'type']
    
    for col in columns_to_analyze:
        if col in df.columns:
            print(f"\n{col.title()} distribution:")
            value_counts = df[col].value_counts()
            for value, count in value_counts.items():
                print(f"  {value}: {count}")
    
    # Show data types
    print(f"\nData types:")
    for col, dtype in df.dtypes.items():
        if col != 'source_file':  # Skip the source tracking column
            print(f"  {col}: {dtype}")

def detect_file_format(file_path):
    """
    Detect and return the file format based on extension.
    
    Parameters:
    file_path (str): Path to the file
    
    Returns:
    str: File format ('xlsx', 'xls', 'csv', or 'unknown')
    """
    extension = os.path.splitext(file_path.lower())[1]
    format_map = {
        '.xlsx': 'xlsx',
        '.xls': 'xls', 
        '.csv': 'csv'
    }
    return format_map.get(extension, 'unknown')

def analyze_differences(file1_path, file2_path):
    """
    Analyze the structural differences between two files.
    
    Parameters:
    file1_path (str): Path to the first file
    file2_path (str): Path to the second file
    """
    
    try:
        df1 = read_file(file1_path)
        df2 = read_file(file2_path)
        
        print("=== FILE ANALYSIS ===")
        print(f"File 1: {file1_path} ({detect_file_format(file1_path).upper()})")
        print(f"  - Rows: {len(df1)}")
        print(f"  - Columns: {len(df1.columns)}")
        print(f"  - Column names: {list(df1.columns)}")
        
        print(f"\nFile 2: {file2_path} ({detect_file_format(file2_path).upper()})")
        print(f"  - Rows: {len(df2)}")
        print(f"  - Columns: {len(df2.columns)}")
        print(f"  - Column names: {list(df2.columns)}")
        
        # Find column differences
        cols1 = set(df1.columns)
        cols2 = set(df2.columns)
        
        common_cols = cols1.intersection(cols2)
        unique_to_file1 = cols1 - cols2
        unique_to_file2 = cols2 - cols1
        
        print(f"\nCommon columns ({len(common_cols)}): {list(common_cols)}")
        if unique_to_file1:
            print(f"Columns only in File 1 ({len(unique_to_file1)}): {list(unique_to_file1)}")
        if unique_to_file2:
            print(f"Columns only in File 2 ({len(unique_to_file2)}): {list(unique_to_file2)}")
        
        # Check for data type mismatches in common columns
        print(f"\n=== DATA TYPE COMPARISON ===")
        for col in common_cols:
            type1 = df1[col].dtype
            type2 = df2[col].dtype
            if type1 != type2:
                print(f"Column '{col}': File1 ({type1}) vs File2 ({type2})")
        
    except Exception as e:
        print(f"Error analyzing files: {e}")

def combine_multiple_files(file_paths, output_path=None, output_format='xlsx'):
    """
    Combine multiple files (more than 2).
    
    Parameters:
    file_paths (list): List of file paths to combine
    output_path (str, optional): Output file path
    output_format (str): Output format
    
    Returns:
    dict: {"success": True/False, "output_file_path": path or None}
    """
    try:
        if len(file_paths) < 2:
            return {"success": False, "output_file_path": None}
        
        print(f"Combining {len(file_paths)} files...")
        
        # Read all files
        dataframes = []
        for i, file_path in enumerate(file_paths, 1):
            print(f"Reading file {i}/{len(file_paths)}: {file_path}")
            df = read_file(file_path)
            
            # Add source file column
            file_name = os.path.splitext(os.path.basename(file_path))[0]
            df['source_file'] = file_name
            dataframes.append(df)
        
        # Get all unique columns
        all_columns = set()
        for df in dataframes:
            all_columns.update(df.columns)
        all_columns = list(all_columns)
        
        # Standardize all dataframes to have the same columns
        for i, df in enumerate(dataframes):
            for col in all_columns:
                if col not in df.columns:
                    df[col] = np.nan
            dataframes[i] = df[all_columns]
        
        # Combine all dataframes
        combined_df = pd.concat(dataframes, ignore_index=True, sort=False)
        
        # Save the result
        if output_path is None:
            output_path = f'combined_multiple_files.{output_format}'
        
        save_result = save_file(combined_df, output_path, output_format)
        if not save_result:
            return {"success": False, "output_file_path": None}
        
        print(f"\nSuccessfully combined {len(file_paths)} files:")
        for i, file_path in enumerate(file_paths):
            print(f"  File {i+1}: {len(dataframes[i])} records from {file_path}")
        print(f"Total combined records: {len(combined_df)}")
        
        return {"success": True, "output_file_path": output_path}
        
    except Exception as e:
        print(f"Error combining multiple files: {e}")
        return {"success": False, "output_file_path": None}
