import hashlib
import json
import os

import httpx

from app.utils.httpx_client import get_httpx_client


def sha256_hash(text):
    """Generate SHA256 hash."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def authenticate_broker(creds):
    """
    Authenticate with Shoonya and return the auth token.
    """
    # # Broker Configuration
    # # BROKER_API_KEY = 'FA106587_U'
    # # BROKER_API_SECRET = '0b08a5eedbbd7bd02fc8cc306e21fc6d'
    # BROKER_API_KEY = 'xMGDz3pt'
    # BROKER_API_SECRET = ''
    # SHOONYA_USER=FA106587
    # SHOONYA_PASSWORD="Worl7226#7"
    # SHOONYA_API_KEY=0b08a5eedbbd7bd02fc8cc306e21fc6d
    # SHOONYA_TOTP_SECRET=7ZK2XI7RX7ZY43R5P4GMOPXQP2X72UB4
    # SHOONYA_VENDOR_CODE=FA106587_U
    # SHOONYA_IMEI=abcd1234

    # Get the Shoonya API key and other credentials from environment variables
    api_secretkey = os.getenv("BROKER_API_SECRET")
    vendor_code = os.getenv("BROKER_API_KEY")
    # imei = '1234567890abcdef' # Default IMEI if not provided
    imei = "abc1234"  # Default IMEI if not provided

    try:
        # Shoonya API login URL
        url = "https://api.shoonya.com/NorenWClientTP/QuickAuth"

        # Prepare login payload
        payload = {
            "uid": creds.broker_userid,  # User ID
            "pwd": sha256_hash(creds.password),  # SHA256 hashed password
            "factor2": creds.totp_secret,  # PAN or TOTP or DOB (second factor)
            "apkversion": "1.0.0",  # API version (as per Shoonya's requirement)
            "appkey": sha256_hash(f"{creds.broker_userid}|{creds.api_key}"),  # SHA256 of uid and API key
            "imei": imei,  # IMEI or MAC address
            "vc": creds.vendor_code,  # Vendor code
            "source": "API",  # Source of login request
        }

        # Convert payload to string with 'jData=' prefix
        payload_str = "jData=" + json.dumps(payload)

        # Set headers for the API request
        headers = {"Content-Type": "application/x-www-form-urlencoded"}

        # Get the shared httpx client and send the POST request to Shoonya's API
        client = get_httpx_client()
        response = client.post(url, data=payload_str, headers=headers)

        # Handle the response
        if response.status_code == 200:
            data = response.json()
            if data["stat"] == "Ok":
                return data["susertoken"], None  # Return the token on success
            else:
                return None, data.get("emsg", "Authentication failed. Please try again.")
        else:
            return None, f"Error: {response.status_code}, {response.text}"

    except Exception as e:
        return None, str(e)
