import io, os, zipfile, shutil, requests, pandas as pd
from datetime import datetime
from sqlalchemy import select, insert, func, text
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.shoonya_master_db import ShoonyaSymToken

# from app.core.websocket import manager # Assuming your ConnectionManager

from app.utils.logging import get_logger

logger = get_logger(__name__)

shoonya_urls = {
    "NSE": "https://api.shoonya.com/NSE_symbols.txt.zip",
    "NFO": "https://api.shoonya.com/NFO_symbols.txt.zip",
    # "CDS": "https://api.shoonya.com/CDS_symbols.txt.zip",
    # "MCX": "https://api.shoonya.com/MCX_symbols.txt.zip",
    "BSE": "https://api.shoonya.com/BSE_symbols.txt.zip",
    "BFO": "https://api.shoonya.com/BFO_symbols.txt.zip",
}

async def clear_shoonya_table(db: AsyncSession):
    """Resets the symtoken table for a fresh sync."""
    try:
        logger.info("Clearing ShoonyaSymToken table...")
        # TRUNCATE is the fastest way to wipe a MySQL table
        await db.execute(text("TRUNCATE TABLE shoonya_symtoken"))
        await db.commit()
    except Exception as e:
        await db.rollback()
        logger.error(f"Failed to clear table: {e}")
        # If TRUNCATE fails (due to foreign keys), fallback to DELETE
        await db.execute(text("DELETE FROM shoonya_symtoken"))
        await db.commit()

async def copy_from_dataframex(db: AsyncSession, df: pd.DataFrame):
    """SQLAlchemy 2.0 Async Bulk Insert"""
    data_dict = df.to_dict(orient="records")
    # Fetch existing to prevent duplicates
    stmt = select(ShoonyaSymToken.token, ShoonyaSymToken.exchange)
    result = await db.execute(stmt)
    existing = {(row.token, row.exchange) for row in result}

    filtered = [
        row for row in data_dict if (str(row["token"]), row["exchange"]) not in existing
    ]

    if filtered:
        # Use insert().values() for high performance
        await db.execute(insert(ShoonyaSymToken), filtered)
        await db.commit()


async def copy_from_dataframe(db: AsyncSession, df: pd.DataFrame):
    """Fastest bulk insert since table is already empty."""
    # Convert NaN to None for MySQL compatibility
    df = df.where(pd.notnull(df), None)
    data_dict = df.to_dict(orient="records")

    if data_dict:
        # Direct bulk insert
        await db.execute(insert(ShoonyaSymToken), data_dict)
        await db.commit()


def download_and_unzip_shoonya_data(output_path: str):
    """
    Downloads and unzips Shoonya symbol files with validation.
    Returns a list of full file paths to the extracted .txt files.
    """
    logger.info("Starting Shoonya Data Download and Extraction")

    # 1. Ensure directory exists
    if not os.path.exists(output_path):
        os.makedirs(output_path)

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    downloaded_paths = []

    for key, url in shoonya_urls.items():
        try:
            # 2. Download with timeout
            response = requests.get(url, headers=headers, timeout=20)

            # 3. Validate Status Code
            if response.status_code != 200:
                logger.error(f"[{key}] Download failed. Status: {response.status_code}")
                continue

            # 4. Validate ZIP Magic Bytes ('PK') to prevent BadZipFile error
            if not response.content.startswith(b"PK"):
                logger.error(
                    f"[{key}] Error: Received HTML/Text instead of ZIP. Check URL or Market Hours."
                )
                continue

            # 5. Extract and record file paths
            with zipfile.ZipFile(io.BytesIO(response.content)) as z:
                z.extractall(output_path)
                for file_name in z.namelist():
                    full_file_path = os.path.join(output_path, file_name)
                    downloaded_paths.append(full_file_path)
                    logger.info(f"[{key}] Successfully extracted: {file_name}")

        except zipfile.BadZipFile:
            logger.error(f"[{key}] Failed: The downloaded file is corrupted.")
        except Exception as e:
            logger.error(f"[{key}] Unexpected error: {e}")

    return downloaded_paths


