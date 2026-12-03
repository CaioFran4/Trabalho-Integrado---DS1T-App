import time
import streamlit as st
from ui_tema import aplicar_tema_italiano, get_logo_base64, get_nome_restaurante
from database import (
    conectar,
    inicializar_banco,
    despachar_pedido_cozinha_para_entrega,
    verificar_e_consumir_estoque_prato,
    gerar_pedido_simulado_apresentacao,
)

st.set_page_config(page_title="Cozinha - La Pasta", layout="wide", initial_sidebar_state="collapsed")
aplicar_tema_italiano("cozinha")
inicializar_banco()

if not st.session_state.get("funcionario_logado"):
    st.warning("Acesso restrito a funcionários da cozinha.")
    if st.button("Ir para o Login", type="primary"):
        st.switch_page("la_pasta_login.py")
    st.stop()

st.markdown("""
    <style>
    .cozinha-topo {
        background: #1B3B2B;
        border: 1px solid #142B20;
        border-radius: 12px;
        padding: 12px 18px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 14px;
        color: #FFFFFF;
    }
    .cozinha-brand {
        display: flex;
        align-items: center;
        gap: 12px;
    }
    .cozinha-logo {
        width: 44px;
        height: 44px;
        border-radius: 8px;
        object-fit: cover;
        border: 2px solid #F3D27A;
    }
    .cozinha-badge {
        background: #8F1D1D;
        color: #FFFFFF;
        font-weight: 800;
        padding: 6px 14px;
        border-radius: 8px;
        letter-spacing: 0.04em;
        font-size: 0.92rem;
    }
    .cozinha-img-box {
        height: 110px;
        background: #F7F4EE;
        border: 1px solid #E2D9C8;
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        margin-bottom: 10px;
        overflow: hidden;
    }
    .cozinha-status-preparando {
        background: #C9972C;
        color: #26211D;
        font-weight: 800;
        text-align: center;
        padding: 7px 10px;
        border-radius: 8px;
        font-size: 0.86rem;
        margin-bottom: 8px;
    }
    .cozinha-status-pronto {
        background: #1E5631;
        color: #FFFFFF;
        font-weight: 800;
        text-align: center;
        padding: 7px 10px;
        border-radius: 8px;
        font-size: 0.86rem;
        margin-bottom: 8px;
    }
    .pgto-tag {
        background: #EFE9DC;
        border: 1px solid #D3C7B2;
        color: #26211D;
        font-weight: 700;
        font-size: 0.82rem;
        padding: 4px 10px;
        border-radius: 6px;
        display: inline-block;
        margin-bottom: 8px;
    }
    </style>
""", unsafe_allow_html=True)

nome_rest = get_nome_restaurante()
logo_b64 = get_logo_base64()
id_func = st.session_state.get("funcionario_logado", "")

logo_tag = (
    f'<img src="data:image/jpeg;base64,{logo_b64}" class="cozinha-logo" alt="{nome_rest}">'
    if logo_b64 else
    '<div style="width:44px;height:44px;border-radius:8px;background:#8F1D1D;color:#FFF;display:flex;align-items:center;justify-content:center;font-weight:800;">LP</div>'
)

col_hdr, col_sair = st.columns([5.2, 0.8])
with col_hdr:
    st.markdown(
        f"""
        <div class="cozinha-topo">
            <div class="cozinha-brand">
                {logo_tag}
                <div>
                    <div style="font-weight:800; font-size:1.05rem; color:#F3D27A;">{nome_rest}</div>
                    <div style="font-size:0.82rem; color:#D8E6DF;">Funcionário ID: <b>{id_func}</b></div>
                </div>
            </div>
            <div class="cozinha-badge">🍽️ COZINHA</div>
        </div>
        """,
        unsafe_allow_html=True
    )
with col_sair:
    st.write("")
    if st.button("Sair", use_container_width=True):
        del st.session_state["funcionario_logado"]
        st.switch_page("la_pasta_login.py")

if "aba_funcionario" not in st.session_state:
    st.session_state.aba_funcionario = "preparo"

nav1, nav2 = st.columns(2, gap="small")
with nav1:
    if st.button(
        "🍳 Pedidos na Cozinha (Preparo)",
        type="primary" if st.session_state.aba_funcionario == "preparo" else "secondary",
        use_container_width=True
    ):
        st.session_state.aba_funcionario = "preparo"
        st.rerun()
with nav2:
    if st.button(
        "📲 Novos Pedidos de Clientes (Apresentação 20-42s)",
        type="primary" if st.session_state.aba_funcionario == "recebidos" else "secondary",
        use_container_width=True
    ):
        st.session_state.aba_funcionario = "recebidos"
        st.rerun()

if "coz_erro_msg" in st.session_state and st.session_state.coz_erro_msg:
    st.error(st.session_state.coz_erro_msg)
    if st.button("Fechar aviso", key="fechar_aviso_coz"):
        st.session_state.coz_erro_msg = ""
        st.rerun()

