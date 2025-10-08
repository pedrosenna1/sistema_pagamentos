# 📘 Sistema Financeiro (Streamlit + Supabase)

## 💡 Descrição

Este projeto é um sistema financeiro interno desenvolvido com **Streamlit** e integrado ao **Supabase**, com objetivo de gerenciar boletos e registrar datas de pagamento de forma prática e acessível via navegador. Ele conta com autenticação, controle de sessão e interface interativa.

---

## 📂 Estrutura do Projeto

```
SISTEMA FINANCEIRO/
│
├── .streamlit/                  # Configurações do Streamlit
│   ├── config.toml              # Layout e título da aplicação
│   ├── secrets.toml             # Variáveis sensíveis (conectores, chaves)
│   └── session.json             # Armazena estado da sessão (custom)
│
├── pages/                       # Módulos de navegação no Streamlit
│   ├── boletos.py               # Tela de exibição e pagamento de boletos
│   └── cadastro_data_pagamentos.py  # Cadastro de múltiplas datas de pagamento
│
├── auth.py                      # Lógica de autenticação
├── hash.py                      # Funções de hashing para senhas
├── login.py                     # Tela de login
├── session_store.py             # Gerenciamento manual de sessão
│
├── .env                         # Variáveis de ambiente
├── .gitignore                   # Arquivos e pastas ignorados pelo Git
└── README.md                    # (Este arquivo)
```

---

## 🚀 Como rodar o projeto localmente

1. Clone o repositório:

```bash
git clone https://github.com/seu-usuario/sistema-financeiro.git
cd sistema-financeiro
```

2. Instale as dependências:

```bash
pip install -r requirements.txt
```

3. Configure as variáveis:

- Preencha o `.env` com suas variáveis do Supabase
- Configure o `.streamlit/secrets.toml` com suas chaves seguras

🛡️ Configuração do .streamlit/secrets.toml

Como o arquivo secrets.toml contém dados sensíveis, ele não é versionado. Você precisa criá-lo manualmente antes de rodar o projeto.

Crie a pasta .streamlit/ na raiz do projeto (se ainda não existir).

Dentro dela, crie o arquivo secrets.toml.

Copie e edite o conteúdo abaixo:

[Credentials]
user = 'seu_usuario'
pass = 'sua_senha_criptografada_com_bcrypt'

[cookie]
name = "streamlit_auth"     # não mude
key = "uma_chave_segura"    # pode ser qualquer string aleatória
expiry_days = 1             # dias de validade do cookie

🔐 A senha precisa estar criptografada com bcrypt.
Você pode usar o script hash.py do projeto para gerar o hash.

🔧 Como gerar o hash da senha

No terminal, execute o script: python hash.py

E digite a senha desejada. O script vai retornar o hash que você deve colar no campo pass do secrets.toml.

4. Inicie o Streamlit:

```bash
streamlit run login.py
```

---

## 🔐 Autenticação

O projeto possui sistema de login simples com sessão persistente via `session_state`. A lógica está dividida entre:

- `auth.py` → validação
- `hash.py` → hashing de senhas
- `login.py` → interface de login

---

## 📦 Dependências principais

- streamlit
- python-dotenv
- supabase-py
- bcrypt / hashlib
- datetime

(Adicione outras conforme seu `requirements.txt`)

---

## ✅ Funcionalidades

- 📄 Cadastro e visualização de boletos
- 🗓️ Registro de múltiplas datas de pagamento
- 🔐 Login e controle de sessão
- 🧠 Interface interativa com paginação
- ☁️ Integração com Supabase

---

## 📌 .gitignore (itens sensíveis)

```gitignore
/.streamlit/secrets.toml
/.streamlit/session.json
/__pycache__/
.env
/backup.py
```

---

## 🙋‍♂️ Autor

Desenvolvido por **Pedro Senna**  
