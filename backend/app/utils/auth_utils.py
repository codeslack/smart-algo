# app/utils/auth_utils.py
from fastapi import BackgroundTasks, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.utils.logging import get_logger
from app.core.auth_session import create_access_token
from app.models.broker_session import BrokerSession
from app.models.broker_credentials import BrokerCredentials
from app.schemas.broker import BrokerCredentialsCreate

logger = get_logger(__name__)


async def handle_broker_credentials_db(
    db: AsyncSession, user_id: int, broker: str, **kwargs,
):
    try:
        # 1. Look for existing record
        stmt = select(BrokerCredentials).where(
            BrokerCredentials.user_id == user_id,
            BrokerCredentials.broker_name == broker,
        )
        result = await db.execute(stmt)
        creds = result.scalar_one_or_none()

        if creds:
            # 2. Update attributes dynamically from kwargs
            for key, value in kwargs.items():
                setattr(creds, key, value)
        else:
            # 3. Create new
            creds = BrokerCredentials(user_id=user_id, broker_name=broker, **kwargs)
            db.add(creds)

        await db.commit()
        return creds

    except IntegrityError:
        # 4. Handle race condition (if another process inserted it just now)
        await db.rollback()
        logger.error(f"Database error: {e}")
        logger.warning(f"Concurrent upsert detected for {user_id} on {broker}")
        if creds:
            return creds
        raise HTTPException(status_code=500, detail="Failed to save credentials")
    except Exception as e:
        await db.rollback()
        logger.error(f"Upsert failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to save credentials")


async def broker_auth_session(
    db: AsyncSession,
    user_session_key: str,
    broker: str,
    auth_token: str,
    feed_token: str = None,
    broker_id: str = None,
):
    """
    Create or Update broker_session.
    Updates existing broker record for the user or creates a new one.
    And return Auth Session
    """
    try:
        # 1. Check if a record already exists for this user and broker
        # We assume user_session_key maps to your User.id
        stmt = select(BrokerSession).where(
            BrokerSession.user_id == user_session_key,
            BrokerSession.broker_name == broker,
        )
        result = await db.execute(stmt)
        creds = result.scalar_one_or_none()

        if creds:
            # 2. Update existing record
            creds.auth_token = auth_token
            creds.feed_token = feed_token
            creds.broker_userid = broker_id  # Mapping user_id to broker_userid
            logger.info(f"Updating existing auth for {user_session_key} on {broker}")
        else:
            # 3. Create new record
            creds = BrokerSession(
                user_id=user_session_key,
                broker_userid=broker_id,
                broker_name=broker,
                auth_token=auth_token,
                feed_token=feed_token,
            )
            db.add(creds)
            logger.info(f"Creating new auth record for {user_session_key} on {broker}")

        # 4. Commit and Refresh
        await db.commit()
        # Refresh to get the generated ID (if needed for the return value)
        await db.refresh(creds)

        return creds

    except Exception as e:
        await db.rollback()
        logger.error(f"Error in upsert_auth: {e}")
        return None


def handle_auth_failure(error_message, forward_url="broker.html"):
    """
    Handles common tasks after failed authentication.
    """
    logger.error(f"Authentication error: {error_message}")
    raise HTTPException(
        status_code=401, detail=f"Authentication error: {error_message}"
    )


async def handle_auth_success(
    db: AsyncSession,
    background_tasks: BackgroundTasks,
    user_session_key: str,
    broker: str,
    auth_token: str,
    feed_token: str = None,
    broker_id: str = None,
):
    """
    FastAPI version: Returns a JWT instead of setting a session.
    """
    # 1. Database Persistence
    # Ensure this is awaited if you've migrated to an async driver
    inserted_id = await broker_auth_session(
        db,
        user_session_key,
        broker,
        auth_token,
        feed_token=feed_token,
        broker_id=broker_id,
    )

    if not inserted_id:
        logger.error(f"Failed to upsert auth for {user_session_key}")
        raise HTTPException(status_code=500, detail="Failed to store auth token")

    # # 2. Initialize Broker Status
    # init_broker_status(broker)

    # # 3. Background Tasks (Replaces Threading)
    # # FastAPI handles these after the response is sent to the user
    # should_download, reason = should_download_master_contract(broker)
    # if should_download:
    #     background_tasks.add_task(async_master_contract_download, broker)
    # else:
    #     background_tasks.add_task(load_existing_master_contract, broker)

    # 4. Generate JWT (Replaces session["logged_in"] = True)
    # Store all your session data inside the token payload
    token_payload = {
        "sub": user_session_key,
        "broker": broker,
        "feed_token": feed_token,
    }

    access_token = create_access_token(data=token_payload)

    # 5. Return JSON (Standard for React/AJAX)
    return {
        "status": "success",
        "access_token": access_token,
        "token_type": "bearer",
        "redirect": "/dashboard",
    }