if "coz_ok_msg" in st.session_state and st.session_state.coz_ok_msg:
    st.success(st.session_state.coz_ok_msg)
    st.session_state.coz_ok_msg = ""

st.write("")

# =========================================================
# TELA 1: PEDIDOS NA COZINHA (PREPARO E ENVIO AO GERENTE)
# =========================================================
if st.session_state.aba_funcionario == "preparo":
    filtro_pedido = st.text_input(
        "Filtrar Pedido",
        placeholder="Buscar por código (#1201) ou prato...",
        label_visibility="collapsed",
        key="filtro_coz_prep"
    )
    st.write("")

    conn = conectar()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, codigo_pedido, prato_nome, quantidade, observacao, meio_pagamento, status_cozinha
        FROM pedidos_cozinha
        WHERE status_cozinha != 'CONCLUIDO' AND COALESCE(enviado_gerente, 0) = 0
        ORDER BY id ASC
    """)
    todos_pedidos = cur.fetchall()
    conn.close()

    if filtro_pedido:
        termo = filtro_pedido.strip().lower()
        filtrados = [
            p for p in todos_pedidos
            if termo in str(p[1]).lower() or termo in str(p[2]).lower() or termo in str(p[4]).lower()
        ]
    else:
        filtrados = todos_pedidos

    por_pagina = 6
    total_pags = max(1, (len(filtrados) + por_pagina - 1) // por_pagina)
    if "coz_pag" not in st.session_state:
        st.session_state.coz_pag = 1
    if st.session_state.coz_pag > total_pags:
        st.session_state.coz_pag = total_pags

    inicio_idx = (st.session_state.coz_pag - 1) * por_pagina
    pagina_itens = filtrados[inicio_idx:inicio_idx + por_pagina]

    if not pagina_itens:
        st.info("Nenhum pedido pendente na cozinha no momento.")
    else:
        for linha_i in range(0, len(pagina_itens), 3):
            cols = st.columns(3, gap="medium")
            for idx_c in range(3):
                pos = linha_i + idx_c
                if pos >= len(pagina_itens):
                    continue
                pid_c, cod_c, prato_c, qtd_c, obs_c, pgto_c, st_c = pagina_itens[pos]
                ok_est_atual, msg_est_atual = verificar_e_consumir_estoque_prato(prato_c, qtd_c, consumir=False)

                with cols[idx_c]:
                    with st.container(border=True):
                        st.markdown(f"<div style='font-weight:800; color:#8F1D1D; font-size:0.95rem;'>{cod_c} — {prato_c}</div>", unsafe_allow_html=True)
                        st.caption(f"Qtd: {qtd_c}" + (f" • {obs_c}" if obs_c else ""))
                        st.markdown(f"<div class='pgto-tag'>💳 Pagamento: {pgto_c or 'Pix'}</div>", unsafe_allow_html=True)

                        if not ok_est_atual:
                            st.warning("⚠️ Faltam ingredientes no estoque! Compre mais itens para concluir este pedido.")

                        img_html = (
                            f'<img src="data:image/jpeg;base64,{logo_b64}" style="max-height:95px; border-radius:6px; object-fit:contain;">'
                            if logo_b64 else '<span style="color:#665D54;">🍽️</span>'
                        )
                        st.markdown(f'<div class="cozinha-img-box">{img_html}</div>', unsafe_allow_html=True)

                        if st_c == "PRONTO":
                            st.markdown('<div class="cozinha-status-pronto">STATUS: PRONTO</div>', unsafe_allow_html=True)
                        else:
                            st.markdown('<div class="cozinha-status-preparando">STATUS: PREPARANDO</div>', unsafe_allow_html=True)

                        b_st1, b_st2 = st.columns(2)
                        with b_st1:
                            if st.button("Preparando", key=f"prep_{pid_c}", use_container_width=True):
                                conn = conectar()
                                cur = conn.cursor()
                                cur.execute("UPDATE pedidos_cozinha SET status_cozinha = 'PREPARANDO' WHERE id = ?", (pid_c,))
                                conn.commit()
                                conn.close()
                                st.rerun()
                        with b_st2:
                            if st.button("Pronto", key=f"pronto_{pid_c}", use_container_width=True):
                                conn = conectar()
                                cur = conn.cursor()
                                cur.execute("UPDATE pedidos_cozinha SET status_cozinha = 'PRONTO' WHERE id = ?", (pid_c,))
                                conn.commit()
                                conn.close()
                                st.rerun()

                        if st.button("Concluir e enviar ao gerente", key=f"conc_coz_{pid_c}", type="primary", use_container_width=True):
                            ok_desp, msg_desp = despachar_pedido_cozinha_para_entrega(
                                cod_c, prato_c, qtd_c, obs_c, meio_pagamento=pgto_c
                            )
                            if not ok_desp:
                                st.session_state.coz_erro_msg = msg_desp
                                st.rerun()
                            else:
                                conn = conectar()
                                cur = conn.cursor()
                                cur.execute("""
                                    UPDATE pedidos_cozinha
                                    SET status_cozinha = 'CONCLUIDO', enviado_gerente = 1
                                    WHERE id = ?
                                """, (pid_c,))
                                conn.commit()
                                conn.close()
                                st.session_state.coz_ok_msg = msg_desp
                                st.rerun()

    st.write("")
    p_esq, p_meio, p_dir = st.columns([2, 2, 2])
    with p_esq:
        if st.button("‹", key="pag_ant_coz", disabled=(st.session_state.coz_pag <= 1), use_container_width=True):
            st.session_state.coz_pag -= 1
            st.rerun()
    with p_meio:
        st.markdown(f"<div style='text-align:center; font-weight:700; padding-top:6px;'>Lista {st.session_state.coz_pag}/{total_pags}</div>", unsafe_allow_html=True)
    with p_dir:
        if st.button("›", key="pag_prox_coz", disabled=(st.session_state.coz_pag >= total_pags), use_container_width=True):
            st.session_state.coz_pag += 1
            st.rerun()

# =========================================================
# TELA 2: NOVOS PEDIDOS DE CLIENTES (APRESENTAÇÃO 20-42s)
# =========================================================
else:
    criado_agora, tempo_info = gerar_pedido_simulado_apresentacao(forcar=False)

    t_esq, t_dir = st.columns([3.5, 1.5])
    with t_esq:
        st.markdown("<h3 style='color:#8F1D1D; margin:0;'>Pedidos Recebidos de Clientes (Apresentação)</h3>", unsafe_allow_html=True)
        st.caption(f"Um novo pedido com meio de pagamento aleatório surge automaticamente a cada 20-42 segundos (próximo em ~{tempo_info}s).")
    with t_dir:
        if st.button("Simular pedido agora", type="primary", use_container_width=True):
            gerar_pedido_simulado_apresentacao(forcar=True)
            st.rerun()

    st.write("")

    conn = conectar()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, codigo_pedido, prato_nome, quantidade, observacao, meio_pagamento, status_cozinha, data_criacao
        FROM pedidos_cozinha
        WHERE status_cozinha != 'CONCLUIDO' AND COALESCE(enviado_gerente, 0) = 0
        ORDER BY id DESC
    """)
    pedidos_recebidos = cur.fetchall()
    conn.close()

    if not pedidos_recebidos:
        st.info("Aguardando novos pedidos dos clientes...")
    else:
        for linha_i in range(0, len(pedidos_recebidos), 3):
            cols = st.columns(3, gap="medium")
            for idx_c in range(3):
                pos = linha_i + idx_c
                if pos >= len(pedidos_recebidos):
                    continue
                pid_r, cod_r, prato_r, qtd_r, obs_r, pgto_r, st_r, dt_r = pedidos_recebidos[pos]
                ok_est_r, msg_est_r = verificar_e_consumir_estoque_prato(prato_r, qtd_r, consumir=False)

                with cols[idx_c]:
                    with st.container(border=True):
                        st.markdown(f"<div style='font-weight:800; color:#1E5631; font-size:0.98rem;'>Pedido {cod_r}</div>", unsafe_allow_html=True)
                        st.markdown(f"**Prato:** {prato_r} (x{qtd_r})")
                        if obs_r:
                            st.write(f"**Cliente / Local:** {obs_r}")
                        st.markdown(
                            f"<div class='pgto-tag'>💳 Meio de pagamento do cliente: <b>{pgto_r or 'Pix'}</b></div>",
                            unsafe_allow_html=True
                        )
                        st.write(f"Situação atual: **{st_r}**")

                        if not ok_est_r:
                            st.error("Faltam ingredientes no estoque para preparar este pedido! Compre mais itens no estoque.")
                        else:
                            if st.button("Preparar e Enviar ao Gerente", key=f"sim_env_{pid_r}", type="primary", use_container_width=True):
                                ok_d, msg_d = despachar_pedido_cozinha_para_entrega(
                                    cod_r, prato_r, qtd_r, obs_r, meio_pagamento=pgto_r
                                )
                                if not ok_d:
                                    st.session_state.coz_erro_msg = msg_d
                                    st.rerun()
                                else:
                                    conn = conectar()
                                    cur = conn.cursor()
                                    cur.execute("""
                                        UPDATE pedidos_cozinha
                                        SET status_cozinha = 'CONCLUIDO', enviado_gerente = 1
                                        WHERE id = ?
                                    """, (pid_r,))
                                    conn.commit()
                                    conn.close()
                                    st.session_state.coz_ok_msg = msg_d
                                    st.rerun()

    # Atualização automática para o modo apresentação (verifica a cada 5s se já passaram 20-42s)
    time.sleep(5)
    st.rerun()
