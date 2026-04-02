# SmartAlgo/app/fake_users.py

FAKE_USERS = {
    "user123": {
        "broker": "shoonya",
        "credentials": {
            "userid": "demo_user",
            "actid": "DEMO_ACT",
            "susertoken": "FAKE_TOKEN",
        },
        "default_symbols": [{"exchange": "NSE", "token": "22"}],
    },
    "user456": {
        "broker": "mock",
        "credentials": {"userid": "mock_user", "password": "mock_pass"},
        "default_symbols": [{"exchange": "MOCK", "token": "TEST"}],
    },
}