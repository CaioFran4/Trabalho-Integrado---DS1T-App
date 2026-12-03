import streamlit as st
import base64
import os
from database import inicializar_banco, conectar, resetar_gastos_ao_ligar_app

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def get_logo_base64():
    caminhos = [
        os.path.join(BASE_DIR, "assets", "la_pasta.jpg"),
        os.path.join(BASE_DIR, "assets", "la_pasta.png"),
        os.path.join(BASE_DIR, "la_pasta.jpg"),
        os.path.join(BASE_DIR, "la pasta.jpg"),
    ]
    for c in caminhos:
        if os.path.exists(c) and os.path.getsize(c) > 0:
            with open(c, "rb") as f:
                return base64.b64encode(f.read()).decode()
    return None

def get_nome_restaurante():
    inicializar_banco()
    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT nome_restaurante FROM configuracoes WHERE id = 1")
    row = cur.fetchone()
    conn.close()
    return row[0] if row else "La Pasta"

def aplicar_tema_italiano(pagina_ativa="dashboard"):
    inicializar_banco()
    resetar_gastos_ao_ligar_app()
    st.markdown("""
        <style>
        [data-testid="stSidebar"], [data-testid="collapsedControl"] {
            display: none !important;
        }
        header, footer, #MainMenu {
            visibility: hidden;
        }
        .stApp {
            background-color: #F7F4EE;
            color: #26211D;
        }
        .faixa-cores {
            height: 6px;
            border-radius: 4px;
            background: linear-gradient(90deg, #1E5631 33%, #FFFFFF 33%, #FFFFFF 66%, #A61C1C 66%);
            margin-bottom: 14px;
            border: 1px solid #E2D9C8;
        }
        .menu-lateral {
            background-color: #1B3B2B;
            padding: 14px;
            border-radius: 12px;
            color: #FFFFFF;
        }
        .titulo-secao {
            color: #8F1D1D;
            margin-bottom: 4px;
        }
        .card-simples {
            background-color: #FFFFFF;
            border: 1px solid #DDD3C2;
            border-radius: 10px;
            padding: 14px;
            margin-bottom: 12px;
        }
        .destaque-vermelho {
            border-top: 3px solid #A61C1C;
        }
        .destaque-verde {
            border-top: 3px solid #1E5631;
        }
        .destaque-dourado {
            border-top: 3px solid #C9972C;
        }
        </style>
        <div class="faixa-cores"></div>
    """, unsafe_allow_html=True)

def render_sidebar(pagina_ativa):
    logo_b64 = get_logo_base64()
    st.markdown('<div class="menu-lateral">', unsafe_allow_html=True)
    if logo_b64:
        st.markdown(
            f'<img src="data:image/jpeg;base64,{logo_b64}" style="width:100%; border-radius:8px; margin-bottom:10px;" alt="La Pasta">',
            unsafe_allow_html=True
        )
    else:
        st.markdown("<h4 style='color:#F3D27A; margin-top:0;'>La Pasta</h4>", unsafe_allow_html=True)

    st.markdown("<p style='color:#A61C1C; font-size:1.15rem; font-weight:900; margin-bottom:10px;'><b>Navegação</b></p>", unsafe_allow_html=True)

    itens = [
        ("dashboard", "Dashboard", "pages/dashboard.py"),
        ("cardapio", "Cardápio", "pages/cardapio.py"),
        ("produtos", "Gestão de Produtos", "pages/gestao_produtos.py"),
        ("relatorios", "Relatórios", "pages/relatorios.py"),
        ("alocacao", "Alocação", "pages/alocacao.py"),
        ("entregas", "Gestão de Entrega", "pages/gestao_entrega.py"),
        ("cadastro_motoboy", "Cadastro Motoboy", "pages/cadastro_motoboy.py"),
        ("recibos", "Recibos", "pages/recibos.py"),
        ("config", "Configurações", "pages/configuracoes.py"),
    ]

    for chave, rotulo, destino in itens:
        marcador = "▸ " if pagina_ativa == chave else ""
        if st.button(f"{marcador}{rotulo}", key=f"nav_{chave}_{pagina_ativa}", use_container_width=True):
            st.switch_page(destino)

    st.markdown("<hr style='border-color:rgba(255,255,255,0.2); margin:10px 0;'>", unsafe_allow_html=True)
    if st.button("Sair", key=f"nav_sair_{pagina_ativa}", use_container_width=True):
        if "usuario_logado" in st.session_state:
            del st.session_state["usuario_logado"]
        st.switch_page("la_pasta_login.py")

    st.markdown('</div>', unsafe_allow_html=True)
