import time
import streamlit as st
from ui_tema import aplicar_tema_italiano, render_sidebar
from database import conectar, inicializar_banco, processar_entregas_e_fila

st.set_page_config(page_title="Alocação - La Pasta", layout="wide", initial_sidebar_state="collapsed")
aplicar_tema_italiano("alocacao")
inicializar_banco()
processar_entregas_e_fila(time.time())

col_side, col_main = st.columns([1.2, 4.8], gap="large")

with col_side:
    render_sidebar("alocacao")

with col_main:
    h1, h2 = st.columns([3.8, 1.2])
    with h1:
        st.markdown("<h2 class='titulo-secao'>Alocação de Entregadores</h2>", unsafe_allow_html=True)
        st.caption("Sincronizado em tempo real com a Gestão de Entrega")
    with h2:
        if st.button("Novo Motoboy", type="primary", use_container_width=True):
            st.switch_page("pages/cadastro_motoboy.py")

    with st.container(border=True):
        f1, f2 = st.columns([2.5, 1.2])
        busca = f1.text_input("Buscar entregador", placeholder="Digite o nome...", label_visibility="collapsed")
        filtro_st = f2.selectbox("Status", ["Todos", "Disponivel", "Em entrega", "Indisponivel"], label_visibility="collapsed")

    conn = conectar()
    cur = conn.cursor()
    cur.execute("""
        SELECT
            m.id,
            m.nome_motoboy,
            m.telefone,
            m.placa,
            COALESCE(m.status_entrega, 'Disponivel') AS status_real,
            (
                SELECT p.ticket_id
                FROM pedidos p
                WHERE p.motoboy_id = m.id AND p.status = 'Em entrega'
                ORDER BY p.id DESC
                LIMIT 1
            ) AS ticket_ativo,
            (
                SELECT p.rua || ', ' || p.numero || ' — ' || p.bairro
                FROM pedidos p
                WHERE p.motoboy_id = m.id AND p.status = 'Em entrega'
                ORDER BY p.id DESC
                LIMIT 1
            ) AS endereco_ativo
        FROM cadastro_motoboys m
        ORDER BY m.id ASC
    """)
    motos = cur.fetchall()
    conn.close()

    for mid, nome, tel, placa, st_atual, ticket_ativo, endereco_ativo in motos:
        if ticket_ativo and st_atual == "Disponivel":
            st_atual = "Em entrega"

        if busca and busca.lower() not in nome.lower():
            continue
        if filtro_st != "Todos" and st_atual != filtro_st:
            continue

        cor_st = "#1E5631" if st_atual == "Disponivel" else ("#C9972C" if st_atual == "Em entrega" else "#A61C1C")

        with st.container(border=True):
            c1, c2 = st.columns([3.2, 1.3])
            with c1:
                st.markdown(f"<h4 style='margin:0; color:#8F1D1D;'>{nome}</h4>", unsafe_allow_html=True)
                st.write(f"Telefone: {tel} | Placa: **{placa}**")
                extra_ticket = f" • Pedido ativo: **#{ticket_ativo}**" if (st_atual == "Em entrega" and ticket_ativo) else ""
                st.markdown(
                    f"Status: <span style='color:{cor_st}; font-weight:700;'>{st_atual}</span>{extra_ticket}",
                    unsafe_allow_html=True
                )
            with c2:
                if st_atual == "Disponivel":
                    if st.button("Vincular Pedido", key=f"vinc_{mid}", type="primary", use_container_width=True):
                        conn = conectar()
                        cur = conn.cursor()
                        cur.execute("""
                            SELECT id FROM pedidos
                            WHERE status = 'Aguardando motoboy'
                            ORDER BY id ASC
                            LIMIT 1
                        """)
                        ped_fila = cur.fetchone()
                        if ped_fila:
                            cur.execute("""
                                UPDATE pedidos
                                SET motoboy_id = ?, status = 'Em entrega', inicio_ts = ?
                                WHERE id = ?
                            """, (mid, time.time(), ped_fila[0]))
                            cur.execute(
                                "UPDATE cadastro_motoboys SET status_entrega = 'Em entrega' WHERE id = ?",
                                (mid,)
                            )
                            conn.commit()
                            conn.close()
                            st.rerun()
                        else:
                            conn.close()
                            st.info("Não há pedidos aguardando na fila no momento. Crie um pedido em Gestão de Entrega.")
                elif st_atual == "Em entrega":
                    if st.button("Visualizar rota", key=f"rota_{mid}", use_container_width=True):
                        dest = endereco_ativo if endereco_ativo else "Via Roma, 142 — Bela Vista"
                        st.info(f"Rota de **{nome}**: Cantina La Pasta → {dest}.")
                else:
                    if st.button("Ativar motoboy", key=f"ativ_{mid}", use_container_width=True):
                        conn = conectar()
                        cur = conn.cursor()
                        cur.execute(
                            "UPDATE cadastro_motoboys SET status_entrega = 'Disponivel' WHERE id = ?",
                            (mid,)
                        )
                        conn.commit()
                        conn.close()
                        st.rerun()
