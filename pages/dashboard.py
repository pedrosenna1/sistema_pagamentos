import streamlit as st
from supabase import create_client,Client
import os
from dotenv import load_dotenv
from auth import get_authenticator,autenticar_usuario
from session_store import load_session, clear_session
from datetime import datetime,date

st.set_page_config(layout='wide')


autenticar_usuario()

load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")

supabase: Client = create_client(url, key)

with st.sidebar:
    st.markdown('### Menu')
    st.page_link('pages/boletos.py',label='Boletos')
    st.page_link('pages/cadastro_data_pagamentos.py',label='Cadastro Pagamentos')
    st.write('')
    st.markdown('### Filtros')
    filtro = st.multiselect('Filtro boletos:',['Pago','Pendente'],key='filtro',max_selections=1)

st.title('Dashboard')

col1,col2,col3 = st.columns(3)

response = supabase.table('data_pagamentos').select('*').execute()
response2 = supabase.table('boletos').select('*').execute()

lista = []

# Ordena as datas de pagamento por dia
datas_pagamento = sorted([int(d['data_pagamento'].split('-')[2]) for d in response.data])
dia_hoje = date.today().day

# Encontra a primeira data de pagamento aplicável
primeira_data_aplicavel = None
for dia_pag in datas_pagamento:
    if dia_hoje <= dia_pag:
        primeira_data_aplicavel = dia_pag
        break

# Se não houver data aplicável, não fazemos nada
if primeira_data_aplicavel:
    for boleto in response2.data:
        if boleto['data_pagamento'] is not None:
            continue  # já pago

        dia_venc = int(boleto['data_vencimento'].split('-')[2])

        # Se o vencimento for até a primeira data aplicável
        if dia_venc <= primeira_data_aplicavel:
            lista.append(boleto['id'])

col1,col2 = st.columns(2)

with col1:
    
    with st.container(border=True):
        st.markdown('<div id="boletos_proximos">', unsafe_allow_html=True)
        st.markdown("""<b> Próximos boletos a serem pagos: </b>""",unsafe_allow_html=True)
        boletos_filtrados = supabase.table('boletos').select('*').in_('id',lista).execute()
        for id in boletos_filtrados.data:
            st.write(f'Nome: {id['nome']} -- Codigo de Barras: {id['codigo_barras']} -- {id['data_vencimento']}')

with col2:
    with st.container(border=True):
        if not filtro:
            # response = supabase.table('boletos').select('*').execute()
            n_key = 1
            pagina_atual = st.session_state.get('pagina', 0)
            tamanho_pagina = 5
            inicio = pagina_atual * tamanho_pagina
            fim = inicio + tamanho_pagina
            rows = response2.data
            # Cabeçalho com paginação
            st.markdown(f"#### 📄 Página {pagina_atual + 1}")
            # Supondo que 'rows' seja sua lista de resultados:
            for i in range(inicio, min(fim, len(rows))):
                row = response2.data[i]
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
                            if st.button('Pago',key=f'boleto_pago{n_key}'):

                                        supabase.table('boletos').update({'data_pagamento': str(date.today())}).eq('id',id).execute()
                                        supabase.table('boletos').update({'pago': 'pago' }).eq('id',id).execute()
                                        st.rerun()
                        
                n_key +=1
        else:
            response2 = supabase.table('boletos').select('*').eq('pago',filtro[0].lower()).execute()
            n_key = 1
            pagina_atual = st.session_state.get('pagina', 0)
            tamanho_pagina = 5
            inicio = pagina_atual * tamanho_pagina
            fim = inicio + tamanho_pagina
            rows = response2.data
            # Cabeçalho com paginação
            st.markdown(f"#### 📄 Página {pagina_atual + 1}")
            # Supondo que 'rows' seja sua lista de resultados:
            for i in range(inicio, min(fim, len(rows))):
                row = response2.data[i]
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
                            if st.button('Pago',key=f'boleto_pago{n_key}'):

                                        supabase.table('boletos').update({'data_pagamento': str(date.today())}).eq('id',id).execute()
                                        supabase.table('boletos').update({'pago': 'pago' }).eq('id',id).execute()
                                        st.rerun()
                        
                n_key +=1
            



    # Calcula a última página possível
    ultima_pagina = len(rows) // tamanho_pagina
    if len(rows) % tamanho_pagina == 0:
        ultima_pagina -= 1

# Botões de navegação
col_nav1, col_nav2,col_nav3,col_nav4 = st.columns([5,0.5,0.5,1])
with col_nav2:
    if st.button("⬅️ Página Anterior", disabled=pagina_atual == 0):
        st.session_state["pagina"] -= 1
        st.rerun()

with col_nav3:
    if st.button("Próxima Página ➡️", disabled=pagina_atual >= ultima_pagina):
        st.session_state["pagina"] += 1
        st.rerun()