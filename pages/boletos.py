import streamlit as st
from auth import get_authenticator,autenticar_usuario
from session_store import load_session, clear_session
from supabase import create_client,Client
import os
from dotenv import load_dotenv
from datetime import date
from PIL import Image, ImageOps
import io
from pyzbar.pyzbar import decode, ZBarSymbol
import numpy as np
import cv2
from datetime import date, timedelta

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

def linha_digitavel_para_codigo_barras(linha: str) -> str:
    """Converte linha digitável (47 dígitos) para código de barras (44)."""
    linha = ''.join(c for c in linha if c.isdigit())
    if len(linha) != 47:
        raise ValueError("Linha digitável deve ter 47 dígitos.")
    campo1 = linha[0:9]
    campo2 = linha[10:20]
    campo3 = linha[21:31]
    dv_geral = linha[32]
    resto = linha[33:47]
    return campo1[0:4] + dv_geral + resto + campo1[4:] + campo2[0:10] + campo3[0:10]

def dv_mod11_febraban(num43: str) -> int:
    """Calcula DV geral (mód. 11) segundo FEBRABAN."""
    pesos = [2,3,4,5,6,7,8,9]
    soma, p = 0, 0
    for dig in reversed(num43):
        soma += int(dig) * pesos[p % len(pesos)]
        p += 1
    resto = soma % 11
    dv = 11 - resto
    if dv in (0, 10, 11):
        dv = 1
    return dv

def validar_boleto(codigo44: str) -> bool:
    """Verifica se DV geral do código de barras bate com o calculado."""
    codigo44 = ''.join(c for c in codigo44 if c.isdigit())
    if len(codigo44) != 44:
        return False
    dv_informado = int(codigo44[4])
    sem_dv = codigo44[:4] + codigo44[5:]
    return dv_informado == dv_mod11_febraban(sem_dv)

def extrair_info_boleto(codigo44: str):
    """Extrai banco, valor e vencimento do código de barras."""
    codigo44 = ''.join(c for c in codigo44 if c.isdigit())
    banco = codigo44[0:3]
    moeda = codigo44[3]
    dv = codigo44[4]
    fator = int(codigo44[5:9])
    valor = int(codigo44[9:19]) / 100.0
    base = date(1997, 10, 7)
    venc = None if fator == 0 else base + timedelta(days=fator)
    return {"banco": banco, "moeda": moeda, "dv": dv, "valor": valor, "vencimento": venc}

def is_boleto_44(s: str) -> bool:
    s = s.strip().replace(" ", "")
    return s.isdigit() and len(s) == 44

def enhance(pil_img: Image.Image) -> Image.Image:
    gray = ImageOps.grayscale(pil_img)
    arr = np.array(gray)
    eq = cv2.equalizeHist(arr)          # mais contraste
    blur = cv2.GaussianBlur(eq, (3,3), 0) # menos ruído
    return Image.fromarray(blur)

def enhance_adaptive(pil_img: Image.Image) -> Image.Image:
    # Binarização adaptativa ajuda demais em foto de celular com sombra/reflexo.
    import numpy as np, cv2
    from PIL import ImageOps
    gray = np.array(ImageOps.grayscale(pil_img))
    thr = cv2.adaptiveThreshold(gray, 255,
                                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                cv2.THRESH_BINARY, 31, 10)
    return Image.fromarray(thr)


def smart_resize(pil_img: Image.Image, target_long=1600, min_long=900, max_upscale=1.6) -> Image.Image:
    """Redimensiona mantendo aspecto: reduz se muito grande; aumenta um pouco se muito pequena."""
    w, h = pil_img.size
    long_side = max(w, h)

    if long_side > target_long:
        scale = target_long / long_side
    elif long_side < min_long:
        desired = min(target_long, int(long_side * max_upscale))
        scale = desired / long_side
    else:
        return pil_img

    new_w, new_h = int(round(w * scale)), int(round(h * scale))
    arr = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    interp = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC
    resized = cv2.resize(arr, (new_w, new_h), interpolation=interp)
    return Image.fromarray(cv2.cvtColor(resized, cv2.COLOR_BGR2RGB))

