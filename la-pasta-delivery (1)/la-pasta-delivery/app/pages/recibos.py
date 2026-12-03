import time
import streamlit as st
import pandas as pd
from ui_tema import aplicar_tema_italiano, render_sidebar
from database import conectar, inicializar_banco, processar_entregas_e_fila

st.set_page_config(page_title="Recibos - La Pasta", layout="wide", initial_sidebar_state="collapsed")
aplicar_tema_italiano("recibos")
inicializar_banco()
processar_entregas_e_fila(time.time())

def fmt_brl(valor):
    v = float(valor or 0.0)
    if v <= 0:
        return "-"
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

col_side, col_main = st.columns([1.2, 4.8], gap="large")

with col_side:
    render_sidebar("recibos")

with col_main:
    h1, h2 = st.columns([3.8, 1.2])
    with h1:
        st.markdown("<h2 class='titulo-secao'>Recibos e Comprovantes</h2>", unsafe_allow_html=True)
        st.caption("Cada entrega concluída pelo motoboy gera automaticamente um recibo com o meio de pagamento do cliente.")
    with h2:
        st.write("")
        if st.button("Atualizar recibos", use_container_width=True):
            st.rerun()

    st.write("")

    with st.container(border=True):
        f1, f2 = st.columns([1.5, 2.5])
        filtro_st = f1.selectbox("Status", ["Todos", "Aprovado", "Negado"])
        busca_cod = f2.text_input("Buscar Ticket ID ou Prato", placeholder="Ex: 1201 ou Pix")

    conn = conectar()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, ticket_id, prato_nome, quantidade, total_compra, status_recibo, meio_pagamento, data_emissao
        FROM recibos_entregas
        ORDER BY id DESC
    """)
    rows = cur.fetchall()
    conn.close()

    dados = []
    for rid, tid, prato, qtd, total_c, st_rec, meio_pgto, dt_em in rows:
        dados.append({
            "id": rid,
            "Ticket id": str(tid),
            "Prato": f"{prato} (x{int(qtd or 1)})",
            "Data de emissão": str(dt_em),
            "Total da compra": fmt_brl(total_c),
            "Status": str(st_rec),
            "Pagamento": str(meio_pgto),
        })

    filtrados = [
        d for d in dados
        if (filtro_st == "Todos" or d["Status"] == filtro_st)
        and (
            not busca_cod
            or busca_cod.lower() in d["Ticket id"].lower()
            or busca_cod.lower() in d["Prato"].lower()
            or busca_cod.lower() in d["Pagamento"].lower()
        )
    ]

    c_esq, c_dir = st.columns([1.25, 1.75], gap="large")

    with c_esq:
        if filtrados:
            opcoes_sel = [f"Ticket #{d['Ticket id']} — {d['Pagamento']}" for d in filtrados]
            escolha = st.selectbox("Selecionar recibo", opcoes_sel, label_visibility="collapsed")
            idx_sel = opcoes_sel.index(escolha)
            sel = filtrados[idx_sel]
            cor_st = "#1E5631" if sel["Status"] == "Aprovado" else "#A61C1C"
            with st.container(border=True):
                st.markdown(f"<h4 style='color:{cor_st}; margin-top:0;'>Ticket #{sel['Ticket id']}</h4>", unsafe_allow_html=True)
                st.markdown(f"<b>Status:</b> <span style='color:{cor_st};'>{sel['Status']}</span>", unsafe_allow_html=True)
                st.write("Pedido:", sel["Prato"])
                st.write("Total da compra:", sel["Total da compra"])
                st.write("Data:", sel["Data de emissão"])
                st.markdown(
                    f"<div style='margin-top:8px; padding:8px 10px; background:#F7F4EE; border-left:4px solid #1E5631; border-radius:6px;'>"
                    f"<b>Meio de pagamento:</b> {sel['Pagamento']}"
                    f"</div>",
                    unsafe_allow_html=True
                )
        else:
            st.info("Nenhum recibo encontrado para esse filtro.")

    with c_dir:
        if filtrados:
            df_exib = pd.DataFrame(filtrados)[["Ticket id", "Prato", "Data de emissão", "Total da compra", "Pagamento", "Status"]]
            st.dataframe(df_exib, use_container_width=True, hide_index=True)
