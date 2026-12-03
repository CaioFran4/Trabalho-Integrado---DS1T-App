import streamlit as st
import altair as alt
import pandas as pd
from ui_tema import aplicar_tema_italiano, render_sidebar, get_nome_restaurante, get_logo_base64
import time
from database import conectar, processar_entregas_e_fila, resetar_gastos_historico_dashboard

st.set_page_config(page_title="Dashboard - La Pasta", layout="wide", initial_sidebar_state="collapsed")
aplicar_tema_italiano("dashboard")

st.markdown("""
    <style>
    .dash-header-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 14px;
    }
    .dash-user-group {
        display: flex;
        align-items: center;
        gap: 12px;
    }
    .dash-avatar {
        width: 44px;
        height: 44px;
        border-radius: 50%;
        object-fit: cover;
        border: 2px solid #1E5631;
        background: #E8E1D5;
    }
    .dash-avatar-fallback {
        width: 44px;
        height: 44px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        background: #E8E1D5;
        color: #1E5631;
        font-weight: 700;
        border: 2px solid #1E5631;
    }
    .dash-date-box {
        display: flex;
        align-items: center;
        gap: 8px;
        background: #FFFFFF;
        border: 1px solid #DDD3C2;
        border-radius: 8px;
        padding: 6px 12px;
        color: #26211D;
        font-weight: 700;
        font-size: 0.9rem;
    }
    .kpi-box {
        background: #FFFFFF;
        border: 1px solid #DDD3C2;
        border-radius: 12px;
        padding: 14px 16px;
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 12px;
        min-height: 84px;
    }
    .kpi-icon {
        width: 40px;
        height: 40px;
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.2rem;
        flex-shrink: 0;
    }
    .painel-bloco {
        background: #FFFFFF;
        border: 1px solid #DDD3C2;
        border-radius: 12px;
        overflow: hidden;
        margin-bottom: 14px;
    }
    .painel-topo {
        background: #EFE9DC;
        border-bottom: 1px solid #DDD3C2;
        padding: 9px 14px;
        display: flex;
        align-items: center;
        gap: 8px;
        font-weight: 700;
        font-size: 0.98rem;
        color: #26211D;
    }
    .painel-corpo {
        padding: 14px;
    }
    .recente-pill {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: #F7EFE2;
        border: 1px solid #E2CEAE;
        border-radius: 999px;
        padding: 5px 14px 5px 6px;
        margin-bottom: 7px;
    }
    .recente-cod {
        background: #E8E0D2;
        border: 1px solid #C8BBA6;
        color: #26211D;
        font-weight: 700;
        font-size: 0.8rem;
        padding: 3px 12px;
        border-radius: 999px;
    }
    .recente-prato {
        font-weight: 600;
        color: #26211D;
        font-size: 0.9rem;
    }
    .recente-dir {
        display: flex;
        align-items: center;
        gap: 8px;
        font-weight: 700;
        font-size: 0.86rem;
        color: #26211D;
    }
    .recente-dot {
        width: 11px;
        height: 11px;
        border-radius: 50%;
        display: inline-block;
    }
    .lista-barra-linha {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 10px;
    }
    .lista-rank {
        font-weight: 700;
        color: #26211D;
        width: 14px;
        font-size: 0.9rem;
    }
    .lista-nome {
        width: 150px;
        font-weight: 600;
        color: #26211D;
        font-size: 0.88rem;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .barra-trilha {
        flex: 1;
        height: 14px;
        background: #EAE4D9;
        border-radius: 999px;
        overflow: hidden;
    }
    .barra-preenchida {
        height: 100%;
        border-radius: 999px;
    }
    </style>
""", unsafe_allow_html=True)

col_side, col_main = st.columns([1.2, 4.8], gap="large")

with col_side:
    render_sidebar("dashboard")