def process_shoonya_nse_data(output_path):
    logger.info("Processing Shoonya NSE Data...")
    file_path = os.path.join(output_path, "NSE_symbols.txt")

    if not os.path.exists(file_path):
        logger.warning(f"File not found: {file_path}")
        return pd.DataFrame()

    # Use a dictionary for cleaner column selection and renaming
    col_map = {
        "Exchange": "exchange",
        "Token": "token",
        "LotSize": "lotsize",
        "Symbol": "name",
        "TradingSymbol": "brsymbol",
        "Instrument": "instrumenttype",
        "TickSize": "tick_size",
    }

    # 1. Read and Strip headers (Shoonya often has trailing spaces)
    df = pd.read_csv(file_path)
    df.columns = df.columns.str.strip()

    # 2. Filter and Rename
    df = df[list(col_map.keys())].rename(columns=col_map)

    # 3. Clean Symbol Names (SmartAlgo Format)
    # Using .str.replace is faster than .apply for large DataFrames
    df["symbol"] = (
        df["brsymbol"]
        .str.replace("-EQ", "", regex=False)
        .str.replace("-BE", "", regex=False)
    )

    # 4. Handle Indices (Crucial for Shoonya)
    # Mapping Shoonya index names to standard SmartAlgo names
    index_mapping = {
        "Nifty 50": "NIFTY",
        "Nifty Bank": "BANKNIFTY",
        "Nifty Fin Service": "FINNIFTY",
        "MIDCPNIFTY": "MIDCPNIFTY",
        "INDIA VIX": "INDIAVIX",
    }
    # Update symbol if it's an index
    df.loc[df["instrumenttype"] == "INDEX", "symbol"] = df["name"].replace(
        index_mapping
    )

    # Define Exchange types
    df["exchange"] = df.apply(
        lambda row: "NSE_INDEX" if row["instrumenttype"] == "INDEX" else "NSE", axis=1
    )
    df["brexchange"] = df["exchange"]

    # 5. Fill Missing Constants for MySQL
    df["expiry"] = ""
    df["strike"] = -1.0
    df["instrumenttype"] = df["instrumenttype"].replace({"BE": "EQ"}).fillna("EQ")

    # 6. Strict Numeric Conversion
    df["lotsize"] = pd.to_numeric(df["lotsize"], errors="coerce").fillna(1).astype(int)
    df["tick_size"] = (
        pd.to_numeric(df["tick_size"], errors="coerce").fillna(0.05).astype(float)
    )

    # 7. Reorder to match MySQL Table exactly
    columns_to_keep = [
        "symbol",
        "brsymbol",
        "name",
        "exchange",
        "brexchange",
        "token",
        "expiry",
        "strike",
        "lotsize",
        "instrumenttype",
        "tick_size",
    ]
    df_filtered = df[columns_to_keep].copy()

    # 8. FINAL FIX: MySQL-Friendly Nulls (Replaces NaN with None)
    # This prevents the "(pymysql.err.ProgrammingError) nan can not be used" error
    df_filtered = df_filtered.where(pd.notnull(df_filtered), None)

    return df_filtered


