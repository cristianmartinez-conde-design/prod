import base64
import json
from flask import request, g

# Function to extract Microsoft credentials
def get_microsoft_user_info():
    g.logs = ""
    g.user_email = request.headers.get('X-MS-CLIENT-PRINCIPAL-NAME')
    g.logs += f"User email from headers: {g.user_email}\n"

    user_info_encoded = request.headers.get('X-MS-CLIENT-PRINCIPAL')
    user_name = None

    if user_info_encoded:
        try:
            user_info_json = base64.b64decode(user_info_encoded).decode('utf-8')
            user_info = json.loads(user_info_json)
            g.logs += f"Full decoded user info: {user_info}\n"

            for claim in user_info.get('claims', []):
                if claim['typ'] == 'name' or claim['typ'] == 'http://schemas.xmlsoap.org/ws/2005/05/identity/claims/name':
                    user_name = claim['val']
                    g.logs += f"Found user name in claims: {user_name}\n"
                    break

            if not user_name:
                g.logs += "No valid name found in claims, falling back to email prefix.\n"

        except (ValueError, base64.binascii.Error) as e:
            g.logs += f"Error decoding user info header: {e}\n"

    if g.user_email and not user_name:
        user_name = g.user_email.split('@')[0]
        g.logs += f"Using email prefix as user name: {user_name}\n"


    return user_name or "Invitado"