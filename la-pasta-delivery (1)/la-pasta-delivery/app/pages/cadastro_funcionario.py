import streamlit as st
from database import inicializar_banco, cadastrar_funcionario_cozinha

st.set_page_config(page_title="Cadastro Funcionário - La Pasta", initial_sidebar_state="collapsed")
inicializar_banco()

st.markdown("""
    <style>
    [data-testid="stSidebar"], [data-testid="collapsedControl"] {
        display: none;
    }
    .stApp {
        background-color: #F7F4EE;
    }
    .topo-func {
        height: 6px;
        border-radius: 4px;
        background: linear-gradient(90deg, #1E5631 33%, #FFFFFF 33%, #FFFFFF 66%, #A61C1C 66%);
        margin-bottom: 16px;
    }
    </style>
    <div class="topo-func"></div>
""", unsafe_allow_html=True)

_, col_centro, _ = st.columns([1, 1.8, 1])

with col_centro:
    with st.container(border=True):
        st.markdown("<h2 style='text-align:center; color:#8F1D1D;'>Cadastro - Funcionário da Cozinha</h2>", unsafe_allow_html=True)
        st.caption("Seu ID (00000001 a 10000000) e sua senha ficam salvos permanentemente no sistema.")

        if "func_id_gerado" in st.session_state:
            st.success("Funcionário cadastrado e salvo com sucesso!")
            st.info(f"Anote seu ID de login: **{st.session_state.func_id_gerado}**")
            if st.button("Entrar na Área da Cozinha", type="primary", use_container_width=True):
                st.session_state.funcionario_logado = st.session_state.func_id_gerado
                if "usuario_logado" in st.session_state:
                    del st.session_state["usuario_logado"]
                del st.session_state["func_id_gerado"]
                st.switch_page("pages/cozinha_pedidos.py")
        else:
            senha1 = st.text_input("Crie sua senha de funcionário:", type="password")
            senha2 = st.text_input("Confirme sua senha:", type="password")

            st.write("")
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Voltar ao Login", use_container_width=True):
                    st.switch_page("la_pasta_login.py")
            with c2:
                if st.button("Cadastrar Funcionário", type="primary", use_container_width=True):
                    if not senha1:
                        st.warning("Crie uma senha para continuar.")
                    elif senha1 != senha2:
                        st.error("As senhas não coincidem.")
                    else:
                        novo_id_func = cadastrar_funcionario_cozinha(senha1)
                        st.session_state.func_id_gerado = novo_id_func
                        st.rerun()
