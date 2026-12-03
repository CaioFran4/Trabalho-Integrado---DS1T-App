import streamlit as st
import pandas as pd
from ui_tema import aplicar_tema_italiano, render_sidebar
from database import conectar

st.set_page_config(page_title="Relatórios - La Pasta", layout="wide", initial_sidebar_state="collapsed")
aplicar_tema_italiano("relatorios")

col_side, col_main = st.columns([1.2, 4.8], gap="large")

with col_side:
    render_sidebar("relatorios")

with col_main:
    st.markdown("<h2 class='titulo-secao'>Relatórios Financeiros</h2>", unsafe_allow_html=True)
    st.write("")

    conn = conectar()
    df = pd.read_sql_query("SELECT id, faturamento_bruto, despesas, lucro_liquido, data_registro FROM lucro", conn)
    conn.close()

    fat = df["faturamento_bruto"].sum() if not df.empty else 0.0
    desp = df["despesas"].sum() if not df.empty else 0.0
    luc = df["lucro_liquido"].sum() if not df.empty else 0.0

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f"<div class='card-simples destaque-vermelho'><small>Faturamento Bruto</small><h3 style='margin:4px 0 0 0; color:#8F1D1D;'>R$ {fat:,.2f}</h3></div>", unsafe_allow_html=True)
    with c2:
        st.markdown(f"<div class='card-simples destaque-dourado'><small>Despesas</small><h3 style='margin:4px 0 0 0; color:#26211D;'>R$ {desp:,.2f}</h3></div>", unsafe_allow_html=True)
    with c3:
        st.markdown(f"<div class='card-simples destaque-verde'><small>Lucro Líquido</small><h3 style='margin:4px 0 0 0; color:#1E5631;'>R$ {luc:,.2f}</h3></div>", unsafe_allow_html=True)

    with st.expander("Lançar fechamento diário"):
        with st.form("form_fechamento"):
            f1, f2 = st.columns(2)
            f_in = f1.number_input("Faturamento Bruto (R$)", min_value=0.0, value=2500.0, step=50.0)
            d_in = f2.number_input("Despesas (R$)", min_value=0.0, value=900.0, step=50.0)
            if st.form_submit_button("Salvar fechamento", type="primary"):
                conn = conectar()
                cur = conn.cursor()
                cur.execute("INSERT INTO lucro (faturamento_bruto, despesas) VALUES (?, ?)", (f_in, d_in))
                conn.commit()
                conn.close()
                st.success("Fechamento salvo!")
                st.rerun()

    with st.container(border=True):
        st.subheader("Histórico de fechamentos")
        st.dataframe(df, use_container_width=True, hide_index=True)
