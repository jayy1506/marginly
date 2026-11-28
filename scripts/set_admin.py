#!/usr/bin/env python3
"""
scripts/set_admin.py - Assigns the Firebase custom user claim 'admin=true' to the specified email.
Usage:
    python scripts/set_admin.py [admin_email]
If no email is provided, it reads the ADMIN_EMAIL environment variable.
"""

import sys
import os
import json
import firebase_admin
from firebase_admin import credentials, auth

# Ensure parent directory is in Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def main():
    admin_email = sys.argv[1] if len(sys.argv) > 1 else os.getenv("ADMIN_EMAIL")
    if not admin_email:
        print("Error: No admin email provided. Pass it as an argument or set ADMIN_EMAIL env var.")
        sys.exit(1)

    admin_email = admin_email.strip().lower()
    print(f"[Marginly] Setting admin claim for email: {admin_email}")

    sa_json = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON")
    cred = None

    if sa_json:
        if sa_json.strip().startswith("{"):
            cred = credentials.Certificate(json.loads(sa_json))
        elif os.path.isfile(sa_json):
            cred = credentials.Certificate(sa_json)

    if not firebase_admin._apps:
        if cred:
            firebase_admin.initialize_app(cred)
        else:
            firebase_admin.initialize_app()

    try:
        user = auth.get_user_by_email(admin_email)
        print(f"[Marginly] Found user: UID={user.uid}, email_verified={user.email_verified}")

        # Set custom claim admin=true
        custom_claims = user.custom_claims or {}
        custom_claims["admin"] = True
        auth.set_custom_user_claims(user.uid, custom_claims)

        print(f"[Marginly] SUCCESS: Assigned admin=true claim to {admin_email} (UID: {user.uid}).")
        print("[Marginly] The user must sign out and sign back in for the new claim to take effect in their ID token.")
    except auth.UserNotFoundError:
        print(f"[Marginly] ERROR: User with email '{admin_email}' not found in Firebase project.")
        print("Please ensure the user has signed up in the web app or Firebase console first.")
        sys.exit(1)
    except Exception as e:
        print(f"[Marginly] Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