def process_shoonya_nfo_data(output_path):
    """
    Processes Shoonya NFO data (NFO_symbols.txt) to generate SmartAlgo symbols.
    Handles Futures and Options formatting with MySQL safety.
    """
    logger.info("Processing Shoonya NFO Data...")
    file_path = os.path.join(output_path, "NFO_symbols.txt")

    if not os.path.exists(file_path):
        logger.warning(f"NFO file not found at: {file_path}")
        return pd.DataFrame()

    # 1. Read and Clean Headers
    df = pd.read_csv(file_path)
    df.columns = df.columns.str.strip()

    # 2. Map and Filter Columns
    col_map = {
        "Exchange": "exchange",
        "Token": "token",
        "LotSize": "lotsize",
        "Symbol": "name",  # Base symbol like NIFTY / BANKNIFTY
        "TradingSymbol": "brsymbol",
        "Expiry": "expiry",
        "Instrument": "instrumenttype_raw",
        "OptionType": "optiontype",
        "StrikePrice": "strike",
        "TickSize": "tick_size",
    }

    # Ensure all required columns exist before filtering
    available_cols = [c for c in col_map.keys() if c in df.columns]
    df = df[available_cols].rename(columns=col_map)

    # 3. Clean Numeric Data early to prevent formatting errors
    df["strike"] = pd.to_numeric(df["strike"], errors="coerce").fillna(0.0)
    df["lotsize"] = pd.to_numeric(df["lotsize"], errors="coerce").fillna(0).astype(int)
    df["tick_size"] = (
        pd.to_numeric(df["tick_size"], errors="coerce").fillna(0.05).astype(float)
    )

    # 4. Format Expiry and Generate SmartAlgo Symbol
    def format_nfo_row(row):
        try:
            # Shoonya format: 27-MAR-2025 -> 27MAR25
            dt = datetime.strptime(row["expiry"], "%d-%b-%Y")
            compact_expiry = dt.strftime("%d%b%y").upper()

            # SmartAlgo Logic:
            # Futures: NIFTY27MAR25FUT
            # Options: NIFTY27MAR2524000CE
            if row["optiontype"] == "XX":
                instrument = "FUT"
                symbol = f"{row['name']}{compact_expiry}FUT"
            else:
                instrument = row["optiontype"]
                # Format strike: remove .0 if it's an integer
                strike_val = (
                    int(row["strike"]) if row["strike"].is_integer() else row["strike"]
                )
                symbol = f"{row['name']}{compact_expiry}{strike_val}{instrument}"

            return pd.Series([symbol, instrument, dt.strftime("%d-%b-%y").upper()])
        except Exception:
            # Fallback to broker symbol if date parsing fails
            return pd.Series([row["brsymbol"], "FUT", row["expiry"]])

    # Apply formatting to multiple columns at once
    df[["symbol", "instrumenttype", "expiry"]] = df.apply(format_nfo_row, axis=1)

    # 5. Final Defaults
    df["exchange"] = "NFO"
    df["brexchange"] = "NFO"

    # 6. Reorder and Filter for MySQL (Matches your SymToken Table)
    columns_to_keep = [
        "symbol",
        "brsymbol",
        "name",
        "exchange",
        "brexchange",
        "token",
        "expiry",
        "strike",
        "lotsize",
        "instrumenttype",
        "tick_size",
    ]
    df_filtered = df[columns_to_keep].copy()

    # 7. CRITICAL: Handle MySQL NULLs (Replaces NaN with None)
    # This specifically fixes the "(pymysql.err.ProgrammingError) nan" error
    df_filtered = df_filtered.where(pd.notnull(df_filtered), None)

    return df_filtered


