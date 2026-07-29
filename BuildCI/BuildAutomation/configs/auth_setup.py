"""
First-time OAuth2 authentication for Google Drive API.
Run this once to generate token.json.
"""
import os
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials

SCOPES = ['https://www.googleapis.com/auth/drive']
CONFIG_DIR = os.path.dirname(os.path.abspath(__file__))
CREDS_FILE = os.path.join(CONFIG_DIR, 'credentials.json')
TOKEN_FILE = os.path.join(CONFIG_DIR, 'token.json')

def main():
    print("Starting OAuth2 authentication...")
    print("A browser window will open. Please log in and allow access.")
    print()

    flow = InstalledAppFlow.from_client_secrets_file(CREDS_FILE, SCOPES)
    creds = flow.run_local_server(port=8090)

    with open(TOKEN_FILE, 'w') as f:
        f.write(creds.to_json())

    print()
    print(f"Token saved to: {TOKEN_FILE}")
    print("Authentication complete! You can now use Google Drive upload.")

if __name__ == '__main__':
    main()
