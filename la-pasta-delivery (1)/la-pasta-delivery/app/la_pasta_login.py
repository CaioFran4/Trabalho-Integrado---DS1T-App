import streamlit as st
from database import inicializar_banco, conectar, autenticar_funcionario_cozinha

st.set_page_config(page_title="Login - La Pasta", initial_sidebar_state="collapsed")
inicializar_banco()

st.markdown("""
    <style>
    [data-testid="stSidebar"], [data-testid="collapsedControl"] {
        display: none;
    }
    .stApp {
        background-color: #F7F4EE;
    }
    .topo-login {
        height: 6px;
        border-radius: 4px;
        background: linear-gradient(90deg, #1E5631 33%, #FFFFFF 33%, #FFFFFF 66%, #A61C1C 66%);
        margin-bottom: 16px;
    }
    </style>
    <div class="topo-login"></div>
""", unsafe_allow_html=True)

_, col_centro, _ = st.columns([1, 1.8, 1])

with col_centro:
    with st.container(border=True):
        st.markdown("<h2 style='text-align:center; color:#8F1D1D;'>Login - La Pasta</h2>", unsafe_allow_html=True)
        st.info("Gerente: **12345678** | Senha: **123** • Funcionário: ID sorteado (**00000001** a **10000000**)")

        id_user = st.text_input("Coloque seu ID:", max_chars=8)
        senha_user = st.text_input("Coloque sua senha:", type="password")

        st.write("")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Cadastrar Funcionário", use_container_width=True):
                st.switch_page("pages/cadastro_funcionario.py")
        with c2:
            if st.button("Entrar", type="primary", use_container_width=True):
                if not id_user or not senha_user:
                    st.warning("Preencha seu ID e sua senha.")
                else:
                    id_limpo = id_user.strip()
                    ok_func = autenticar_funcionario_cozinha(id_limpo, senha_user)

                    conn = conectar()
                    cur = conn.cursor()
                    cur.execute("SELECT 1 FROM usuario WHERE id_user = ? AND senha = ?", (id_limpo, senha_user))
                    ok_gerente = cur.fetchone() is not None
                    conn.close()

                    if ok_func:
                        st.session_state.funcionario_logado = id_limpo
                        if "usuario_logado" in st.session_state:
                            del st.session_state["usuario_logado"]
                        st.switch_page("pages/cozinha_pedidos.py")
                    elif ok_gerente:
                        st.session_state.usuario_logado = id_limpo
                        if "funcionario_logado" in st.session_state:
                            del st.session_state["funcionario_logado"]
                        st.switch_page("pages/dashboard.py")
                    else:
                        st.error("ID ou senha incorretos.")