def process_shoonya_bse_data(output_path):
    """
    Processes the shoonya BSE data (BSE_symbols.txt) to generate SmartAlgo symbols.
    Maps all instrument types to 'EQ' and manually adds missing BSE index symbols.
    """
    logger.info("Processing shoonya BSE Data...")
    file_path = os.path.join(output_path, "BSE_symbols.txt")

    if not os.path.exists(file_path):
        logger.error(f"BSE file not found at {file_path}")
        return pd.DataFrame()

    # 1. Read and strip headers to avoid KeyError from hidden spaces
    df_raw = pd.read_csv(file_path)
    df_raw.columns = df_raw.columns.str.strip()

    # 2. Select and Rename
    cols_to_use = [
        "Exchange",
        "Token",
        "LotSize",
        "Symbol",
        "TradingSymbol",
        "Instrument",
        "TickSize",
    ]
    df = df_raw[cols_to_use].copy()
    df.columns = [
        "exchange",
        "token",
        "lotsize",
        "name",
        "brsymbol",
        "instrumenttype",
        "tick_size",
    ]

    # 3. Apply SmartAlgo formatting
    df["symbol"] = df["brsymbol"]
    df["exchange"] = "BSE"
    df["brexchange"] = "BSE"
    df["expiry"] = ""
    df["strike"] = -1.0  # Use float for MySQL consistency
    df["instrumenttype"] = "EQ"

    # 4. Numeric Formatting
    df["lotsize"] = pd.to_numeric(df["lotsize"], errors="coerce").fillna(1).astype(int)
    df["tick_size"] = (
        pd.to_numeric(df["tick_size"], errors="coerce").fillna(0.01).astype(float)
    )

    # 5. Filter columns for final structure
    columns_to_keep = [
        "symbol",
        "brsymbol",
        "name",
        "exchange",
        "brexchange",
        "token",
        "expiry",
        "strike",
        "lotsize",
        "instrumenttype",
        "tick_size",
    ]
    df_filtered = df[columns_to_keep]

    # 6. Manual BSE Index Data
    bse_index_data = [
        {
            "symbol": "SENSEX",
            "brsymbol": "SENSEX",
            "name": "SENSEX",
            "exchange": "BSE_INDEX",
            "brexchange": "BSE_INDEX",
            "token": "1",
            "expiry": "",
            "strike": -1.0,
            "lotsize": 1,
            "instrumenttype": "INDEX",
            "tick_size": 0.05,
        },
        {
            "symbol": "BANKEX",
            "brsymbol": "BANKEX",
            "name": "BANKEX",
            "exchange": "BSE_INDEX",
            "brexchange": "BSE_INDEX",
            "token": "12",
            "expiry": "",
            "strike": -1.0,
            "lotsize": 1,
            "instrumenttype": "INDEX",
            "tick_size": 0.05,
        },
    ]
    bse_index_df = pd.DataFrame(bse_index_data)

    # 7. Combine and SANITIZE for MySQL
    df_combined = pd.concat([df_filtered, bse_index_df], ignore_index=True)

    # CRITICAL: Replace NaN with None so MySQL/PyMySQL doesn't throw (pymysql.err.ProgrammingError)
    df_combined = df_combined.where(pd.notnull(df_combined), None)

    logger.info(
        f"Processed {len(df_filtered)} BSE equity symbols and added {len(bse_index_data)} index symbols."
    )

    return df_combined


def process_shoonya_bfo_data(output_path):
    logger.info("Processing Shoonya BFO Data...")
    file_path = os.path.join(output_path, "BFO_symbols.txt")

    if not os.path.exists(file_path):
        logger.error(f"BFO file not found: {file_path}")
        return pd.DataFrame()

    # 1. Safer Loading
    try:
        df = pd.read_csv(file_path)
        df.columns = df.columns.str.strip()

        # Map exactly what we need
        col_map = {
            "Exchange": "exchange",
            "Token": "token",
            "LotSize": "lotsize",
            "Symbol": "name_raw",
            "TradingSymbol": "brsymbol",
            "Expiry": "expiry_raw",
            "Instrument": "inst_raw",
            "OptionType": "optiontype",
            "StrikePrice": "strike_raw",
            "TickSize": "tick_size",
        }
        df = df[[c for c in col_map.keys() if c in df.columns]].rename(columns=col_map)
    except Exception as e:
        logger.error(f"Failed to load BFO CSV: {e}")
        return pd.DataFrame()

    # 2. Extract Name and Instrument Type using Vectorized Strings (Faster than .apply)
    # BFO TradingSymbols are like 'SENSEX25MAR24000CE' or 'BANKEX25MARFUT'
    df["name"] = df["brsymbol"].str.extract(r"([A-Z]+)")[0]

    def get_inst_type(ts):
        if ts.endswith("FUT"):
            return "FUT"
        if ts.endswith("CE"):
            return "CE"
        if ts.endswith("PE"):
            return "PE"
        return "FUT"  # Default

    df["instrumenttype"] = df["brsymbol"].apply(get_inst_type)

    # 3. Handle Strike Price
    def clean_strike(val):
        try:
            f_val = float(val)
            if f_val <= 0:
                return -1.0
            return int(f_val) if f_val.is_integer() else f_val
        except:
            return -1.0

    df["strike"] = df["strike_raw"].apply(clean_strike)

    # 4. Format Expiry (27-MAR-2025 -> 27MAR25)
    def clean_expiry(date_str):
        try:
            dt = datetime.strptime(str(date_str), "%d-%b-%Y")
            return dt.strftime("%d%b%y").upper(), dt.strftime("%d-%b-%y").upper()
        except:
            return "", ""

    # Apply once and split into two columns
    expiry_data = df["expiry_raw"].apply(clean_expiry)
    df["compact_expiry"] = expiry_data.apply(lambda x: x[0])
    df["expiry"] = expiry_data.apply(lambda x: x[1])

    # 5. Generate SmartAlgo Symbol
    def format_symbol(row):
        compact = row["compact_expiry"].replace("-", "")
        if row["instrumenttype"] == "FUT":
            return f"{row['name']}{compact}FUT"
        else:
            return f"{row['name']}{compact}{row['strike']}{row['instrumenttype']}"

    df["symbol"] = df.apply(format_symbol, axis=1)

    # 6. Final Formatting
    df["exchange"] = "BFO"
    df["brexchange"] = "BFO"
    df["lotsize"] = pd.to_numeric(df["lotsize"], errors="coerce").fillna(0).astype(int)
    df["tick_size"] = (
        pd.to_numeric(df["tick_size"], errors="coerce").fillna(0.05).astype(float)
    )

    # 7. Reorder and SANITIZE for MySQL
    columns_to_keep = [
        "symbol",
        "brsymbol",
        "name",
        "exchange",
        "brexchange",
        "token",
        "expiry",
        "strike",
        "lotsize",
        "instrumenttype",
        "tick_size",
    ]
    df_filtered = df[columns_to_keep].copy()

    # CRITICAL FIX for (pymysql.err.ProgrammingError) nan
    df_filtered = df_filtered.where(pd.notnull(df_filtered), None)

    return df_filtered


