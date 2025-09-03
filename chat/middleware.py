from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from urllib.parse import parse_qs
import json

User = get_user_model()

@database_sync_to_async
def get_user_from_token(token):
    """
    Get user from JWT token
    """
    if not token:
        return AnonymousUser()
        
    try:
        jwt_auth = JWTAuthentication()
        validated_token = jwt_auth.get_validated_token(token)
        return jwt_auth.get_user(validated_token)
    except (InvalidToken, TokenError) as e:
        print(f"Invalid token: {e}")
        return AnonymousUser()

class JWTAuthMiddleware:
    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        # Initialize variables
        token = None
        
        try:
            # Get query parameters
            query_string = scope.get("query_string", b"").decode()
            params = parse_qs(query_string)
            
            # Get headers
            headers = dict(scope.get("headers", []))
            
            # Try to get token from query params
            if "token" in params:
                token = params["token"][0]
                print(f"Token from query params: {token}")
            
            # If no token in query params, check websocket protocol header
            if not token:
                proto = headers.get(b"sec-websocket-protocol")
                if proto:
                    try:
                        value = proto.decode()
                        print(f"WebSocket protocol header: {value}")
                        if value.lower().startswith("bearer "):
                            token = value.split(" ", 1)[1]
                            print(f"Extracted token from header: {token}")
                    except Exception as e:
                        print(f"Error parsing protocol header: {e}")

            # Get user from token
            if token:
                print(f"Attempting to authenticate with token: {token}")
                user = await get_user_from_token(token)
                print(f"Authentication result - User: {user}")
                scope["user"] = user
            else:
                scope["user"] = AnonymousUser()
                print("No token provided, setting anonymous user")
            
        except Exception as e:
            print(f"Error in WebSocket middleware: {e}")
            scope["user"] = AnonymousUser()

        return await self.inner(scope, receive, send)