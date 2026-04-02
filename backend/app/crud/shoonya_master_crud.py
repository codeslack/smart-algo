import io
import zipfile
import pandas as pd
import requests
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.shoonya_master_db import ShoonyaSymToken

from app.utils.logging import get_logger

logger = get_logger(__name__)

# Official Shoonya Symbol Master URLs
SHOONYA_URLS = {
    "NSE": "https://api.shoonya.com/NSE_symbols.txt.zip",
    "NFO": "https://api.shoonya.com/NFO_symbols.txt.zip",
    "MCX": "https://api.shoonya.com/MCX_symbols.txt.zip",
}


async def sync_shoonya_symbols(db: AsyncSession, segment: str = "NSE"):
    """
    Downloads, extracts, and bulk-inserts Shoonya symbols into MySQL.
    """
    url = SHOONYA_URLS.get(segment)

    # 1. Download and Extract ZIP in-memory
    response = requests.get(url)
    with zipfile.ZipFile(io.BytesIO(response.content)) as z:
        # Shoonya zip usually contains one .txt (CSV) file
        filename = z.namelist()[0]
        with z.open(filename) as f:
            df = pd.read_csv(f)

    # 2. Pre-process DataFrame to match your ShoonyaSymToken model
    # Rename/Select columns based on Shoonya's actual CSV headers
    # 2. Pre-process DataFrame safely
    # Define all potential columns you might want
    all_possible_cols = {
        'Exchange': 'exchange',
        'Token': 'token',
        'LotSize': 'lotsize',
        'Symbol': 'symbol',
        'TradingSymbol': 'brsymbol',
        'Expiry': 'expiry',
        'StrikePrice': 'strike',
        'TickSize': 'tick_size',
        'Instrument': 'instrumenttype'
    }

    # Only select columns that actually exist in THIS specific file
    existing_cols = [col for col in all_possible_cols.keys() if col in df.columns]
    df = df[existing_cols]

    # Rename only the columns we found
    df = df.rename(columns=all_possible_cols)

    # Add missing columns with default values (so MySQL doesn't crash)
    if 'expiry' not in df.columns:
        df['expiry'] = None
    if 'strike' not in df.columns:
        df['strike'] = 0.0
        
    df['name'] = df['symbol']
    df['brexchange'] = df['exchange']


    # 3. Fast Bulk Insert using run_sync
    def do_bulk_insert(sync_conn):
        # 'append' preserves the table structure we defined in SQLAlchemy
        df.to_sql(
            ShoonyaSymToken.__tablename__,
            con=sync_conn,
            if_exists="append",
            index=False,
            chunksize=5000,  # MySQL performance sweet spot
            method="multi",  # Uses multi-row INSERT syntax for speed
        )

    try:
        # Clear existing data first
        await db.execute(text(f"TRUNCATE TABLE {ShoonyaSymToken.__tablename__}"))

        # Execute the synchronous pandas call inside the async connection
        conn = await db.connection()
        await conn.run_sync(do_bulk_insert)
        await db.commit()
        logger.info(f"Successfully synced {len(df)} {segment} symbols.")

    except Exception as e:
        await db.rollback()
        logger.error(f"Sync failed: {e}")
        raise
