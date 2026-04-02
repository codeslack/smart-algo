# app/api/broker_credentials.py
from fastapi import APIRouter, Request, Depends, HTTPException, BackgroundTasks
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select, delete
from typing import Optional # Import this

from app.utils.logging import get_logger
from app.core.db import get_db_session
from app.core.auth_session import get_current_user
from app.utils.auth_utils import handle_broker_credentials_db, handle_auth_success, handle_auth_failure
from app.models.user import User
from app.models.broker_credentials import BrokerCredentials
from app.schemas.broker import BrokerCredentialsCreate, BrokerCredentialsOut

# Initialize logger
logger = get_logger(__name__)

router = APIRouter()


# ---------------------------
# GET credentials
# ---------------------------
@router.get("/credentials/", response_model=BrokerCredentialsOut)
async def get_credentials(
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):

    print(f"current User:: {current_user}")
    res = await db.execute(
        select(BrokerCredentials).where(BrokerCredentials.user_id == current_user.id)
    )
    creds = res.scalar_one_or_none()
    if not creds:
        raise HTTPException(status_code=404, detail="No credentials found")

    return BrokerCredentialsOut(
        id=creds.id,
        user_id=creds.user_id,
        broker_userid=creds.broker_userid,
        password=creds.password,
        api_key=creds.api_key,
        vendor_code=creds.vendor_code,
        totp_secret=creds.totp_secret,
        imei=creds.imei,
    )


