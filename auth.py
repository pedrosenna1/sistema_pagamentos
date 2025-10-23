import streamlit as st
import streamlit_authenticator as stauth
from session_store import clear_session, load_session 

def get_authenticator():
    u = st.secrets["Credentials"]["user"]
    p = st.secrets["Credentials"]["pass"]  # bcrypt hash
    credentials = {"usernames": {u: {"name": u, "password": p}}}
    cookie = st.secrets["cookie"]          # name/key/expiry_days

    return stauth.Authenticate(
        credentials,
        cookie["name"],
        cookie["key"],
        cookie["expiry_days"],
        auto_hash=False,
    )

def autenticar_usuario(exibir_logout=True, pagina_login="login.py"):
    authenticator = get_authenticator()

    # 1️⃣ Tenta validar sessão via JSON
    username_from_file = load_session()
    if username_from_file:
        st.session_state["authentication_status"] = True
        st.session_state["username"] = username_from_file
        st.session_state["name"] = username_from_file

    # 2️⃣ Revalida cookie (sem mostrar form)
    authenticator.login(location="unrendered", key="login_form")

    auth_status = st.session_state.get("authentication_status")
    username = st.session_state.get("username")

    # 3️⃣ Controle de acesso
    if auth_status is not True:
        st.switch_page("login.py")

    # 4️⃣ Conteúdo protegido
    col1,col2,col3 = st.columns(3)

    with col3:
        col1,col2,col3 = st.columns([5,3,1.8])
        if exibir_logout:
            with col3:
                st.markdown("""
            <style>
            /* Impede o texto do botão de quebrar e mantém responsivo */
            .stButton button {
                white-space: nowrap !important;
                overflow: hidden;
                text-overflow: ellipsis;
                padding: 0.4em 1em !important;
                min-width: 90px !important;
                font-weight: 600;
                border-radius: 8px !important;
            }

            /* Em telas pequenas, o botão ocupa largura total */
            @media only screen and (max-width: 768px) {
                .block-container .stColumns {
                    flex-direction: column !important;
                    gap: 1rem;
                }
                .stButton button {
                    width: 100% !important;
                }
            }
            </style>
            """, unsafe_allow_html=True)

            # 5️⃣ Botão único de logout, 100% manual
                if st.button("Logout",type='primary'):
                    clear_session()  # apaga o JSON
                    for key in ["authentication_status", "username", "name", "logout"]:
                        st.session_state.pop(key, None)
                    # força reexecução e volta ao login
                    st.switch_page("login.py")