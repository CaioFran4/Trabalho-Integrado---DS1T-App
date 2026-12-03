import streamlit as st
from ui_tema import aplicar_tema_italiano, render_sidebar
from database import conectar

st.set_page_config(page_title="Cadastro de Motoboy - La Pasta", layout="wide", initial_sidebar_state="collapsed")
aplicar_tema_italiano("cadastro_motoboy")

col_side, col_main = st.columns([1.2, 4.8], gap="large")

with col_side:
    render_sidebar("cadastro_motoboy")

with col_main:
    st.markdown("<h2 class='titulo-secao'>Cadastro de Motoboy</h2>", unsafe_allow_html=True)
    st.write("")

    with st.container(border=True):
        c_form, c_foto = st.columns([1.5, 1], gap="large")
        with c_form:
            nome = st.text_input("Nome completo", placeholder="Ex: Marco Rossi")
            telefone = st.text_input("Telefone", placeholder="Ex: (11) 99887-6655")
            placa = st.text_input("Placa", placeholder="Ex: 67MO67", max_chars=8)

            st.write("")
            b1, b2 = st.columns(2)
            with b1:
                if st.button("Salvar entregador", type="primary", use_container_width=True):
                    if not nome or not telefone or not placa:
                        st.warning("Preencha nome, telefone e placa.")
                    else:
                        try:
                            conn = conectar()
                            cur = conn.cursor()
                            cur.execute(
                                "INSERT INTO cadastro_motoboys (nome_motoboy, telefone, placa, foto) VALUES (?, ?, ?, ?)",
                                (nome, telefone, placa.upper(), "")
                            )
                            conn.commit()
                            conn.close()
                            st.success("Motoboy cadastrado com sucesso!")
                        except Exception as e:
                            st.error(f"Erro ao cadastrar: {e}")
            with b2:
                if st.button("Ver alocação", use_container_width=True):
                    st.switch_page("pages/alocacao.py")

        with c_foto:
            st.markdown("<b>Foto do entregador</b>", unsafe_allow_html=True)
            foto_file = st.file_uploader("Carregar imagem", type=["png", "jpg", "jpeg"], label_visibility="collapsed")
            if foto_file:
                st.image(foto_file, use_container_width=True)