# ---------------------------
# POST credentials (create)
# ---------------------------
@router.post("/credentials/", response_model=BrokerCredentialsOut)
async def create_credentials(
    payload: BrokerCredentialsCreate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    # Check if already exists Broker ID

    # Check if already exists
    res = await db.execute(
        select(BrokerCredentials).where(BrokerCredentials.user_id == current_user.id)
    )
    if res.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Credentials already exist")

    creds = BrokerCredentials(user_id=current_user.id)
    creds.broker_userid(payload.broker_userid)
    creds.password(payload.password)
    creds.api_key(payload.api_key)
    creds.vendor_code(payload.vendor_code)
    creds.totp_secret(payload.totp_secret)
    creds.imei(payload.imei)

    db.add(creds)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Broker UserID already exists")
    await db.refresh(creds)
    return BrokerCredentialsOut(
        id=creds.id,
        user_id=creds.user_id,
        broker_userid=payload.broker_userid,
        password=payload.password,
        api_key=payload.api_key,
        vendor_code=payload.vendor_code,
        totp_secret=payload.totp_secret,
        imei=payload.imei,
    )


# ---------------------------
# PUT credentials (update)
# ---------------------------
@router.put("/credentials/", response_model=BrokerCredentialsOut)
async def update_credentials(
    payload: BrokerCredentialsCreate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    # Check if already exists Broker ID

    res = await db.execute(
        select(BrokerCredentials).where(BrokerCredentials.user_id == current_user.id)
    )
    creds = res.scalar_one_or_none()
    if not creds:
        raise HTTPException(status_code=404, detail="No credentials found")

    creds.broker_userid(payload.broker_userid)
    creds.password(payload.password)
    creds.api_key(payload.api_key)
    creds.vendor_code(payload.vendor_code)
    creds.totp_secret(payload.totp_secret)
    creds.imei(payload.imei)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Broker UserID already exists")
    await db.refresh(creds)
    return BrokerCredentialsOut(
        id=creds.id,
        user_id=creds.user_id,
        broker_userid=payload.broker_userid,
        password=payload.password,
        api_key=payload.api_key,
        vendor_code=payload.vendor_code,
        totp_secret=payload.totp_secret,
        imei=payload.imei,
    )


@router.api_route("/{broker}/callback", methods=["GET", "POST"])
async def broker_callback(
    broker: str,
    request: Request,
    background_tasks: BackgroundTasks, # For handle_auth_success
    payload: Optional[BrokerCredentialsCreate] = None,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
):
    logger.info(f"Broker callback initiated for: {broker}")
    logger.info(f"current user {current_user.name}")

    # 1. Access dynamic auth functions from app.state
    auth_fn = request.app.state.broker_auth_functions.get(f"{broker}_auth")
    if not auth_fn:
        raise HTTPException(status_code=404, detail="Broker plugin not found")
    
    # 2. Redirect Logic (GET Requests)
    if request.method == "GET" and broker in ["angel", "shoonya"]:
        return RedirectResponse(url=f"/broker/{broker}/totp", status_code=303)

    # Initialize variables
    # 3. Handle Authentication Logic
    auth_token, feed_token, user_id, error_message = None, None, None, None

    # 4. auth login for SDK
    try:
        
        # --- ANGEL BROKER LOGIC ---
        if broker == "angel":
            # Use payload (Pydantic) instead of request.get()
            clientcode = payload.userid
            broker_pin = payload.pin
            totp_code = payload.totp

            logger.info(f"Angel POST: {clientcode}")
            # Note: If auth_fn is 'async def', add 'await'
            auth_token, feed_token, error_message = await auth_fn(clientcode, broker_pin, totp_code)
            user_id = clientcode

        # --- SHOONYA BROKER LOGIC ---
        elif broker == "shoonya":
            # # Check if already exists (Compare IDs)
            # stmt = select(BrokerCredentials).where(
            #     BrokerCredentials.user_id == current_user.id,
            #     BrokerCredentials.broker_name == broker
            # )
            # res = await db.execute(stmt)
            # if res.scalar_one_or_none():
            #     # raise HTTPException(status_code=409, detail="Credentials already exist")
            #     # Delete current row for user
            #     await db.execute(delete(BrokerCredentials).where(
            #         BrokerCredentials.user_id == current_user.id,
            #         BrokerCredentials.broker_name == broker
            #     ))
            #     await db.commit()

            # # Create new record
            # creds = BrokerCredentials()

            # creds.user_id = current_user.id,
            # creds.broker_userid = payload.userid,
            # creds.password = payload.password,
            # creds.api_key = payload.apikey,
            # creds.vendor_code = f"{payload.userid}_U",
            # creds.totp_secret = payload.totp,
            # creds.imei = "abcd1234",
            # creds.broker_name = broker

            # db.add(creds)
            # logger.info(f"Created new credentials for user {current_user.id} on {broker}")
            # try:
            #     await db.commit()
            #     await db.refresh(creds)
            # except Exception as e:
            #     await db.rollback()
            #     logger.error(f"Database error: {e}")
            #     raise HTTPException(status_code=500, detail="Failed to save credentials")


            # Check if THIS user already has credentials for THIS broker
            creds = await handle_broker_credentials_db(
                db=db,
                user_id=current_user.id,
                broker=broker,
                broker_userid=payload.userid,
                password = payload.password,
                api_key=payload.apikey,
                totp_secret = payload.totp,
                vendor_code=f"{payload.userid}_U" ,
                imei = "abcd1234",
            )


            # Authenticate
            auth_token, error_message = await run_in_threadpool(
                auth_fn, 
                creds,
            )
            user_id = payload.userid

        # --- GENERIC BROKER LOGIC (OAuth style) ---
        else:
            # Use request.query_params instead of request.args
            # OAuth style (Generic)
            code = request.query_params.get("code") or request.query_params.get("request_token")
            auth_token, error_message = await run_in_threadpool(auth_fn, code)


    except Exception as e:
        logger.error(f"Auth crash: {e}")
        return handle_auth_failure(str(e))



    # --- RESPONSE HANDLING ---
    if auth_token:
        logger.info(f"Successfully connected broker: {broker} {auth_token}")
        # Pass background_tasks to handle heavy contract downloads
        return await handle_auth_success(
            db=db,
            background_tasks=background_tasks,
            user_session_key=current_user.id, # Or current_user.id (login user id)
            broker=broker,
            auth_token=auth_token,
            feed_token=feed_token,
            broker_id=user_id # broker_id
        )
    else:
        # Fallback for failure
        return handle_auth_failure(error_message)




# async def handle_auth_success(
#     db: AsyncSession,
#     background_tasks: BackgroundTasks,
#     user_session_key: str,
#     broker: str,
#     auth_token: str,
#     feed_token: Optional[str] = None,
#     user_id: Optional[str] = None
# ):
#     # 1. Update Database (Async) broker_sessions
#     inserted_id = await upsert_auth(
#         db, user_session_key, auth_token, broker, feed_token, user_id
#     )
    
#     if not inserted_id:
#         raise HTTPException(status_code=500, detail="Database write failed")

#     # # 2. Manage Master Contracts via BackgroundTasks (Replaces Threads)
#     # init_broker_status(broker)
#     # should_download, _ = should_download_master_contract(broker)
    
#     # if should_download:
#     #     background_tasks.add_task(async_master_contract_download, broker)
#     # else:
#     #     background_tasks.add_task(load_existing_master_contract, broker)

#     # 3. Generate JWT for React
#     access_token = create_access_token(data={"sub": user_session_key, "broker": broker})

#     return {
#         "status": "success",
#         "access_token": access_token,
#         "token_type": "bearer",
#         "redirect": "/dashboard"
#     }