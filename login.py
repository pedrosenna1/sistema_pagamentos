# login.py
import streamlit as st
from datetime import datetime
from auth import get_authenticator
from session_store import save_session

st.set_page_config(layout="centered", initial_sidebar_state="collapsed")

authenticator = get_authenticator()

# render do form (mesma key em todos os lugares)
authenticator.login(location="main", key="login_form")

auth_status = st.session_state.get("authentication_status")
username = st.session_state.get("username")

if auth_status is True:
    if "hora_login" not in st.session_state:
        st.session_state["hora_login"] = datetime.now()
    # grava o session.json com expiração igual ao cookie expiry_days
    expiry_days = st.secrets["cookie"]["expiry_days"]
    save_session(username, expiry_days)
    st.switch_page("pages/boletos.py")

elif auth_status is False:
    st.error("Usuário ou senha inválidos")
else:
    st.info("Informe suas credenciais")
