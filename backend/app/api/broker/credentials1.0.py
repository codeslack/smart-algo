# app/api/broker_credentials.py
from fastapi import APIRouter, Request, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select
from typing import Optional # Import this

from app.utils.logging import get_logger
from app.core.db import get_db_session
from app.models.broker_credentials import BrokerCredentials
from app.models.user import User
from app.core.auth_session import hash_password, verify_password, get_current_user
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
        select(BrokerCredentials).where(BrokerCredentials.user_id == current_user)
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
        select(BrokerCredentials).where(BrokerCredentials.user_id == current_user)
    )
    if res.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Credentials already exist")

    creds = BrokerCredentials(user_id=current_user)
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
    broker: str,                                # No default (Path param)
    request: Request,                           # No default
    payload: Optional[BrokerCredentialsCreate] = None, # Optional for GET compatibility
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
    para: Optional[str] = None,                 # Moved to end
):
    logger.info(f"Broker callback initiated for: {broker}")

    # 1. Access the state
    auth_map = request.app.state.broker_auth_functions
    auth_fn = auth_map.get(f"{broker}_auth")

    if not auth_fn:
        raise HTTPException(status_code=404, detail=f"No plugin for {broker}")

    # Initialize feed_token to None by default
    feed_token = None

    if broker == "angel":
        # Handle the GET Redirect first (before running auth logic)
        if request.method == "GET":
            return RedirectResponse(url=f"/broker/{broker}/totp", status_code=303)

        elif request.method == "POST":
            clientcode = request.get("userid") or request.get("clientid")
            broker_pin = request.get("pin")
            totp_code = request.get("totp")

            logger.info(f"post data : {clientcode} - broker_pin {broker_pin} - totp_code {totp_code}")

            # to store user_id in the DB
            user_id = clientcode
            auth_token, feed_token, error_message = auth_fn(clientcode, broker_pin, totp_code)
            forward_url = "broker.html"

    elif broker == "shoonya":
        if request.method == "GET":
            # Redirect to React TOTP page
            return RedirectResponse(url=f"/broker/{broker}/totp", status_code=303)

        elif request.method == "POST":
            # Check if already exists
            res = await db.execute(
                select(BrokerCredentials).where(BrokerCredentials.user_id == current_user)
            )
            if res.scalar_one_or_none():
                raise HTTPException(status_code=400, detail="Credentials already exist")
            



            creds = BrokerCredentials(user_id=current_user)
            creds.broker_userid = payload.userid
            creds.api_key = payload.apikey
            creds.vendor_code = f"{payload.userid}_U"
            creds.imei = "abcd1234" # abcd1234
            creds.broker_name = broker

            db.add(creds)
            try:
                await db.commit()
            except IntegrityError:
                await db.rollback()
                raise HTTPException(status_code=400, detail="Broker UserID already exists")
            await db.refresh(creds)
    

            userid = payload.userid
            password = payload.password
            totp_code = payload.totp

            logger.info(f"post data : {userid} - password {password} - totp_code {totp_code}")

            # auth_token, error_message = auth_fn(userid, password, totp_code)
            # forward_url = "broker.html"

    else:
        code = request.args.get("code") or request.args.get("request_token")
        logger.debug(f"Generic broker - The code is {code}")
        auth_token, error_message = auth_fn(code)
        forward_url = "broker.html"


    if auth_token:
        # Store broker in session
        request.session["broker"] = broker
        logger.info(f"Successfully connected broker: {broker}")

        # For brokers that have user_id and feed_token from authenticate_broker
        # if broker in ["angel"]:
        #     # Pass the feed token and user_id to handle_auth_success
        #     return handle_auth_success(
        #         auth_token, request.session["user"], broker, feed_token=feed_token, user_id=user_id
        #     )
        # else:
        #     # Pass just the feed token to handle_auth_success (other brokers don't have feed_token or user_id)
        #     return handle_auth_success(auth_token, request.session["user"], broker, feed_token=feed_token)
    else:
        return handle_auth_failure(error_message, forward_url=forward_url)

    # 2. Execute auth logic
    # Pass 'payload' and 'db' to the function if the plugin needs them
    result = await auth_fn(request, payload=payload, db=db, user=current_user)

    return {"status": "success", "result": 'result'}



def handle_auth_failure(error_message, forward_url="broker.html"):
    """
    Handles common tasks after failed authentication.
    """
    logger.error(f"Authentication error: {error_message}")
    raise HTTPException(status_code=401, detail=f"Authentication error: {error_message}")