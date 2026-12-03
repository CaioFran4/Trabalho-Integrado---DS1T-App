import streamlit as st
from ui_tema import aplicar_tema_italiano, render_sidebar
import time
from database import conectar, inicializar_banco, processar_entregas_e_fila

st.set_page_config(page_title="Gestão de Produtos - La Pasta", layout="wide", initial_sidebar_state="collapsed")
aplicar_tema_italiano("produtos")
inicializar_banco()
processar_entregas_e_fila(time.time())

EQUIV_POR_KG = {
    "tomate": (15, 24.90),
    "massa grano duro": (10, 36.00),
    "guanciale": (20, 84.00),
    "pecorino": (25, 96.00),
    "parmigiano": (25, 89.00),
    "funghi": (40, 118.00),
    "arroz": (16, 32.00),
    "carne": (10, 46.00),
    "ragu": (10, 46.00),
}

def obter_dados_kg(nome_prod, un_kg_db, custo_kg_db):
    nome_l = (nome_prod or "").lower()
    for chave, (un_pad, custo_pad) in EQUIV_POR_KG.items():
        if chave in nome_l:
            un_final = int(un_kg_db) if (un_kg_db and int(un_kg_db) > 0) else un_pad
            custo_final = float(custo_kg_db) if (custo_kg_db and float(custo_kg_db) > 0) else custo_pad
            return un_final, custo_final
    return (int(un_kg_db) if un_kg_db else 15), (float(custo_kg_db) if custo_kg_db else 30.00)

def fmt_brl(valor):
    return f"R$ {float(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

col_side, col_main = st.columns([1.2, 4.8], gap="large")

with col_side:
    render_sidebar("produtos")

