import streamlit as st
from auth import get_authenticator,autenticar_usuario
from session_store import load_session, clear_session
from supabase import create_client,Client
import os
from dotenv import load_dotenv
from datetime import date

st.markdown("""
<style>
/* Impede inputs de ficarem espremidos */
.stTextInput, .stDateInput {
    width: 100% !important;
}

/* Botão largo e responsivo */
.stButton button {
    width: 100%;
    padding: 0.5em 1em;
    font-weight: 600;
    border-radius: 8px;
}

/* Em telas menores: centraliza tudo */
@media screen and (max-width: 768px) {
    .block-container .stColumns {
        flex-direction: column !important;
        gap: 1rem;
    }
}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.page_link('pages/cadastro_data_pagamentos.py',label='Cadastro Pagamentos')
    st.page_link('pages/dashboard.py',label='Dashboard')

if "nome_boleto" not in st.session_state:
    st.session_state["nome_boleto"] = ""   # string, não lista

if "pagina" not in st.session_state:
    st.session_state["pagina"] = 0
pagina_atual = st.session_state["pagina"]

load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")

supabase: Client = create_client(url, key)


st.set_page_config(layout='wide', initial_sidebar_state="collapsed")

autenticar_usuario()

col1,col2,col3 = st.columns([1,1,1])
with col2:
    with st.form('boletos',clear_on_submit=True):
        colt1,colt2,colt3 = st.columns([1,2,0.3])
        with colt2:
            st.markdown('<b> Formulario de cadastro</b>',unsafe_allow_html=True)
        nome = st.text_input('Nome:',key='nome_boleto')
        codigo_barras = st.text_input('Codigo de Barras:',key='barras')
        data_vencimento = st.date_input('Data de Vencimento:',format='DD/MM/YYYY')
        st.write('')
        if st.form_submit_button('Cadastrar',type='primary'):
            supabase.table('boletos').insert({
                "nome": nome.strip(),
                "codigo_barras": codigo_barras.strip(),
                "data_vencimento": str(data_vencimento)
            }).execute()

with st.container(border=True):
    response = supabase.table('boletos').select('*').execute()
    n_key = 1
    pagina_atual = st.session_state.get('pagina', 0)
    tamanho_pagina = 5
    inicio = pagina_atual * tamanho_pagina
    fim = inicio + tamanho_pagina
    rows = response.data
    # Cabeçalho com paginação
    st.markdown(f"#### 📄 Página {pagina_atual + 1}")
    # Supondo que 'rows' seja sua lista de resultados:
    for i in range(inicio, min(fim, len(rows))):
        row = response.data[i]
        with st.container(border=True):
            col1,col2 = st.columns([2,0.5])
            with col1:
                st.write(f'ID: {row['id']}')
                st.write(f'NOME: {row['nome']}')
                st.write(f'Codigo de Barras: {row['codigo_barras']}')
                st.write(f'Data de Vencimento: {row['data_vencimento']}')
                st.write(f'Data de Pagamento: {row['data_pagamento']}')
                id = row['id']
            with col2:
                if row['data_pagamento'] == None:
                    if st.button('Pago',key=f'boleto_pago{n_key}',type='primary'):

                        supabase.table('boletos').update({'data_pagamento': str(date.today())}).eq('id',id).execute()
                        supabase.table('boletos').update({'pago': 'pago' }).eq('id',id).execute()
                        st.rerun()

                    if st.button('Excluir',key=f'excluir{n_key}',type='primary'):
                        supabase.table('boletos').delete().eq('id',id).execute()
                        st.rerun()
                
        n_key +=1



# Calcula a última página possível
ultima_pagina = len(rows) // tamanho_pagina
if len(rows) % tamanho_pagina == 0:
    ultima_pagina -= 1

# Botões de navegação
col_nav1, col_nav2,col_nav3,col_nav4 = st.columns([2,0.5,0.5,2])
with col_nav2:
    if st.button("⬅️ Página Anterior", disabled=pagina_atual == 0):
        st.session_state["pagina"] -= 1
        st.rerun()

with col_nav3:
    if st.button("Próxima Página ➡️", disabled=pagina_atual >= ultima_pagina):
        st.session_state["pagina"] += 1
        st.rerun()