with col_main:
    nome_rest = get_nome_restaurante()
    logo_b64 = get_logo_base64()

    if logo_b64:
        avatar_html = f'<img src="data:image/jpeg;base64,{logo_b64}" class="dash-avatar" alt="{nome_rest}">'
    else:
        avatar_html = '<div class="dash-avatar-fallback">LP</div>'

    hdr_esq, hdr_dir = st.columns([4.4, 1.6], gap="small")
    with hdr_esq:
        st.markdown(
            f"""
            <div class="dash-header-bar" style="margin-bottom:0;">
                <div class="dash-user-group">
                    <div>
                        <h2 style="margin:0; color:#26211D; font-size:1.55rem; line-height:1.15;">Dashboard | {nome_rest}</h2>
                        <div style="color:#665D54; font-size:0.86rem; margin-top:2px;">Gestão de Pedidos, Vendas e Entregas</div>
                    </div>
                    {avatar_html}
                </div>
                <div class="dash-date-box">
                    <span>📅</span>
                    <span>18/11/2026</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with hdr_dir:
        st.write("")
        if st.button("🔄 Novo dia", key="btn_simular_novo_dia_dash", use_container_width=True):
            resetar_gastos_historico_dashboard()
            st.rerun()

    processar_entregas_e_fila(time.time())
    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM pedidos")
    total_pedidos = cur.fetchone()[0]
    cur.execute("SELECT COALESCE(pedidos_hoje_extra, 0) FROM configuracoes WHERE id = 1")
    row_extra = cur.fetchone()
    pedidos_extra = int(row_extra[0]) if row_extra else 0
    cur.execute("SELECT COUNT(*) FROM cadastro_motoboys WHERE COALESCE(status_entrega, 'Disponivel') = 'Disponivel'")
    total_motos = cur.fetchone()[0]
    cur.execute("SELECT COALESCE(SUM(faturamento_bruto), 0) FROM lucro")
    fat = cur.fetchone()[0]
    cur.execute("SELECT COALESCE(SUM(valor_desconto), 0) FROM compras_estoque_dash")
    desconto_estoque = float(cur.fetchone()[0] or 0.0)

    cur.execute("SELECT item_nome, COALESCE(total_vendido, 0) FROM vendas_ranking ORDER BY total_vendido DESC, id ASC LIMIT 3")
    top_vendas = cur.fetchall()

    cur.execute("SELECT nome_prod, COALESCE(estoque_un, 0) FROM produtos WHERE categoria = 'igrediente' ORDER BY estoque_un ASC, id ASC")
    itens_estoque = cur.fetchall()

    cur.execute("SELECT codigo_num, prato_nome, cor_status, hora_str FROM pedidos_recentes_dash ORDER BY id DESC LIMIT 6")
    recentes_db = cur.fetchall()
    conn.close()

    fat_fmt = f"R$ {fat:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if desconto_estoque > 0:
        desc_fmt = f"-R$ {desconto_estoque:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        desc_html = f'<div style="color:#A61C1C; font-size:0.78rem; font-weight:700; margin-top:2px;">{desc_fmt} estoque</div>'
    else:
        desc_html = '<div style="color:#1E5631; font-size:0.78rem; font-weight:700; margin-top:2px;">R$ 0,00 estoque</div>'

    k1, k2, k3, k4 = st.columns(4, gap="small")
    with k1:
        st.markdown(
            f"""
            <div class="kpi-box" style="border-top:3px solid #A61C1C;">
                <div class="kpi-icon" style="background:#F9E7E7; color:#A61C1C;">🛍️</div>
                <div>
                    <div style="color:#665D54; font-size:0.82rem; font-weight:600;">Pedidos Hoje</div>
                    <div style="color:#26211D; font-size:1.3rem; font-weight:800;">{123 + total_pedidos + pedidos_extra}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with k2:
        st.markdown(
            f"""
            <div class="kpi-box" style="border-top:3px solid #1E5631;">
                <div class="kpi-icon" style="background:#E6F2EA; color:#1E5631;">🏍️</div>
                <div>
                    <div style="color:#665D54; font-size:0.82rem; font-weight:600; line-height:1.15;">Motoboys<br>Disponíveis</div>
                    <div style="color:#26211D; font-size:1.3rem; font-weight:800;">{total_motos}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with k3:
        st.markdown(
            f"""
            <div class="kpi-box" style="border-top:3px solid #C9972C;">
                <div class="kpi-icon" style="background:#FDF4DE; color:#9A6E12;">🪙</div>
                <div>
                    <div style="color:#665D54; font-size:0.82rem; font-weight:600;">Faturamento Hoje</div>
                    <div style="color:#26211D; font-size:1.18rem; font-weight:800;">{fat_fmt}</div>
                    {desc_html}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with k4:
        st.markdown(
            """
            <div class="kpi-box" style="border-top:3px solid #1E5631;">
                <div class="kpi-icon" style="background:#E6F2EA; color:#1E5631;">🕒</div>
                <div>
                    <div style="color:#665D54; font-size:0.82rem; font-weight:600;">Tempo Médio</div>
                    <div style="color:#26211D; font-size:1.22rem; font-weight:800;">28 mins/2h</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    c1, c2 = st.columns([1.55, 1], gap="medium")

    with c1:
        st.markdown(
            """
            <div class="painel-bloco">
                <div class="painel-topo">
                    <span>📊</span>
                    <span>Vendas do dia</span>
                </div>
                <div class="painel-corpo">
            """,
            unsafe_allow_html=True
        )
        df_vendas = pd.DataFrame({
            "Horário": ["12h", "14h", "16h", "18h", "20h", "22h"],
            "Pedidos": [14, 22, 34, 28, 49, 39],
            "Ordem": [1, 2, 3, 4, 5, 6]
        })
        base = alt.Chart(df_vendas).encode(
            x=alt.X("Horário:N", sort=alt.EncodingSortField(field="Ordem", order="ascending"), title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("Pedidos:Q", title=None, scale=alt.Scale(domain=[0, 60]))
        )
        grafico = (base.mark_line(color="#C9972C", strokeWidth=2, opacity=0.45) + base.mark_point(color="#1E5631", filled=True, size=90)).properties(height=235)
        st.altair_chart(grafico, use_container_width=True)
        st.markdown("</div></div>", unsafe_allow_html=True)

    with c2:
        st.markdown(
            """
            <div class="painel-bloco">
                <div class="painel-topo">
                    <span>🔔</span>
                    <span>Pedidos Recentes</span>
                </div>
                <div class="painel-corpo">
            """,
            unsafe_allow_html=True
        )
        recentes = [
            (f"#{int(cod_n)}", nome_pr, cor_s, hr_s)
            for cod_n, nome_pr, cor_s, hr_s in recentes_db
        ]
        for cod, prato, cor, hora in recentes:
            st.markdown(
                f"""
                <div class="recente-pill">
                    <span class="recente-cod">{cod}</span>
                    <span class="recente-prato">{prato}</span>
                    <span class="recente-dir">
                        <span class="recente-dot" style="background:{cor};"></span>
                        <span>{hora}</span>
                    </span>
                </div>
                """,
                unsafe_allow_html=True
            )
        st.markdown("</div></div>", unsafe_allow_html=True)

    p1, p2 = st.columns(2, gap="medium")

    with p1:
        st.markdown(
            """
            <div class="painel-bloco">
                <div class="painel-topo">
                    <span>🍽️</span>
                    <span>Produtos Mais Vendidos</span>
                </div>
                <div class="painel-corpo">
            """,
            unsafe_allow_html=True
        )
        cores_rank = ["#1E5631", "#C9972C", "#A61C1C"]
        max_pts = max([int(v[1] or 0) for v in top_vendas] + [1])
        mais_vendidos = []
        for idx_v, (nome_item, pts_item) in enumerate(top_vendas):
            pts_val = int(pts_item or 0)
            pct_val = max(12, min(100, int((pts_val / max_pts) * 100)))
            mais_vendidos.append((str(idx_v + 1), f"{nome_item} ({pts_val})", pct_val, cores_rank[idx_v % len(cores_rank)]))
        for rank, nome_p, pct, cor_b in mais_vendidos:
            st.markdown(
                f"""
                <div class="lista-barra-linha">
                    <span class="lista-rank">{rank}</span>
                    <span class="lista-nome">{nome_p}</span>
                    <div class="barra-trilha">
                        <div class="barra-preenchida" style="width:{pct}%; background:{cor_b};"></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
        st.markdown("</div></div>", unsafe_allow_html=True)

    with p2:
        st.markdown(
            """
            <div class="painel-bloco">
                <div class="painel-topo">
                    <span>⭐</span>
                    <span>Alertas | Estoque</span>
                </div>
                <div class="painel-corpo">
            """,
            unsafe_allow_html=True
        )
        # itens_estoque vem ordenado do menor estoque para o maior estoque (direto de produtos / gestão de produtos)
        selecionados_est = []
        if len(itens_estoque) >= 3:
            menor_item = itens_estoque[0]
            meio_item = itens_estoque[len(itens_estoque) // 2]
            maior_item = itens_estoque[-1]
            # Ordem visual: vermelho (menor estoque), laranja/dourado (meio), verde (maior estoque)
            selecionados_est = [
                ("1", menor_item[0], int(menor_item[1] or 0), "#A61C1C"),
                ("2", meio_item[0], int(meio_item[1] or 0), "#C9972C"),
                ("3", maior_item[0], int(maior_item[1] or 0), "#1E5631"),
            ]
        elif len(itens_estoque) == 2:
            selecionados_est = [
                ("1", itens_estoque[0][0], int(itens_estoque[0][1] or 0), "#A61C1C"),
                ("2", itens_estoque[1][0], int(itens_estoque[1][1] or 0), "#1E5631"),
            ]
        elif len(itens_estoque) == 1:
            selecionados_est = [
                ("1", itens_estoque[0][0], int(itens_estoque[0][1] or 0), "#A61C1C"),
            ]

        max_est = max([x[2] for x in selecionados_est] + [1])
        alertas_est = [
            (rk, f"{nm} ({qt} un)", max(12, min(100, int((qt / max_est) * 100))), cr)
            for rk, nm, qt, cr in selecionados_est
        ]
        for rank, ing, pct, cor_b in alertas_est:
            st.markdown(
                f"""
                <div class="lista-barra-linha">
                    <span class="lista-rank">{rank}</span>
                    <span class="lista-nome">{ing}</span>
                    <div class="barra-trilha">
                        <div class="barra-preenchida" style="width:{pct}%; background:{cor_b};"></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
        st.markdown("</div></div>", unsafe_allow_html=True)
