
import json
import requests
import os
from dotenv import load_dotenv
load_dotenv()

tenant_id=os.getenv("TENANT_ID")
client_id=os.getenv("CLIENT_ID")
TOKEN_FILE = "token.json"

def save_tokens(data):
    with open(TOKEN_FILE, "w") as f:
        json.dump(data, f)
def load_tokens():
    try:
        with open(TOKEN_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return None
def refresh_access_token():
    token_url = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
    tokens = load_tokens()
    print(tokens)
    data = {
        "client_id": client_id,
        "grant_type": "refresh_token",
        "refresh_token": tokens["refresh_token"],
        "scope": "Mail.Read offline_access"
    }

    r = requests.post(token_url, data=data)
    print(r.text)
    # r.raise_for_status()
    new_tokens = r.json()
    save_tokens(new_tokens)
    return new_tokens["access_token"]

print(refresh_access_token())