with col_main:
    st.markdown("<h2 class='titulo-secao'>Gestão de Produtos (Estoque de Ingredientes)</h2>", unsafe_allow_html=True)
    st.caption("Controle de ingredientes da cozinha • Clique em 'Adicionar ao estoque' para comprar por kg")
    st.write("")

    with st.container(border=True):
        f1, f2, f3 = st.columns([1.4, 1.4, 2.2])
        filtro_status = f1.selectbox("Status", ["Todos", "Disponivel", "Indisponivel"])
        ordenar = f2.selectbox("Ordenar estoque", ["Padrão", "Menor Estoque", "Maior Estoque"])
        busca = f3.text_input("Buscar ingrediente", placeholder="Nome do ingrediente...")

    with st.expander("Cadastrar novo ingrediente"):
        with st.form("form_novo_ingrediente"):
            c1, c2, c3, c4 = st.columns(4)
            nome = c1.text_input("Nome do ingrediente")
            st_prod = c2.selectbox("Status", ["Disponivel", "Indisponivel"])
            un_kg_novo = c3.number_input("Equivalente 1 kg (un)", min_value=1, value=15, step=1)
            custo_kg_novo = c4.number_input("Valor 1 kg (R$)", min_value=0.0, value=30.00, step=1.00, format="%.2f")
            desc_nova = st.text_input("Descrição / uso nos pratos")
            if st.form_submit_button("Salvar ingrediente", type="primary"):
                if nome:
                    conn = conectar()
                    cur = conn.cursor()
                    cur.execute(
                        """INSERT INTO produtos
                           (nome_prod, descricao, categoria, status, preco, estoque_un, un_por_kg, custo_kg)
                           VALUES (?, ?, 'igrediente', ?, ?, 0, ?, ?)""",
                        (nome, desc_nova or "Ingrediente da cozinha", st_prod, float(custo_kg_novo), int(un_kg_novo), float(custo_kg_novo))
                    )
                    conn.commit()
                    conn.close()
                    st.success("Ingrediente cadastrado!")
                    st.rerun()
                else:
                    st.warning("Informe o nome do ingrediente.")

    st.write("")

    conn = conectar()
    cur = conn.cursor()
    sql = """
        SELECT id, nome_prod, descricao, status, estoque_un, un_por_kg, custo_kg
        FROM produtos
        WHERE categoria = 'igrediente'
    """
    if ordenar == "Menor Estoque":
        sql += " ORDER BY estoque_un ASC"
    elif ordenar == "Maior Estoque":
        sql += " ORDER BY estoque_un DESC"
    cur.execute(sql)
    ingredientes = cur.fetchall()

    cur.execute("""
        SELECT
            p.id,
            p.ticket_id,
            COALESCE(NULLIF(TRIM(p.prato_nome), ''), pr.nome_prod, 'Pedido La Pasta') AS produto,
            p.status,
            p.data_pedido,
            p.rua,
            p.numero,
            p.bairro,
            COALESCE(p.quantidade_item, hp.quantidade, 1) AS quantidade,
            COALESCE(
                hp.preco_unitario,
                (SELECT preco FROM produtos WHERE nome_prod = p.prato_nome LIMIT 1),
                pr.preco,
                0.0
            ) AS preco_unitario
        FROM pedidos p
        LEFT JOIN historico_pedidos hp ON p.id = hp.pedido_id
        LEFT JOIN produtos pr ON hp.produto_id = pr.id
        ORDER BY p.id DESC
    """)
    pedidos_db = cur.fetchall()
    conn.close()

    conn_c = conectar()
    cur_c = conn_c.cursor()
    cur_c.execute("""
        SELECT id, codigo_pedido, prato_nome, quantidade, observacao, status_cozinha, data_criacao
        FROM pedidos_cozinha
        WHERE status_cozinha = 'CONCLUIDO' OR enviado_gerente = 1
        ORDER BY id DESC
    """)
    concluidos_coz = cur_c.fetchall()
    conn_c.close()

    def normalizar_status_gestao(st_raw):
        st_l = str(st_raw or "").strip().lower()
        if st_l in ("em entrega", "em andamento"):
            return "Em andamento", "Em andamento"
        if st_l in ("aguardando motoboy", "disponivel", "disponiveis", "disponíveis"):
            return "Disponíveis", "Aguardando motoboy (Disponível)"
        if st_l == "entregue":
            return "Entregue", "Entregue"
        if st_l == "cancelado":
            return "Cancelado", "Cancelado"
        return st_raw, st_raw

    pedidos_recentes = []

    for pid, ticket_id, prato, st_ped, data_ped, rua, num, bairro, qtd, v_unit in pedidos_db:
        hora_str = str(data_ped)[11:16] if data_ped and len(str(data_ped)) >= 16 else "21:30"
        data_str = str(data_ped)[:10] if data_ped and len(str(data_ped)) >= 10 else "18/11/2026"
        subtotal = float(qtd or 1) * float(v_unit or 0.0)
        st_grupo, st_exibicao = normalizar_status_gestao(st_ped)
        pedidos_recentes.append({
            "codigo": f"#{ticket_id if ticket_id else (1200 + int(pid))}",
            "ticket": ticket_id,
            "prato": prato,
            "status_grupo": st_grupo,
            "status": st_exibicao,
            "cancelado": st_grupo == "Cancelado",
            "hora": hora_str,
            "data": data_str,
            "endereco": f"{rua}, {num} — {bairro}",
            "qtd": int(qtd or 1),
            "subtotal": subtotal,
        })

    col_produtos, col_pedidos = st.columns([3.5, 2.5], gap="large")

    with col_produtos:
        st.markdown("<h4 style='color:#1E5631; margin-top:0;'>Ingredientes em Estoque</h4>", unsafe_allow_html=True)

        for prod_id, nome_prod, desc, status, est_un_db, un_kg_db, custo_kg_db in ingredientes:
            if filtro_status != "Todos" and status != filtro_status:
                continue
            if busca and busca.lower() not in nome_prod.lower():
                continue

            estoque_atual = int(est_un_db) if est_un_db is not None else 0
            un_por_kg, custo_por_kg = obter_dados_kg(nome_prod, un_kg_db, custo_kg_db)
            cor_badge = "#1E5631" if status == "Disponivel" else "#A61C1C"

            with st.container(border=True):
                t1, t2 = st.columns([4, 1.3])
                with t1:
                    st.markdown(
                        f"<h4 style='margin:0; color:#8F1D1D;'>{nome_prod} "
                        f"<span style='font-size:0.8rem; color:#1E5631; background:#EBF2EE; padding:2px 8px; border-radius:6px;'>Ingrediente</span></h4>",
                        unsafe_allow_html=True
                    )
                with t2:
                    st.markdown(f"<div style='text-align:right; color:{cor_badge}; font-weight:700;'>{status}</div>", unsafe_allow_html=True)

                st.write("Descrição:", desc)

                b1, b2, b3, b4 = st.columns([1.4, 1.4, 1.7, 1.1])
                b1.markdown(f"<div style='padding-top:6px;'><b>Estoque:</b> {estoque_atual} un</div>", unsafe_allow_html=True)

                with b2:
                    novo_status = st.selectbox(
                        "Status",
                        ["Disponivel", "Indisponivel"],
                        index=0 if status == "Disponivel" else 1,
                        key=f"st_{prod_id}",
                        label_visibility="collapsed"
                    )
                    if novo_status != status:
                        conn = conectar()
                        cur = conn.cursor()
                        cur.execute("UPDATE produtos SET status = ? WHERE id = ?", (novo_status, prod_id))
                        conn.commit()
                        conn.close()
                        st.rerun()

                with b3:
                    if st.button("Adicionar ao estoque", key=f"btn_est_{prod_id}", type="primary", use_container_width=True):
                        st.session_state[f"add_est_{prod_id}"] = not st.session_state.get(f"add_est_{prod_id}", False)
                        st.session_state[f"edit_{prod_id}"] = False

                with b4:
                    if st.button("Editar", key=f"ed_{prod_id}", use_container_width=True):
                        st.session_state[f"edit_{prod_id}"] = not st.session_state.get(f"edit_{prod_id}", False)
                        st.session_state[f"add_est_{prod_id}"] = False

                # Painel limpo: só aparece ao clicar em "Adicionar ao estoque"
                if st.session_state.get(f"add_est_{prod_id}", False):
                    st.divider()
                    st.markdown(
                        f"<div style='background:#F7F4EE; border-left:4px solid #1E5631; padding:8px 12px; border-radius:6px; margin-bottom:10px;'>"
                        f"<b>Referência 1 kg:</b> equivale a <b>{un_por_kg} unidades</b> &nbsp;|&nbsp; "
                        f"<b>Valor por 1 kg:</b> {fmt_brl(custo_por_kg)}"
                        f"</div>",
                        unsafe_allow_html=True
                    )
                    k1, k2 = st.columns([1.3, 2.7])
                    kg_escolhido = k1.selectbox(
                        "Quantidade (kg)",
                        list(range(1, 11)),
                        key=f"kg_sel_{prod_id}"
                    )
                    un_ganhas = int(kg_escolhido) * int(un_por_kg)
                    custo_total = float(kg_escolhido) * float(custo_por_kg)

                    k2.markdown(
                        f"<div style='padding-top:26px; font-size:0.95rem;'>"
                        f"Você vai adicionar <b>+{un_ganhas} unidades</b> &nbsp;•&nbsp; "
                        f"Custo da compra: <b style='color:#8F1D1D;'>{fmt_brl(custo_total)}</b>"
                        f"</div>",
                        unsafe_allow_html=True
                    )

                    a1, a2 = st.columns([1.5, 3])
                    if a1.button("Confirmar compra", key=f"conf_est_{prod_id}", type="primary", use_container_width=True):
                        conn = conectar()
                        cur = conn.cursor()
                        cur.execute(
                            """UPDATE produtos
                               SET estoque_un = ?, status = 'Disponivel'
                               WHERE id = ?""",
                            (estoque_atual + un_ganhas, prod_id)
                        )
                        cur.execute(
                            "INSERT INTO lucro (faturamento_bruto, despesas) VALUES (0.0, ?)",
                            (float(custo_total),)
                        )
                        cur.execute(
                            "INSERT INTO compras_estoque_dash (item_nome, valor_desconto) VALUES (?, ?)",
                            (nome_prod, float(custo_total))
                        )
                        conn.commit()
                        conn.close()
                        st.session_state[f"add_est_{prod_id}"] = False
                        st.rerun()
                    if a2.button("Fechar", key=f"fech_est_{prod_id}"):
                        st.session_state[f"add_est_{prod_id}"] = False
                        st.rerun()

                # Painel de edição da descrição / parâmetros
                if st.session_state.get(f"edit_{prod_id}", False):
                    st.divider()
                    e1, e2, e3 = st.columns([2.4, 1.1, 1.1])
                    nova_desc = e1.text_input("Nova descrição", value=desc, key=f"nd_{prod_id}")
                    novo_un_kg = e2.number_input("Unidades / 1 kg", min_value=1, value=un_por_kg, step=1, key=f"uk_{prod_id}")
                    novo_custo_kg = e3.number_input("Valor / 1 kg (R$)", min_value=0.0, value=custo_por_kg, step=1.0, format="%.2f", key=f"ck_{prod_id}")
                    s1, s2 = st.columns([1.4, 3])
                    if s1.button("Salvar alterações", key=f"sv_{prod_id}", type="primary", use_container_width=True):
                        conn = conectar()
                        cur = conn.cursor()
                        cur.execute(
                            """UPDATE produtos
                               SET descricao = ?, un_por_kg = ?, custo_kg = ?, preco = ?
                               WHERE id = ?""",
                            (nova_desc, int(novo_un_kg), float(novo_custo_kg), float(novo_custo_kg), prod_id)
                        )
                        conn.commit()
                        conn.close()
                        st.session_state[f"edit_{prod_id}"] = False
                        st.rerun()
                    if s2.button("Cancelar", key=f"cn_{prod_id}"):
                        st.session_state[f"edit_{prod_id}"] = False
                        st.rerun()

    with col_pedidos:
        st.markdown("<div class='card-simples destaque-vermelho'>", unsafe_allow_html=True)
        st.markdown("<h4 style='color:#8F1D1D; margin-top:0;'>Pedidos Recentes</h4>", unsafe_allow_html=True)
        st.caption("Acompanhamento de horário, status e cancelamentos")

        filtro_ped = st.selectbox(
            "Filtrar pedidos recentes",
            ["Todos", "Em andamento", "Disponíveis", "Entregue", "Cancelado"],
            key="filtro_ped_recentes_prod"
        )

        exibidos = [
            p for p in pedidos_recentes
            if filtro_ped == "Todos" or p["status_grupo"] == filtro_ped
        ]

        if not exibidos:
            st.info("Nenhum pedido encontrado para esse filtro.")
        else:
            for ped in exibidos:
                if ped["cancelado"]:
                    cor_borda = "#A61C1C"
                    fundo_card = "#FDF2F2"
                    badge_status = "<span style='background:#A61C1C; color:#FFFFFF; padding:2px 8px; border-radius:6px; font-size:0.78rem; font-weight:700;'>CANCELADO</span>"
                elif ped["status_grupo"] == "Entregue":
                    cor_borda = "#1E5631"
                    fundo_card = "#F3F8F5"
                    badge_status = f"<span style='background:#1E5631; color:#FFFFFF; padding:2px 8px; border-radius:6px; font-size:0.78rem; font-weight:700;'>{ped['status']}</span>"
                elif ped["status_grupo"] == "Disponíveis":
                    cor_borda = "#8F1D1D"
                    fundo_card = "#FFF8F6"
                    badge_status = f"<span style='background:#8F1D1D; color:#FFFFFF; padding:2px 8px; border-radius:6px; font-size:0.78rem; font-weight:700;'>{ped['status']}</span>"
                else:
                    cor_borda = "#C9972C"
                    fundo_card = "#FFFBF0"
                    badge_status = f"<span style='background:#C9972C; color:#26211D; padding:2px 8px; border-radius:6px; font-size:0.78rem; font-weight:700;'>{ped['status']}</span>"

                alerta_cancel = (
                    "<div style='margin-top:6px; color:#8F1D1D; font-size:0.84rem; font-weight:700;'>"
                    "⚠️ Pedido cancelado — item não faturado na entrega"
                    "</div>"
                ) if ped["cancelado"] else ""

                st.markdown(
                    f"<div style='background:{fundo_card}; border:1px solid #E2D9C8; border-left:4px solid {cor_borda}; border-radius:8px; padding:10px 12px; margin-bottom:10px;'>"
                    f"<div style='display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;'>"
                    f"<span><b>{ped['codigo']}</b> <small style='color:#665D54;'>(Ticket #{ped['ticket']})</small></span>"
                    f"{badge_status}"
                    f"</div>"
                    f"<div style='font-weight:700; color:#26211D; margin-bottom:3px;'>{ped['prato']} <span style='font-weight:400; color:#554C44;'>(x{ped['qtd']})</span></div>"
                    f"<div style='font-size:0.84rem; color:#554C44;'>🕒 Horário: <b>{ped['hora']}</b> &nbsp;|&nbsp; Data: {ped['data']}</div>"
                    f"<div style='font-size:0.83rem; color:#554C44; margin-top:2px;'>📍 {ped['endereco']} &nbsp;|&nbsp; <b>{fmt_brl(ped['subtotal'])}</b></div>"
                    f"{alerta_cancel}"
                    f"</div>",
                    unsafe_allow_html=True
                )

        st.markdown("</div>", unsafe_allow_html=True)