async def sync_master_contract(db: AsyncSession):
    output_path = "./tmp_shoonya"
    try:
        # 1. CLEAN: Clear the table before starting
        # TRUNCATE is faster than DELETE and resets the ID counter
        # await manager.broadcast({"type": "PROGRESS", "msg": "Cleaning Database...", "value": 5})
        try:
            await db.execute(text("TRUNCATE TABLE shoonya_symtoken"))
        except Exception:
            # Fallback if TRUNCATE is restricted by MySQL settings
            await db.execute(text("DELETE FROM shoonya_symtoken"))
        
        await db.commit()
        logger.info("Database cleared for fresh sync.")

        # 1. Download & Unzip
        downloaded_files = download_and_unzip_shoonya_data(output_path)
        if not downloaded_files:
            logger.error("No files downloaded.")
            return

        # 2. Process NSE (Cash)
        nse_df = process_shoonya_nse_data(output_path)
        if not nse_df.empty:
            await copy_from_dataframe(db, nse_df)
            logger.info("Processed Shoonya NSE Data.")
            # await manager.broadcast({"type": "PROGRESS", "msg": "NSE Synced", "value": 50})

        # 3. Process NFO (Derivatives)
        nfo_df = process_shoonya_nfo_data(output_path)
        if not nfo_df.empty:
            await copy_from_dataframe(db, nfo_df)
            logger.info("Processed Shoonya NFO Data.")
            # await manager.broadcast({"type": "PROGRESS", "msg": "NFO Synced", "value": 100})

        # 4. Process BSE (Cash)
        bse_df = process_shoonya_bse_data(output_path)
        if not bse_df.empty:
            await copy_from_dataframe(db, bse_df)
            logger.info("Processed Shoonya BSE Data.")

        # 5. Process BFO (Derivatives)
        bfo_df = process_shoonya_bfo_data(output_path)
        if not bfo_df.empty:
            await copy_from_dataframe(db, bfo_df)
            logger.info("Processed Shoonya BFO Data.")

        # 2. GET FINAL COUNT from MySQL
        result = await db.execute(select(func.count()).select_from(ShoonyaSymToken))
        total_count = result.scalar()

        logger.info(f"Sync Complete! Total Tokens: {total_count:,}")
        logger.info("Master Contract Sync Complete.")

    except Exception as e:
        logger.error(f"Error in master_contract_download: {e}")
        await db.rollback()
    finally:
        # 4. Cleanup
        if os.path.exists(output_path):
            shutil.rmtree(output_path)
            logger.info("Temporary files deleted.")
