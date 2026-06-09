"""
Supabase client factory.
- get_client()       → anon key (for authenticated user requests, respects RLS)
- get_client(admin=True) → service_role key (bypasses RLS; server-side only)

SECURITY: The service_role key MUST NOT be sent to any frontend or client.
"""
import os

from supabase import Client, create_client


def get_client(admin: bool = False) -> Client:
    url = os.environ["SUPABASE_URL"]
    if admin:
        key = os.environ["SUPABASE_SERVICE_KEY"]
    else:
        key = os.environ["SUPABASE_ANON_KEY"]
    return create_client(url, key)
