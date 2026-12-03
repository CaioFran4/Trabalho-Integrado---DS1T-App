import os
import re
import json
import base64
import streamlit as st
from ui_tema import aplicar_tema_italiano, render_sidebar
from database import (
    conectar,
    inicializar_banco,
    salvar_item_cardapio_json,
    atualizar_item_cardapio_json,
)

st.set_page_config(page_title="Cardápio - La Pasta", layout="wide", initial_sidebar_state="collapsed")
aplicar_tema_italiano("cardapio")
inicializar_banco()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
CARDAPIO_JSON = os.path.join(BASE_DIR, "cardapio_itens.json")

ITENS_PADRAO_SISTEMA = {
    "espaguete carbonara",
    "spaghetti alla carbonara",
    "risoto de cogumelos",
    "risotto ai funghi porcini",
    "lasanha à bolonhesa",
    "lasagna alla bolognese",
    "vinho tinto chianti",
    "vinho chianti classico docg",
    "nhoque ao pesto",
    "gnocchi ao pesto genovese",
}

st.session_state.setdefault("itens_tirados_sessao", set())


def _carregar_img_b64(nome_arquivo):
    if not nome_arquivo:
        return None
    caminho = nome_arquivo if os.path.isabs(nome_arquivo) else os.path.join(ASSETS_DIR, nome_arquivo)
    if os.path.exists(caminho) and os.path.getsize(caminho) > 0:
        with open(caminho, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return None


IMGS_CARDAPIO = {
    "massa": _carregar_img_b64("1_espaguete_carbonara.png"),
    "risotto": _carregar_img_b64("2_risoto_cogumelos.png"),
    "lasagna": _carregar_img_b64("3_lasanha_bolonhesa.png"),
    "bebidas": _carregar_img_b64("4_vinho_tinto_chianti.png"),
    "nhoque": _carregar_img_b64("5_nhoque_pesto.png"),
    "padrao": _carregar_img_b64("la_pasta.jpg"),
}


def obter_imagem_prato_b64(nome_prod, categoria):
    nome_l = (nome_prod or "").lower()
    cat_l = (categoria or "").lower()
    if cat_l == "bebidas" or "vinho" in nome_l or "suco" in nome_l or "refrigerante" in nome_l or "água" in nome_l:
        return IMGS_CARDAPIO.get("bebidas") or IMGS_CARDAPIO.get("padrao")
    if "risotto" in nome_l or "risoto" in nome_l:
        return IMGS_CARDAPIO.get("risotto") or IMGS_CARDAPIO.get("padrao")
    if "lasagna" in nome_l or "lasanha" in nome_l:
        return IMGS_CARDAPIO.get("lasagna") or IMGS_CARDAPIO.get("padrao")
    if "nhoque" in nome_l or "gnocchi" in nome_l:
        return IMGS_CARDAPIO.get("nhoque") or IMGS_CARDAPIO.get("padrao")
    return IMGS_CARDAPIO.get("massa") or IMGS_CARDAPIO.get("padrao")


def _slug_png(nome_prod):
    limpo = re.sub(r"[^a-zA-Z0-9_-]+", "_", (nome_prod or "prato").strip().lower()).strip("_")
    return f"prato_{limpo or 'novo'}.png"


def _salvar_png_em_assets(uploaded_file, nome_prod):
    os.makedirs(ASSETS_DIR, exist_ok=True)
    nome_arq = _slug_png(nome_prod)
    caminho = os.path.join(ASSETS_DIR, nome_arq)
    with open(caminho, "wb") as f:
        f.write(uploaded_file.getvalue())
    return f"assets/{nome_arq}"


def _ler_itens_json():
    if os.path.exists(CARDAPIO_JSON):
        try:
            with open(CARDAPIO_JSON, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                if isinstance(raw.get("itens_cardapio"), list):
                    return [x for x in raw["itens_cardapio"] if isinstance(x, dict)]
                if isinstance(raw.get("itens"), list):
                    return [x for x in raw["itens"] if isinstance(x, dict)]
            if isinstance(raw, list):
                return [x for x in raw if isinstance(x, dict)]
        except Exception:
            pass
    return []


def _gravar_itens_json(itens):
    with open(CARDAPIO_JSON, "w", encoding="utf-8") as f:
        json.dump({"itens_cardapio": itens}, f, ensure_ascii=False, indent=2)


def _remover_do_json_por_nome(nome_prod):
    nome_norm = (nome_prod or "").strip().lower()
    if not nome_norm:
        return
    itens = _ler_itens_json()
    filtrados = [
        it for it in itens
        if (it.get("nome_prod") or it.get("nome") or "").strip().lower() != nome_norm
    ]
    if len(filtrados) != len(itens):
        _gravar_itens_json(filtrados)


def salvar_dados_item_adicionado(nome_prod, descricao, categoria, status, preco, imagem_ref=None):
    salvar_item_cardapio_json(nome_prod, descricao, categoria, status, float(preco))

    itens = _ler_itens_json()
    nome_norm = nome_prod.strip().lower()
    encontrou = False
    for it in itens:
        n_atual = (it.get("nome_prod") or it.get("nome") or "").strip().lower()
        if n_atual == nome_norm:
            it["nome_prod"] = nome_prod.strip()
            it["descricao"] = descricao
            it["categoria"] = categoria
            it["status"] = status
            it["preco"] = float(preco)
            if imagem_ref:
                it["imagem"] = imagem_ref
            encontrou = True
            break

    if not encontrou:
        novo = {
            "nome_prod": nome_prod.strip(),
            "descricao": descricao,
            "categoria": categoria,
            "status": status,
            "preco": float(preco),
        }
        if imagem_ref:
            novo["imagem"] = imagem_ref
        itens.append(novo)

    _gravar_itens_json(itens)


def carregar_itens_adicionados_ao_iniciar():
    itens = _ler_itens_json()
    extras = [
        it for it in itens
        if (it.get("nome_prod") or it.get("nome") or "").strip()
        and (it.get("nome_prod") or it.get("nome") or "").strip().lower() not in ITENS_PADRAO_SISTEMA
    ]
    if not extras:
        return

    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT LOWER(TRIM(nome_prod)) FROM produtos")
    existentes = {row[0] for row in cur.fetchall() if row and row[0]}

    for it in extras:
        nome_limpo = (it.get("nome_prod") or it.get("nome") or "").strip()
        nome_low = nome_limpo.lower()
        if nome_low not in existentes:
            cur.execute(
                "INSERT INTO produtos (nome_prod, descricao, categoria, status, preco) VALUES (?, ?, ?, ?, ?)",
                (
                    nome_limpo,
                    it.get("descricao") or "Sem descrição",
                    it.get("categoria") or "Massa",
                    it.get("status") or "Disponivel",
                    float(it.get("preco") or 0.0),
                ),
            )
            existentes.add(nome_low)

    conn.commit()
    conn.close()


def tirar_do_cardapio(prod_id, nome_prod):
    nome_norm = (nome_prod or "").strip().lower()
    st.session_state["itens_tirados_sessao"].add(str(prod_id))
    if nome_norm:
        st.session_state["itens_tirados_sessao"].add(nome_norm)

    conn = conectar()
    cur = conn.cursor()
    cur.execute("DELETE FROM produtos WHERE id = ?", (prod_id,))
    if nome_norm:
        cur.execute("DELETE FROM produtos WHERE LOWER(TRIM(nome_prod)) = ?", (nome_norm,))
    conn.commit()
    conn.close()

    _remover_do_json_por_nome(nome_prod)


def _resolver_src_imagem(item_dict, nome_prod, categoria):
    img_custom = ((item_dict or {}).get("imagem") or "").strip()
    if img_custom:
        if img_custom.startswith(("http://", "https://", "data:image/")):
            return img_custom
        caminho = img_custom if os.path.isabs(img_custom) else os.path.join(BASE_DIR, img_custom)
        if os.path.exists(caminho) and os.path.getsize(caminho) > 0:
            with open(caminho, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            ext = os.path.splitext(caminho)[1].lower().lstrip(".") or "png"
            mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
            return f"data:{mime};base64,{b64}"
    b64_padrao = obter_imagem_prato_b64(nome_prod, categoria)
    return f"data:image/png;base64,{b64_padrao}" if b64_padrao else None


if "itens_extras_carregados" not in st.session_state:
    carregar_itens_adicionados_ao_iniciar()
    st.session_state["itens_extras_carregados"] = True


def fmt_brl(valor):
    return f"R$ {float(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


col_side, col_main = st.columns([1.2, 4.8], gap="large")

with col_side:
    render_sidebar("cardapio")

with col_main:
    st.markdown("<h2 class='titulo-secao'>Cardápio</h2>", unsafe_allow_html=True)
    st.caption("Pratos prontos e bebidas da cantina • Novos itens são salvos automaticamente em cardapio_itens.json")
    st.write("")

    with st.container(border=True):
        f1, f2, f3, f4 = st.columns(4)
        filtro_cat = f1.selectbox("Categoria", ["Todas", "Massa", "bebidas"])
        filtro_status = f2.selectbox("Status", ["Todos", "Disponivel", "Indisponivel"])
        ordenar = f3.selectbox("Ordenar preço", ["Padrão", "Menor Preço", "Maior Preço"])
        busca = f4.text_input("Buscar prato", placeholder="Nome do prato ou bebida...")

    with st.expander("Adicionar novo prato ao cardápio"):
        with st.form("form_novo_prato_cardapio"):
            c1, c2, c3, c4 = st.columns(4)
            nome = c1.text_input("Nome do prato")
            cat = c2.selectbox("Categoria", ["Massa", "bebidas"])
            st_prod = c3.selectbox("Status", ["Disponivel", "Indisponivel"])
            preco_novo = c4.number_input("Preço de venda (R$)", min_value=0.0, value=64.90, step=0.50, format="%.2f")
            desc_nova = st.text_input("Descrição do prato")

            tipo_img = st.radio(
                "Imagem do prato",
                ["Automática (nome/categoria)", "Enviar PNG", "URL da imagem"],
                horizontal=True,
            )
            arquivo_png = st.file_uploader("Arquivo PNG", type=["png"]) if tipo_img == "Enviar PNG" else None
            url_img = st.text_input("URL da imagem", placeholder="https://...") if tipo_img == "URL da imagem" else ""

            if st.form_submit_button("Salvar no cardápio", type="primary"):
                if nome and nome.strip():
                    nome_limpo = nome.strip()
                    desc_limpa = desc_nova.strip() or "Sem descrição"
                    imagem_ref = None
                    if tipo_img == "Enviar PNG" and arquivo_png is not None:
                        imagem_ref = _salvar_png_em_assets(arquivo_png, nome_limpo)
                    elif tipo_img == "URL da imagem" and url_img.strip().startswith(("http://", "https://")):
                        imagem_ref = url_img.strip()

                    if imagem_ref:
                        st.session_state.setdefault("imagens_cardapio_itens", {})[nome_limpo.lower()] = imagem_ref

                    salvar_dados_item_adicionado(
                        nome_limpo,
                        desc_limpa,
                        cat,
                        st_prod,
                        float(preco_novo),
                        imagem_ref=imagem_ref,
                    )
                    st.session_state["itens_tirados_sessao"].discard(nome_limpo.lower())
                    st.success("Item adicionado ao cardápio e salvo em cardapio_itens.json!")
                    st.rerun()
                else:
                    st.warning("Informe o nome do prato.")

    st.write("")

    conn = conectar()
    cur = conn.cursor()
    sql = "SELECT id, nome_prod, descricao, categoria, status, preco FROM produtos WHERE categoria IN ('Massa', 'bebidas')"
    if ordenar == "Menor Preço":
        sql += " ORDER BY preco ASC"
    elif ordenar == "Maior Preço":
        sql += " ORDER BY preco DESC"
    cur.execute(sql)
    pratos = cur.fetchall()
    conn.close()

    mapa_imgs_json = {
        (it.get("nome_prod") or it.get("nome") or "").strip().lower(): (it.get("imagem") or "").strip()
        for it in _ler_itens_json()
        if (it.get("nome_prod") or it.get("nome"))
    }

    tirados_sessao = st.session_state["itens_tirados_sessao"]

    for prod_id, nome_prod, desc, cat, status, preco_val in pratos:
        nome_norm = (nome_prod or "").strip().lower()
        if str(prod_id) in tirados_sessao or (nome_norm and nome_norm in tirados_sessao):
            continue
        if filtro_cat != "Todas" and cat != filtro_cat:
            continue
        if filtro_status != "Todos" and status != filtro_status:
            continue
        if busca and busca.lower() not in nome_prod.lower():
            continue

        preco_atual = float(preco_val) if preco_val is not None else 0.0
        cor_badge = "#1E5631" if status == "Disponivel" else "#A61C1C"
        rotulo_cat = "Prato / Massa" if cat == "Massa" else "Bebida"
        img_ref_item = (
            st.session_state.get("imagens_cardapio_itens", {}).get(nome_norm)
            or mapa_imgs_json.get(nome_norm)
        )
        img_src = _resolver_src_imagem({"imagem": img_ref_item}, nome_prod, cat)

        with st.container(border=True):
            col_img, col_info = st.columns([1.15, 4.85], gap="medium")

            with col_img:
                if img_src:
                    st.markdown(
                        f'<img src="{img_src}" '
                        f'style="width:100%; height:118px; object-fit:cover; border-radius:8px; border:1px solid #DDD3C2;" '
                        f'alt="{nome_prod}">',
                        unsafe_allow_html=True,
                    )

            with col_info:
                t1, t2 = st.columns([4, 1.2])
                with t1:
                    st.markdown(
                        f"<h4 style='margin:0; color:#8F1D1D;'>{nome_prod} "
                        f"<span style='font-size:0.8rem; color:#1E5631; background:#EBF2EE; padding:2px 8px; border-radius:6px;'>{rotulo_cat}</span></h4>",
                        unsafe_allow_html=True
                    )
                with t2:
                    st.markdown(f"<div style='text-align:right; color:{cor_badge}; font-weight:700;'>{status}</div>", unsafe_allow_html=True)

                st.write("Descrição:", desc)

                b1, b2, b3, b4 = st.columns([1.5, 1.4, 1.6, 1.5])
                b1.markdown(f"<div style='padding-top:6px;'><b>Preço:</b> {fmt_brl(preco_atual)}</div>", unsafe_allow_html=True)
                b2.markdown(f"<div style='padding-top:6px; color:#554C44;'>Status: <b>{status}</b></div>", unsafe_allow_html=True)

                with b3:
                    novo_status = st.selectbox(
                        "Status",
                        ["Disponivel", "Indisponivel"],
                        index=0 if status == "Disponivel" else 1,
                        key=f"card_st_{prod_id}",
                        label_visibility="collapsed"
                    )
                    if novo_status != status:
                        atualizar_item_cardapio_json(prod_id, status=novo_status)
                        st.rerun()

                with b4:
                    col_ed, col_rm = st.columns(2)
                    with col_ed:
                        if st.button("Editar", key=f"card_ed_{prod_id}", type="primary", use_container_width=True):
                            st.session_state[f"card_edit_{prod_id}"] = not st.session_state.get(f"card_edit_{prod_id}", False)
                    with col_rm:
                        if st.button("Tirar", key=f"card_rm_{prod_id}", use_container_width=True):
                            tirar_do_cardapio(prod_id, nome_prod)
                            st.rerun()

            if st.session_state.get(f"card_edit_{prod_id}", False):
                st.divider()
                e1, e2 = st.columns([2.5, 1.2])
                nova_desc = e1.text_input("Nova descrição", value=desc, key=f"card_nd_{prod_id}")
                novo_preco = e2.number_input(
                    "Novo preço (R$)",
                    min_value=0.0,
                    value=preco_atual,
                    step=0.50,
                    format="%.2f",
                    key=f"card_np_{prod_id}"
                )
                s1, s2 = st.columns([1.2, 3.5])
                if s1.button("Salvar alterações", key=f"card_sv_{prod_id}", type="primary", use_container_width=True):
                    atualizar_item_cardapio_json(prod_id, descricao=nova_desc, preco=float(novo_preco))
                    st.session_state[f"card_edit_{prod_id}"] = False
                    st.rerun()
                if s2.button("Cancelar", key=f"card_cn_{prod_id}"):
                    st.session_state[f"card_edit_{prod_id}"] = False
                    st.rerun()