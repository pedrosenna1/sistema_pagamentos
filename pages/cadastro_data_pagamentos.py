import streamlit as st
from supabase import create_client,Client
import os
from dotenv import load_dotenv
from auth import get_authenticator,autenticar_usuario
from session_store import load_session, clear_session
from datetime import datetime

st.set_page_config(layout='wide')

autenticar_usuario()

load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")

supabase: Client = create_client(url, key)

with st.sidebar:
    st.page_link('pages/boletos.py',label='Boletos')
    st.page_link('pages/dashboard.py',label='Dashboard')

col1,col2,col3 = st.columns([2,0.2,3])

with col1:
    st.write('')
    
    with st.container(border=True):
        st.markdown('### Datas de Pagamento:')
        qtde_datas = st.number_input('Quantidade de datas',min_value=0)
        for n in range(qtde_datas):
            st.date_input('Data:',key=f'data_{n}',format="DD/MM/YYYY")
        
        if st.button('adicionar',key='adicionar_pagamento'):
            st.success("Datas adicionadas!")
            for n in range(qtde_datas):
                data = st.session_state.get(f'data_{n}')
                st.write(f"📅 Data {n+1}: {data}")
                supabase.table('data_pagamentos').insert({'data_pagamento': str(data)}).execute()
                
with col3:
    response = supabase.table('data_pagamentos').select('*').execute()
    st.write('')
    with st.container(border=True):
        st.markdown('### Dias para Pagamentos Cadastrados:')
        for row in response.data:
            with st.container(border=True):
                data_de_pagamento = datetime.strptime(row['data_pagamento'],'%Y-%m-%d').date()
                # Formata para dd-mm-yyyy para exibir no site
                data_formatada = data_de_pagamento.strftime('%d-%m-%Y')
                data_formatada = data_formatada.split('-')[0]
                st.write(data_formatada)
