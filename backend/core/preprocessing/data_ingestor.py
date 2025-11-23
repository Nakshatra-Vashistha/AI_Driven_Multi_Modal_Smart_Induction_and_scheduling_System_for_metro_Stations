# File: core/preprocessing/data_ingestor.py
import pandas as pd
import os
from typing import List, Dict, Any, Optional, Union
import logging
from datetime import datetime
import json

# Add import for RuleBasedFilter
from core.preprocessing.rule_filter import RuleBasedFilter

logger = logging.getLogger(__name__)

class DataIngestor:
    def __init__(self, file_path: str = None, config_path: str = None):
        # Load configuration if provided
        self.config = self._load_config(config_path) if config_path else {}
        
        # Get data source type from environment or config
        self.data_source_type = os.getenv("DATA_SOURCE_TYPE", "excel").lower()
        if self.data_source_type not in ["excel", "csv"]:
            self.data_source_type = "excel"  # Default to excel
        
        # Set file path with priority: parameter > config > default
        default_file = (r"D:\A - SIH2025\Data_Ingesion\railsync_week_dataset_OG.xlsx" 
                    if self.data_source_type == "excel" 
                    else r"D:\A - SIH2025\Data_Ingesion\railsync_week_dataset_OG.csv")
        
        self.file_path = file_path or self.config.get('default_file_path') or default_file
        
        # Convert relative paths to absolute paths for better reliability
        if self.file_path and not os.path.isabs(self.file_path):
            # Try to resolve relative paths from common project locations
            possible_paths = [
                os.path.abspath(self.file_path),
                os.path.abspath(os.path.join("..", "..", "Data_Ingesion", os.path.basename(self.file_path))),
                os.path.abspath(os.path.join("..", "Data_Ingesion", os.path.basename(self.file_path))),
                os.path.abspath(os.path.join("Data_Ingesion", os.path.basename(self.file_path))),
            ]
            
            for possible_path in possible_paths:
                if os.path.exists(possible_path):
                    self.file_path = possible_path
                    logger.info(f"Resolved relative path to: {self.file_path}")
                    break
        
        # Cache for loaded data
        self._data_cache = None
        self._cache_timestamp = None
        
        self.selected_date = None
        
        # Verify file exists
        self._verify_file_exists()
        
    def _verify_file_exists(self):
        """Check if the data file exists at the specified path"""
        if not os.path.exists(self.file_path):
            logger.error(f"Data file not found at: {self.file_path}")
            
            # Try to find the file in common locations with appropriate extension
            base_name = os.path.splitext(os.path.basename(self.file_path))[0]
            extension = ".xlsx" if self.data_source_type == "excel" else ".csv"
            
            alternative_paths = [
                self.file_path,
                rf"D:\A - SIH2025\Data_Ingesion\{base_name}{extension}",
                rf"D:\A - SIH2025\backend\Data_Ingesion\{base_name}{extension}",
                rf"D:\A - SIH2025\data\{base_name}{extension}",
                f"./data/{base_name}{extension}",
                f"./{base_name}{extension}",
                # Add relative paths from common working directories
                os.path.abspath(os.path.join("..", "..", "Data_Ingesion", f"{base_name}{extension}")),
                os.path.abspath(os.path.join("..", "Data_Ingesion", f"{base_name}{extension}")),
            ]
            
            for alt_path in alternative_paths:
                if os.path.exists(alt_path):
                    self.file_path = alt_path
                    logger.info(f"Found data file at alternative location: {alt_path}")
                    return
            
            raise FileNotFoundError(f"Data file not found at {self.file_path} and no alternatives found. Checked paths: {alternative_paths}")
        else:
            logger.info(f"Data file found at: {self.file_path}")
            logger.info(f"Data source type: {self.data_source_type}")
        
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from JSON file"""
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Could not load config from {config_path}: {e}")
            return {}
        
    def set_date(self, date_str: str, date_format: str = '%d-%m-%Y'):
        """
        Set the specific date to extract data for
        
        Args:
            date_str: Date string to parse
            date_format: Format of the date string (default: 'DD-MM-YYYY')
        """
        try:
            self.selected_date = datetime.strptime(date_str, date_format)
            logger.info(f"Set date filter to: {self.selected_date.strftime('%d-%m-%Y')}")
        except ValueError as e:
            logger.error(f"Invalid date format: {date_str}. Expected format: {date_format}")
            raise ValueError(f"Invalid date format: {date_str}") from e
    
    def _normalize_booleans(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize boolean-like fields in a train record to strict Python bools."""
        boolean_fields = [
            'rolling_stock_valid', 'signalling_valid', 'telecom_valid',
            'critical_open_issue', 'cleaning_done',
            'requires_cleaning_slot', 'requires_stabling_slot',
            'sla_breach_risk'
        ]
        for field in boolean_fields:
            if field in record:
                record[field] = RuleBasedFilter._to_bool(record.get(field))
        return record
    
    def _load_data(self) -> pd.DataFrame:
        """Load data from file with caching and normalize date formats"""
        current_mtime = os.path.getmtime(self.file_path) if os.path.exists(self.file_path) else 0
        
        # Use cache if available and file hasn't been modified
        if (self._data_cache is not None and 
            self._cache_timestamp == current_mtime):
            return self._data_cache.copy()
        
        try:
            logger.info(f"Reading {self.data_source_type.upper()} data from: {self.file_path}")
            
            if self.data_source_type == "excel":
                # Read the Excel file with additional parameters for robustness
                df = pd.read_excel(
                    self.file_path,
                    engine='openpyxl',  # Specify engine for better Excel support
                    na_values=['', ' ', 'NA', 'N/A', 'null', 'NULL'],
                    keep_default_na=True
                )
            else:  # CSV
                # Read the CSV file with appropriate parameters
                df = pd.read_csv(
                    self.file_path,
                    na_values=['', ' ', 'NA', 'N/A', 'null', 'NULL'],
                    keep_default_na=True,
                    encoding='utf-8'  # Try UTF-8 first
                )
            
            # Normalize date formats to accept both YYYY-MM-DD and DD-MM-YYYY
            df = self._normalize_dates(df)
            
            logger.info(f"Successfully read {self.data_source_type.upper()} file. Shape: {df.shape}")
            logger.info(f"Columns: {list(df.columns)}")
            
            # Cache the data and modification time
            self._data_cache = df
            self._cache_timestamp = current_mtime
            
            return df.copy()
            
        except Exception as e:
            logger.error(f"Error reading {self.data_source_type.upper()} file {self.file_path}: {e}")
            
            if self.data_source_type == "excel":
                logger.error("Please ensure:")
                logger.error("1. The file exists at the specified path")
                logger.error("2. The file is a valid Excel (.xlsx) file")
                logger.error("3. You have openpyxl installed: pip install openpyxl")
            else:  # CSV
                logger.error("Please ensure:")
                logger.error("1. The file exists at the specified path")
                logger.error("2. The file is a valid CSV file")
                logger.error("3. Check the file encoding (try utf-8, latin-1, etc.)")
            
            import traceback
            logger.error(traceback.format_exc())
            raise
        
    def _normalize_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize date formats to standardize on DD-MM-YYYY"""
        if 'date' not in df.columns:
            return df
            
        # Try multiple date formats for robustness
        date_formats = ['%d-%m-%Y', '%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y']
        
        for date_format in date_formats:
            try:
                # Try to parse with current format
                parsed_dates = pd.to_datetime(df['date'], format=date_format, errors='coerce')
                # If we successfully parsed most dates, use this format
                if parsed_dates.notna().sum() > len(df) * 0.8:  # 80% success rate
                    df['date'] = parsed_dates
                    logger.info(f"Successfully parsed dates using format: {date_format}")
                    # Convert to DD-MM-YYYY string format for internal consistency
                    df['date'] = df['date'].dt.strftime('%d-%m-%Y')
                    return df
            except:
                continue
                
        # If no format worked well, try coerce with dayfirst=True as fallback
        df['date'] = pd.to_datetime(df['date'], errors='coerce', dayfirst=True)
        df['date'] = df['date'].dt.strftime('%d-%m-%Y')
        logger.warning("Used fallback date parsing with dayfirst=True")
        
        return df
    
    def fetch_raw_data(self, date_str: Optional[str] = None, 
                      date_format: str = '%d-%m-%Y') -> List[Dict[str, Any]]:
        """
        Reads the data file and extracts data for a specific date.
        If no date is provided, uses the most recent date available.
        
        Args:
            date_str: Date string to filter by (format specified by date_format)
            date_format: Format of the date string (default: 'DD-MM-YYYY')
            
        Returns:
            List of dictionaries containing train data for the specified date
        """
        try:
            df = self._load_data()
            
            # Check if dataframe is empty
            if df.empty:
                logger.warning(f"{self.data_source_type.upper()} file is empty or contains no data")
                return []
            
            # Convert date column to datetime if it's not already
            if 'date' in df.columns:
                # Try multiple date formats for robustness with dayfirst=True for DD-MM-YYYY
                df['date'] = pd.to_datetime(df['date'], errors='coerce', dayfirst=True)
                
                # Filter out rows with NaT dates
                valid_dates_df = df[df['date'].notna()]
                
                if len(valid_dates_df) == 0:
                    logger.warning("No valid dates found in the dataset after filtering NaT values")
                    # Try to find date column with different capitalization
                    date_cols = [col for col in df.columns if col.lower() == 'date']
                    if date_cols and date_cols[0] != 'date':
                        logger.info(f"Found date column with different case: {date_cols[0]}")
                        df.rename(columns={date_cols[0]: 'date'}, inplace=True)
                        df['date'] = pd.to_datetime(df['date'], errors='coerce', dayfirst=True)
                        valid_dates_df = df[df['date'].notna()]
                
                if len(valid_dates_df) == 0:
                    logger.warning("Still no valid dates found. Showing first few rows for debugging:")
                    logger.warning(df.head().to_string())
                    return []
                
                # Get available dates (excluding NaT)
                available_dates = valid_dates_df['date'].dt.date.unique()
                
                logger.info(f"Available dates in dataset: {sorted(available_dates)}")
                
                # Determine which date to use
                target_date = None
                if date_str:
                    try:
                        parsed_date = datetime.strptime(date_str, date_format)
                        target_date = parsed_date.date()
                    except ValueError:
                        logger.error(f"Invalid date format: {date_str}. Expected format: {date_format}")
                        return []
                else:
                    # Use the most recent date if none specified
                    target_date = max(available_dates)
                    logger.info(f"No date specified, using most recent: {target_date}")
                
                # Filter for the selected date
                date_data = valid_dates_df[valid_dates_df['date'].dt.date == target_date]
                
                logger.info(f"Data for {target_date}: {len(date_data)} records")
                
                if len(date_data) == 0:
                    logger.warning(f"No data found for {target_date}")
                    logger.warning(f"Available dates: {sorted(available_dates)}")
                    return []
                
                # Convert to list of dictionaries
                raw_data = date_data.to_dict('records')
                logger.info(f"Converted {len(raw_data)} rows to data for date {target_date}")
                
                # Fill NaN values with appropriate defaults
                for record in raw_data:
                    for key, value in record.items():
                        if pd.isna(value):
                            if key.endswith('_valid') or key == 'critical_open_issue' or key == 'cleaning_done':
                                record[key] = False
                            elif key.endswith('_pct'):
                                record[key] = 100  # Assume healthy if missing
                            elif isinstance(value, (int, float)):
                                record[key] = 0
                            elif key == 'train_id':
                                record[key] = 'Unknown'
                            else:
                                record[key] = 'Unknown'
                
                # Normalize boolean fields using RuleBasedFilter
                normalized_data = []
                for record in raw_data:
                    record = self._normalize_booleans(record)
                    normalized_data.append(record)
                
                return normalized_data
            else:
                logger.error("No 'date' column found in the dataset")
                logger.error(f"Available columns: {list(df.columns)}")
                # Try to find date column with different name
                date_like_cols = [col for col in df.columns if 'date' in col.lower()]
                if date_like_cols:
                    logger.info(f"Found potential date columns: {date_like_cols}")
                return []
                
        except Exception as e:
            logger.error(f"Error processing data: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return []

    def get_available_dates(self, date_format: str = '%d-%m-%Y') -> List[str]:
        """
        Returns a list of available dates in the dataset
        
        Args:
            date_format: Format to return dates in (default: 'DD-MM-YYYY')
            
        Returns:
            List of date strings in the specified format
        """
        try:
            df = self._load_data()
            if df.empty:
                return []
                
            if 'date' in df.columns:
                # Parse dates with dayfirst=True for DD-MM-YYYY format
                df['date'] = pd.to_datetime(df['date'], errors='coerce', dayfirst=True)
                # Filter out NaT values
                df = df[df['date'].notna()]
                # Return dates in the requested format
                return sorted(df['date'].dt.strftime(date_format).unique())
            
            # Try to find date column with different name
            date_like_cols = [col for col in df.columns if 'date' in col.lower()]
            if date_like_cols:
                logger.info(f"Using alternative date column: {date_like_cols[0]}")
                df['date'] = pd.to_datetime(df[date_like_cols[0]], errors='coerce', dayfirst=True)
                df = df[df['date'].notna()]
                return sorted(df['date'].dt.strftime(date_format).unique())
                
            return []
        except Exception as e:
            logger.error(f"Error getting available dates: {e}")
            return []

# Test function
def test_data_ingestion():
    # Check environment variable
    data_source_type = os.getenv("DATA_SOURCE_TYPE", "excel").lower()
    print(f"DATA_SOURCE_TYPE from environment: {data_source_type}")
    
    ingestor = DataIngestor()
    
    # Get available dates
    dates = ingestor.get_available_dates()
    print(f"Available dates: {dates}")
    
    # Test with a specific date
    if dates:
        test_date = dates[0]  # Use the first available date
        print(f"\nTesting with date: {test_date}")
        data = ingestor.fetch_raw_data(test_date)
        print(f"Fetched {len(data)} trains for {test_date}")
        if data:
            print("First train sample:")
            for key, value in list(data[0].items())[:10]:  # First 10 items
                print(f"  {key}: {value} ({type(value).__name__})")
    else:
        print("No dates found in the dataset")

if __name__ == "__main__":
    test_data_ingestion()