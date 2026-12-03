import random
import time
import streamlit as st
from ui_tema import aplicar_tema_italiano, render_sidebar
from database import conectar, inicializar_banco, processar_entregas_e_fila, registrar_pedido_recente_dashboard, verificar_e_consumir_estoque_prato, MEIOS_PAGAMENTO_PADRAO

st.set_page_config(page_title="Gestão de Entrega - La Pasta", layout="wide", initial_sidebar_state="collapsed")
aplicar_tema_italiano("entregas")
inicializar_banco()

now_ts = time.time()
processar_entregas_e_fila(now_ts)

def fmt_tempo(segundos):
    seg = max(0, int(segundos))
    mins = seg // 60
    segs = seg % 60
    return f"{mins:02d}:{segs:02d}"

col_side, col_main = st.columns([1.2, 4.8], gap="large")

with col_side:
    render_sidebar("entregas")

with col_main:
    topo_esq, topo_dir = st.columns([3.5, 1.5])
    with topo_esq:
        st.markdown("<h2 class='titulo-secao'>Gestão de Entrega</h2>", unsafe_allow_html=True)
        st.caption("Pedidos na esquerda • Motoboys na direita • Cronômetro automático de 2 a 8 minutos")
    with topo_dir:
        st.write("")
        if st.button("Atualizar cronômetros", use_container_width=True):
            st.rerun()

    st.write("")

    # Carregar pratos do cardápio para seleção no novo pedido
    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT nome_prod FROM produtos WHERE categoria IN ('Massa', 'bebidas') ORDER BY id ASC")
    pratos_rows = [r[0] for r in cur.fetchall()]
    conn.close()
    opcoes_pratos = pratos_rows if pratos_rows else [
        "Spaghetti alla Carbonara",
        "Risotto ai Funghi Porcini",
        "Lasagna alla Bolognese",
        "Gnocchi ao Pesto Genovese",
        "Vinho Chianti Classico DOCG",
    ]

    # Layout principal: Esquerda = Área de Pedidos | Direita = Motoboys
    col_pedidos, col_motoboys = st.columns([3.4, 2.2], gap="large")

    with col_pedidos:
        with st.container(border=True):
            st.markdown("<h4 style='margin-top:0; color:#8F1D1D;'>Novo Pedido Manual</h4>", unsafe_allow_html=True)
            with st.form("form_novo_pedido_entrega", clear_on_submit=True):
                c1, c2, c3 = st.columns([1.8, 2.0, 1.0])
                cliente_nome = c1.text_input("Cliente", placeholder="Ex: Giulia Conti")
                prato_escolhido = c2.selectbox("Prato / Item", opcoes_pratos)
                qtd_item = c3.number_input("Qtd", min_value=1, max_value=100, value=1, step=1)

                e1, e2, e3 = st.columns([2.2, 1.0, 1.6])
                rua = e1.text_input("Rua", placeholder="Ex: Via Roma")
                numero = e2.text_input("Número", placeholder="Ex: 142")
                bairro = e3.text_input("Bairro", placeholder="Ex: Bela Vista")

                enviado = st.form_submit_button("Criar e despachar pedido", type="primary", use_container_width=True)
                if enviado:
                    ok_estoque, msg_estoque = verificar_e_consumir_estoque_prato(prato_escolhido, int(qtd_item), consumir=True)
                    if not ok_estoque:
                        st.error(msg_estoque)
                    else:
                        pgto_manual = random.choice(MEIOS_PAGAMENTO_PADRAO)
                        agora = time.time()
                        processar_entregas_e_fila(agora)
                        duracao_aleatoria = random.randint(2 * 60, 8 * 60)  # 2 a 8 minutos em segundos
                        ticket_num = random.randint(2000, 9999)
    
                        conn = conectar()
                        cur = conn.cursor()
                        cur.execute("""
                            SELECT id FROM cadastro_motoboys
                            WHERE COALESCE(status_entrega, 'Disponivel') = 'Disponivel'
                            ORDER BY id ASC
                            LIMIT 1
                        """)
                        moto_disp = cur.fetchone()
    
                        if moto_disp:
                            moto_id = moto_disp[0]
                            status_ped = "Em entrega"
                            inicio_val = agora
                            cur.execute("""
                                INSERT INTO pedidos
                                (ticket_id, motoboy_id, cliente_nome, prato_nome, quantidade_item, rua, numero, bairro, cidade, complemento, status, duracao_seg, inicio_ts, contabilizado_hoje)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'São Paulo', '', ?, ?, ?, 0)
                            """, (
                                ticket_num,
                                moto_id,
                                cliente_nome.strip() or "Cliente Balcão",
                                prato_escolhido,
                                int(qtd_item),
                                rua.strip() or "Rua Augusta",
                                numero.strip() or "100",
                                bairro.strip() or "Consolação",
                                status_ped,
                                duracao_aleatoria,
                                inicio_val,
                            ))
                            cur.execute("""
                                UPDATE cadastro_motoboys
                                SET status_entrega = 'Em entrega'
                                WHERE id = ?
                            """, (moto_id,))
                            msg = f"Pedido #{ticket_num} criado com {duracao_aleatoria // 60}m{duracao_aleatoria % 60:02d}s e atribuído a um motoboy (Em entrega)!"
                        else:
                            status_ped = "Aguardando motoboy"
                            inicio_val = None
                            cur.execute("""
                                INSERT INTO pedidos
                                (ticket_id, motoboy_id, cliente_nome, prato_nome, quantidade_item, rua, numero, bairro, cidade, complemento, status, duracao_seg, inicio_ts, contabilizado_hoje)
                                VALUES (?, NULL, ?, ?, ?, ?, ?, ?, 'São Paulo', '', ?, ?, NULL, 0)
                            """, (
                                ticket_num,
                                cliente_nome.strip() or "Cliente Balcão",
                                prato_escolhido,
                                int(qtd_item),
                                rua.strip() or "Rua Augusta",
                                numero.strip() or "100",
                                bairro.strip() or "Consolação",
                                status_ped,
                                duracao_aleatoria,
                            ))
                            msg = f"Nenhum motoboy disponível no momento. Pedido #{ticket_num} armazenado na fila e iniciará assim que um motoboy liberar!"
    
                        cur.execute("""
                            INSERT INTO pedidos_cozinha
                            (pedido_id, codigo_pedido, prato_nome, quantidade, observacao, status_cozinha, enviado_gerente)
                            VALUES (NULL, ?, ?, ?, ?, 'PREPARANDO', 0)
                        """, (
                            f"#{ticket_num}",
                            prato_escolhido,
                            int(qtd_item),
                            f"{cliente_nome.strip() or 'Cliente Balcão'} — {bairro.strip() or 'Consolação'}"
                        ))
                        conn.commit()
                        conn.close()
                        registrar_pedido_recente_dashboard(prato_escolhido, status_ped)
                        st.success(msg)
                        st.rerun()

        st.write("")
        st.markdown("<h4 style='margin-top:0; color:#1E5631;'>Fila e Histórico de Pedidos</h4>", unsafe_allow_html=True)

        conn = conectar()
        cur = conn.cursor()
        cur.execute("""
            SELECT
                p.id,
                p.ticket_id,
                p.cliente_nome,
                p.prato_nome,
                COALESCE(p.quantidade_item, 1),
                p.rua,
                p.numero,
                p.bairro,
                p.status,
                p.duracao_seg,
                p.inicio_ts,
                m.nome_motoboy,
                m.placa
            FROM pedidos p
            LEFT JOIN cadastro_motoboys m ON p.motoboy_id = m.id
            ORDER BY
                CASE p.status
                    WHEN 'Em entrega' THEN 1
                    WHEN 'Aguardando motoboy' THEN 2
                    ELSE 3
                END,
                p.id DESC
        """)
        pedidos = cur.fetchall()
        conn.close()

        for pid, ticket, cli, prato, qtd_p, rua, num, bairro, status, dur_seg, ini_ts, nome_moto, placa in pedidos:
            if status == "Em entrega":
                cor_st = "#C9972C"
                restante = max(0, int((dur_seg or 240) - (now_ts - (ini_ts or now_ts))))
                info_cron = f"⏱️ Tempo restante: <b>{fmt_tempo(restante)}</b>"
            elif status == "Aguardando motoboy":
                cor_st = "#8F1D1D"
                dur_min = int((dur_seg or 240) // 60)
                info_cron = f"📦 Armazenado na fila • Duração prevista ao iniciar: <b>{dur_min} min</b>"
            elif status == "Entregue":
                cor_st = "#1E5631"
                info_cron = "✅ Entregue (+1 em Pedidos Hoje)"
            else:
                cor_st = "#A61C1C"
                info_cron = "❌ Cancelado"

            moto_txt = f"{nome_moto} ({placa})" if nome_moto else "Aguardando liberação de motoboy"

            with st.container(border=True):
                t1, t2 = st.columns([3.4, 1.4])
                with t1:
                    st.markdown(f"<b>Pedido #{ticket}</b> — {cli} • <i>{prato} (x{qtd_p})</i>", unsafe_allow_html=True)
                    st.write(f"Endereço: {rua}, {num} — {bairro}")
                    st.markdown(f"<small>Entregador: <b>{moto_txt}</b> &nbsp;|&nbsp; {info_cron}</small>", unsafe_allow_html=True)
                with t2:
                    st.markdown(
                        f"<div style='text-align:right; color:{cor_st}; font-weight:700; margin-bottom:6px;'>{status}</div>",
                        unsafe_allow_html=True
                    )
                    if status in ("Em entrega", "Aguardando motoboy"):
                        if st.button("Cancelar pedido", key=f"canc_ped_{pid}", use_container_width=True):
                            conn = conectar()
                            cur = conn.cursor()
                            cur.execute("SELECT motoboy_id, prato_nome FROM pedidos WHERE id = ?", (pid,))
                            row_m_info = cur.fetchone()
                            row_m = (row_m_info[0],) if row_m_info else None
                            prato_canc = row_m_info[1] if (row_m_info and row_m_info[1]) else "Prato La Pasta"
                            cur.execute("UPDATE pedidos SET status = 'Cancelado', inicio_ts = NULL WHERE id = ?", (pid,))
                            if row_m and row_m[0] is not None:
                                cur.execute("UPDATE cadastro_motoboys SET status_entrega = 'Disponivel' WHERE id = ?", (row_m[0],))
                            conn.commit()
                            conn.close()
                            registrar_pedido_recente_dashboard(prato_canc, "Cancelado")
                            processar_entregas_e_fila(time.time())
                            st.rerun()

    with col_motoboys:
        st.markdown("<h4 style='margin-top:0; color:#1E5631;'>Motoboys</h4>", unsafe_allow_html=True)

        conn = conectar()
        cur = conn.cursor()
        cur.execute("""
            SELECT m.id, m.nome_motoboy, m.telefone, m.placa, COALESCE(m.status_entrega, 'Disponivel'),
                   (SELECT ticket_id FROM pedidos p WHERE p.motoboy_id = m.id AND p.status = 'Em entrega' ORDER BY p.id DESC LIMIT 1)
            FROM cadastro_motoboys m
            ORDER BY m.id ASC
        """)
        motos = cur.fetchall()
        conn.close()

        for mid, nome_m, tel_m, placa_m, st_m, ticket_atual in motos:
            cor_m = "#1E5631" if st_m == "Disponivel" else ("#C9972C" if st_m == "Em entrega" else "#A61C1C")
            extra_m = f"<br><small>Pedido ativo: <b>#{ticket_atual}</b></small>" if (st_m == "Em entrega" and ticket_atual) else ""

            with st.container(border=True):
                st.markdown(f"<h5 style='margin:0; color:#8F1D1D;'>{nome_m}</h5>", unsafe_allow_html=True)
                st.write(f"Tel: {tel_m} • Placa: **{placa_m}**")
                st.markdown(
                    f"Status: <span style='color:{cor_m}; font-weight:700;'>{st_m}</span>{extra_m}",
                    unsafe_allow_html=True
                )
