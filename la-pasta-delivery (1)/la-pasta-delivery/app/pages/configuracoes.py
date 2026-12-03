import streamlit as st
from ui_tema import aplicar_tema_italiano, render_sidebar, get_nome_restaurante
from database import conectar

st.set_page_config(page_title="Configurações - La Pasta", layout="wide", initial_sidebar_state="collapsed")
aplicar_tema_italiano("config")

col_side, col_main = st.columns([1.2, 4.8], gap="large")

with col_side:
    render_sidebar("config")

with col_main:
    st.markdown("<h2 class='titulo-secao'>Configurações</h2>", unsafe_allow_html=True)
    st.write("")

    nome_atual = get_nome_restaurante()
    with st.container(border=True):
        novo_nome = st.text_input("Nome do restaurante", value=nome_atual)
        if st.button("Salvar", type="primary"):
            conn = conectar()
            cur = conn.cursor()
            cur.execute("UPDATE configuracoes SET nome_restaurante = ? WHERE id = 1", (novo_nome,))
            conn.commit()
            conn.close()
            st.success("Nome salvo!")
            st.rerun()
