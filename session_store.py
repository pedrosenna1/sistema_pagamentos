# session_store.py
import os
import json
import time
import hmac
import hashlib

SESSION_PATH = os.path.join(".streamlit", "session.json")

def _get_key():
    # NOTE: call this only after streamlit.secrets is available in the running script
    import streamlit as st
    return st.secrets["cookie"]["key"]

def _sign(payload_str: str, key: str) -> str:
    return hmac.new(key.encode("utf-8"), payload_str.encode("utf-8"), hashlib.sha256).hexdigest()

def save_session(username: str, expiry_days: int):
    """
    Save signed session JSON to SESSION_PATH.
    """
    key = _get_key()
    exp = int(time.time()) + int(expiry_days) * 86400
    payload = {"username": username, "exp": exp}
    payload_str = json.dumps(payload, separators=(",", ":"))
    sig = _sign(payload_str, key)
    content = {"payload": payload_str, "sig": sig}
    os.makedirs(os.path.dirname(SESSION_PATH), exist_ok=True)
    with open(SESSION_PATH, "w", encoding="utf-8") as f:
        json.dump(content, f)
    # set restrictive perms if possible (best-effort)
    try:
        os.chmod(SESSION_PATH, 0o600)
    except Exception:
        pass

def load_session():
    """
    Return (username) if session valid, else None.
    """
    if not os.path.exists(SESSION_PATH):
        return None
    key = _get_key()
    try:
        with open(SESSION_PATH, "r", encoding="utf-8") as f:
            content = json.load(f)
        payload_str = content.get("payload")
        sig = content.get("sig")
        if not payload_str or not sig:
            return None
        expected = _sign(payload_str, key)
        if not hmac.compare_digest(expected, sig):
            return None
        payload = json.loads(payload_str)
        if payload.get("exp", 0) < int(time.time()):
            return None
        return payload.get("username")
    except Exception:
        return None

def clear_session():
    try:
        if os.path.exists(SESSION_PATH):
            os.remove(SESSION_PATH)
    except Exception:
        pass