def crop_bar_region(pil_img: Image.Image) -> Image.Image | None:
    """
    Tenta localizar a faixa de barras (horizontal longa) com morfologia.
    Retorna um recorte ampliado da região; se não achar, retorna None.
    """
    img = np.array(ImageOps.grayscale(pil_img))
    # binariza
    thr = cv2.adaptiveThreshold(img, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                cv2.THRESH_BINARY_INV, 31, 10)
    # fecha linhas horizontais (kernel largo e baixo)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (45, 3))
    morph = cv2.morphologyEx(thr, cv2.MORPH_CLOSE, kernel, iterations=2)

    # pega o maior contorno (provável faixa do código)
    cnts, _ = cv2.findContours(morph, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return None
    cnt = max(cnts, key=cv2.contourArea)
    x, y, w, h = cv2.boundingRect(cnt)

    # heurística: região ampla e mais larga que alta (característica do barcode 1D)
    if w < 200 or h < 20 or w/h < 6:
        return None

    pad = 10
    x0, y0 = max(0, x - pad), max(0, y - pad)
    x1, y1 = min(img.shape[1], x + w + pad), min(img.shape[0], y + h + pad)

    crop = np.array(pil_img)[y0:y1, x0:x1, :]
    # amplia um pouco a região recortada para engrossar barras
    scale = 1.5
    new_w, new_h = int(crop.shape[1] * scale), int(crop.shape[0] * scale)
    crop = cv2.resize(crop, (new_w, new_h), interpolation=cv2.INTER_CUBIC)
    return Image.fromarray(crop)

def try_decode_rotations(pil_img: Image.Image, symbols) -> tuple[int|None, list]:
    """Tenta 0/90/180/270. Retorna (rotação, lista_decodificada)."""
    for rot in (0, 90, 180, 270):
        rotated = pil_img.rotate(rot, expand=True)
        dec = decode(rotated, symbols=symbols)
        if dec:
            return rot, dec
    return None, []



col1,col2,col3 = st.columns([1,1,1])
with col2:
    with st.form('boletos',clear_on_submit=True):
        colt1,colt2,colt3 = st.columns([1,2,0.3])
        with colt2:
            st.markdown('<b> Formulario de cadastro</b>',unsafe_allow_html=True)
        nome = st.text_input('Nome:',key='nome_boleto')
        uploaded = st.file_uploader("Envie a imagem (JPG/PNG)", type=["jpg","jpeg","png"])

        carregar_bar = st.form_submit_button('Carregar Codigo de Barras')
        
        if carregar_bar:
            if uploaded:
                img = Image.open(io.BytesIO(uploaded.read())).convert('RGB')

                # 1️⃣ Redimensiona pra tamanho consistente
                img = smart_resize(img, target_long=1200, min_long=700, max_upscale=1.6)
                st.image(img, caption="Pré-visualização", use_container_width=True)

                # 2️⃣ Se a imagem já for só a faixa, ele vai detectar mesmo assim (segurança)
                cropped = crop_bar_region(img)
                working_img = cropped if cropped is not None else img
                if cropped is not None:
                    st.image(working_img, caption="Faixa detectada (código de barras)", use_container_width=True)

                # 3️⃣ Pré-processamento para contraste
                enh = enhance_adaptive(working_img)  # usa binarização adaptativa (melhor pra fotos)
                symbols = [ZBarSymbol.I25, ZBarSymbol.CODE39, ZBarSymbol.CODE128, ZBarSymbol.EAN13, ZBarSymbol.EAN8]

                # 4️⃣ Tenta leitura em 4 rotações
                rot, dec = try_decode_rotations(enh, symbols)

                if not dec:
                    st.error("❌ Não consegui ler. Tente aproximar ou focar melhor.")
                else:
                    # st.write(f"Rotação usada: {rot}°")
                    codigos = [d.data.decode("utf-8", errors="ignore").strip() for d in dec]

                    st.subheader("Leituras encontradas:")
                    for c in codigos:
                        st.code(c)

                    codigo_final = None
                    # 1) Prioriza 44 dígitos numéricos (código de barras puro)
                    for c in codigos:
                        s = "".join(ch for ch in c if ch.isdigit())
                        if len(s) == 44:
                            codigo_final = s
                            break

                    # 2) Se não achou, tenta converter 47 (linha digitável) -> 44
                    if codigo_final is None:
                        for c in codigos:
                            s = "".join(ch for ch in c if ch.isdigit())
                            if len(s) == 47:
                                try:
                                    codigo_final = linha_digitavel_para_codigo_barras(s)
                                    break
                                except Exception:
                                    pass

                    if codigo_final:
                        # valida e mostra infos
                        if validar_boleto(codigo_final):
                            info = extrair_info_boleto(codigo_final)
                            st.success(
                                f"✅ Boleto válido! Banco {info['banco']}, "
                                f"valor R$ {info['valor']:.2f}, "
                                f"vencimento {info['vencimento'] or '—'}"
                            )
                        else:
                            st.warning("⚠️ 44 dígitos detectados, mas DV geral inválido.")

                        st.code(codigo_final)
                        st.session_state['barras'] = codigo_final
                    else:
                        st.warning("Li código(s), mas nenhum em formato reconhecido (44 ou 47 dígitos).")

            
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


