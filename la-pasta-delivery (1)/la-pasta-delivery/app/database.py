import time
import datetime
import sqlite3
import random
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "banco.db")
FUNC_JSON_PATH = os.path.join(BASE_DIR, "usuarios_funcionarios.json")
CARDAPIO_JSON_PATH = os.path.join(BASE_DIR, "cardapio_itens.json")

RECEITAS_PRATOS = {
    "spaghetti alla carbonara": [
        ("Massa Grano Duro (Espaguete)", 1),
        ("Guanciale Italiano", 1),
        ("Queijo Pecorino Romano", 1),
    ],
    "risotto ai funghi porcini": [
        ("Arroz Arbóreo", 1),
        ("Funghi Porcini Seco", 1),
        ("Queijo Parmigiano Reggiano", 1),
    ],
    "lasagna alla bolognese": [
        ("Massa Grano Duro (Espaguete)", 1),
        ("Carne Bovina para Ragu", 1),
        ("Tomate San Marzano DOP", 1),
        ("Queijo Parmigiano Reggiano", 1),
    ],
    "gnocchi ao pesto genovese": [
        ("Queijo Parmigiano Reggiano", 1),
        ("Queijo Pecorino Romano", 1),
    ],
}

MEIOS_PAGAMENTO_PADRAO = ["Pix", "Cartão Crédito", "Cartão Débito", "Dinheiro"]


def conectar():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def _sincronizar_json_funcionarios(cur):
    try:
        cur.execute("SELECT id_func, senha FROM funcionarios_cozinha ORDER BY id ASC")
        lista = [{"id_func": r[0], "senha": r[1]} for r in cur.fetchall()]
        with open(FUNC_JSON_PATH, "w", encoding="utf-8") as jf:
            json.dump({"funcionarios": lista}, jf, ensure_ascii=False, indent=2)
    except Exception:
        pass


def inicializar_banco():
    conn = conectar()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS usuario (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_user TEXT NOT NULL UNIQUE DEFAULT '12345678',
            senha TEXT NOT NULL DEFAULT '123'
        )
    """)
    cur.execute("INSERT OR IGNORE INTO usuario (id_user, senha) VALUES ('12345678', '123')")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS produtos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome_prod TEXT NOT NULL,
            descricao TEXT NOT NULL DEFAULT 'Sem descrição',
            categoria TEXT NOT NULL DEFAULT 'Massa' CHECK(categoria IN ('Massa', 'bebidas', 'igrediente')),
            status TEXT NOT NULL DEFAULT 'Disponivel' CHECK (status IN ('Disponivel', 'Indisponivel')),
            preco REAL NOT NULL DEFAULT 0.0,
            estoque_un INTEGER NOT NULL DEFAULT 15,
            un_por_kg INTEGER NOT NULL DEFAULT 15,
            custo_kg REAL NOT NULL DEFAULT 30.0
        )
    """)

    cur.execute("PRAGMA table_info(produtos)")
    colunas_prod = [c[1] for c in cur.fetchall()]
    if "preco" not in colunas_prod:
        cur.execute("ALTER TABLE produtos ADD COLUMN preco REAL NOT NULL DEFAULT 59.90")
    if "estoque_un" not in colunas_prod:
        cur.execute("ALTER TABLE produtos ADD COLUMN estoque_un INTEGER NOT NULL DEFAULT 15")
    if "un_por_kg" not in colunas_prod:
        cur.execute("ALTER TABLE produtos ADD COLUMN un_por_kg INTEGER NOT NULL DEFAULT 15")
    if "custo_kg" not in colunas_prod:
        cur.execute("ALTER TABLE produtos ADD COLUMN custo_kg REAL NOT NULL DEFAULT 30.0")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS cadastro_motoboys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome_motoboy TEXT NOT NULL,
            telefone TEXT NOT NULL,
            placa TEXT NOT NULL UNIQUE,
            foto TEXT,
            status_entrega TEXT NOT NULL DEFAULT 'Disponivel'
        )
    """)
    cur.execute("PRAGMA table_info(cadastro_motoboys)")
    colunas_moto = [c[1] for c in cur.fetchall()]
    if "status_entrega" not in colunas_moto:
        cur.execute("ALTER TABLE cadastro_motoboys ADD COLUMN status_entrega TEXT NOT NULL DEFAULT 'Disponivel'")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id INTEGER NOT NULL,
            motoboy_id INTEGER,
            cliente_nome TEXT NOT NULL DEFAULT 'Cliente La Pasta',
            prato_nome TEXT NOT NULL DEFAULT 'Spaghetti alla Carbonara',
            quantidade_item INTEGER NOT NULL DEFAULT 1,
            meio_pagamento TEXT NOT NULL DEFAULT 'Pix',
            rua TEXT NOT NULL,
            numero TEXT NOT NULL,
            bairro TEXT NOT NULL,
            cidade TEXT NOT NULL DEFAULT 'São Paulo',
            complemento TEXT,
            status TEXT NOT NULL,
            duracao_seg INTEGER NOT NULL DEFAULT 240,
            inicio_ts REAL,
            contabilizado_hoje INTEGER NOT NULL DEFAULT 0,
            data_pedido TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("PRAGMA table_info(pedidos)")
    colunas_ped = [c[1] for c in cur.fetchall()]
    if "cliente_nome" not in colunas_ped:
        cur.execute("ALTER TABLE pedidos ADD COLUMN cliente_nome TEXT NOT NULL DEFAULT 'Cliente La Pasta'")
    if "prato_nome" not in colunas_ped:
        cur.execute("ALTER TABLE pedidos ADD COLUMN prato_nome TEXT NOT NULL DEFAULT 'Spaghetti alla Carbonara'")
    if "quantidade_item" not in colunas_ped:
        cur.execute("ALTER TABLE pedidos ADD COLUMN quantidade_item INTEGER NOT NULL DEFAULT 1")
    if "meio_pagamento" not in colunas_ped:
        cur.execute("ALTER TABLE pedidos ADD COLUMN meio_pagamento TEXT NOT NULL DEFAULT 'Pix'")
    if "duracao_seg" not in colunas_ped:
        cur.execute("ALTER TABLE pedidos ADD COLUMN duracao_seg INTEGER NOT NULL DEFAULT 240")
    if "inicio_ts" not in colunas_ped:
        cur.execute("ALTER TABLE pedidos ADD COLUMN inicio_ts REAL")
    if "contabilizado_hoje" not in colunas_ped:
        cur.execute("ALTER TABLE pedidos ADD COLUMN contabilizado_hoje INTEGER NOT NULL DEFAULT 0")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS historico_pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pedido_id INTEGER NOT NULL,
            produto_id INTEGER NOT NULL,
            quantidade INTEGER NOT NULL,
            preco_unitario REAL NOT NULL,
            FOREIGN KEY (pedido_id) REFERENCES pedidos(id),
            FOREIGN KEY (produto_id) REFERENCES produtos(id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT UNIQUE NOT NULL DEFAULT (lower(hex(randomblob(4)))),
            data_emissao TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS lucro (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            faturamento_bruto REAL NOT NULL,
            despesas REAL NOT NULL,
            lucro_liquido REAL GENERATED ALWAYS AS (faturamento_bruto - despesas) STORED,
            data_registro TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS configuracoes (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            nome_restaurante TEXT NOT NULL DEFAULT 'La Pasta',
            pedidos_hoje_extra INTEGER NOT NULL DEFAULT 0,
            prox_sim_ts REAL NOT NULL DEFAULT 0
        )
    """)
    cur.execute("INSERT OR IGNORE INTO configuracoes (id, nome_restaurante, pedidos_hoje_extra, prox_sim_ts) VALUES (1, 'La Pasta', 0, 0)")
    cur.execute("PRAGMA table_info(configuracoes)")
    colunas_cfg = [c[1] for c in cur.fetchall()]
    if "pedidos_hoje_extra" not in colunas_cfg:
        cur.execute("ALTER TABLE configuracoes ADD COLUMN pedidos_hoje_extra INTEGER NOT NULL DEFAULT 0")
    if "prox_sim_ts" not in colunas_cfg:
        cur.execute("ALTER TABLE configuracoes ADD COLUMN prox_sim_ts REAL NOT NULL DEFAULT 0")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS vendas_ranking (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_nome TEXT NOT NULL UNIQUE,
            total_vendido INTEGER NOT NULL DEFAULT 0
        )
    """)
    ranking_ini = [
        ("Spaghetti alla Carbonara", 86),
        ("Risotto ai Funghi Porcini", 62),
        ("Lasagna alla Bolognese", 34),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO vendas_ranking (item_nome, total_vendido) VALUES (?, ?)",
        ranking_ini
    )

    cur.execute("""
        CREATE TABLE IF NOT EXISTS pedidos_recentes_dash (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo_num INTEGER NOT NULL,
            prato_nome TEXT NOT NULL,
            cor_status TEXT NOT NULL DEFAULT '#C9972C',
            hora_str TEXT NOT NULL
        )
    """)
    cur.execute("SELECT COUNT(*) FROM pedidos_recentes_dash")
    if cur.fetchone()[0] == 0:
        recentes_ini = [
            (1201, "Spaghetti Carbonara", "#1E5631", "21:43"),
            (1202, "Risotto Funghi", "#1E5631", "21:38"),
            (1203, "Spaghetti al Sugo", "#1E5631", "21:32"),
            (1204, "Lasagna Bolognese", "#C9972C", "21:12"),
            (1205, "Gnocchi Pesto", "#1E5631", "20:22"),
            (1206, "Risotto Milanese", "#A61C1C", "22:33"),
        ]
        cur.executemany(
            "INSERT INTO pedidos_recentes_dash (codigo_num, prato_nome, cor_status, hora_str) VALUES (?, ?, ?, ?)",
            recentes_ini
        )

    cur.execute("""
        CREATE TABLE IF NOT EXISTS compras_estoque_dash (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_nome TEXT NOT NULL,
            valor_desconto REAL NOT NULL DEFAULT 0.0,
            data_compra TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS funcionarios_cozinha (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_func TEXT NOT NULL UNIQUE,
            senha TEXT NOT NULL
        )
    """)
    # Restaura funcionários salvos no JSON caso o banco tenha sido reiniciado
    if os.path.exists(FUNC_JSON_PATH):
        try:
            with open(FUNC_JSON_PATH, "r", encoding="utf-8") as jf:
                dados_jf = json.load(jf)
            for item_f in dados_jf.get("funcionarios", []):
                fid_j = str(item_f.get("id_func", "")).strip()
                sen_j = str(item_f.get("senha", "")).strip()
                if fid_j and sen_j:
                    cur.execute(
                        "INSERT OR IGNORE INTO funcionarios_cozinha (id_func, senha) VALUES (?, ?)",
                        (fid_j, sen_j)
                    )
        except Exception:
            pass
    _sincronizar_json_funcionarios(cur)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS pedidos_cozinha (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pedido_id INTEGER,
            codigo_pedido TEXT NOT NULL,
            prato_nome TEXT NOT NULL,
            quantidade INTEGER NOT NULL DEFAULT 1,
            observacao TEXT NOT NULL DEFAULT '',
            meio_pagamento TEXT NOT NULL DEFAULT 'Pix',
            origem TEXT NOT NULL DEFAULT 'BALCAO',
            status_cozinha TEXT NOT NULL DEFAULT 'PREPARANDO' CHECK(status_cozinha IN ('PREPARANDO', 'PRONTO', 'CONCLUIDO')),
            enviado_gerente INTEGER NOT NULL DEFAULT 0,
            data_criacao TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("PRAGMA table_info(pedidos_cozinha)")
    colunas_coz = [c[1] for c in cur.fetchall()]
    if "meio_pagamento" not in colunas_coz:
        cur.execute("ALTER TABLE pedidos_cozinha ADD COLUMN meio_pagamento TEXT NOT NULL DEFAULT 'Pix'")
    if "origem" not in colunas_coz:
        cur.execute("ALTER TABLE pedidos_cozinha ADD COLUMN origem TEXT NOT NULL DEFAULT 'BALCAO'")

    cur.execute("SELECT COUNT(*) FROM pedidos_cozinha")
    if cur.fetchone()[0] == 0:
        ini_coz = [
            (None, "#1201", "Spaghetti alla Carbonara", 1, "Sem pimenta extra", "Pix", "BALCAO", "PRONTO", 0),
            (None, "#1202", "Risotto ai Funghi Porcini", 2, "Ponto al dente", "Cartão Crédito", "BALCAO", "PREPARANDO", 0),
            (None, "#1204", "Gnocchi ao Pesto Genovese", 1, "Cliente Giulia", "Cartão Débito", "SIMULADOR", "PREPARANDO", 0),
            (None, "#1205", "Spaghetti alla Carbonara", 2, "Cliente Marco", "Pix", "SIMULADOR", "PRONTO", 0),
        ]
        cur.executemany(
            """INSERT INTO pedidos_cozinha
               (pedido_id, codigo_pedido, prato_nome, quantidade, observacao, meio_pagamento, origem, status_cozinha, enviado_gerente)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            ini_coz
        )

    cur.execute("""
        CREATE TABLE IF NOT EXISTS recibos_entregas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id TEXT NOT NULL,
            pedido_id INTEGER,
            prato_nome TEXT NOT NULL,
            quantidade INTEGER NOT NULL DEFAULT 1,
            total_compra REAL NOT NULL DEFAULT 0.0,
            status_recibo TEXT NOT NULL DEFAULT 'Aprovado',
            meio_pagamento TEXT NOT NULL DEFAULT 'Pix',
            data_emissao TEXT NOT NULL
        )
    """)
    cur.execute("SELECT COUNT(*) FROM recibos_entregas")
    if cur.fetchone()[0] == 0:
        rec_ini = [
            ("1234567890", None, "Spaghetti alla Carbonara", 2, 137.80, "Aprovado", "Pix", "18/11/2026"),
            ("1234567891", None, "Risotto ai Funghi Porcini", 1, 79.50, "Aprovado", "Cartão Crédito", "18/11/2026"),
            ("1234567892", None, "Lasagna alla Bolognese", 1, 0.0, "Negado", "Cartão Débito", "18/11/2026"),
            ("1234567893", None, "Spaghetti alla Carbonara", 1, 68.90, "Aprovado", "Pix", "18/11/2026"),
        ]
        cur.executemany(
            """INSERT INTO recibos_entregas
               (ticket_id, pedido_id, prato_nome, quantidade, total_compra, status_recibo, meio_pagamento, data_emissao)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            rec_ini
        )

    cur.execute("SELECT COUNT(*) FROM produtos")
    if cur.fetchone()[0] == 0:
        produtos_iniciais = [
            ("Spaghetti alla Carbonara", "Massa artesanal grano duro com guanciale crocante, gemas, pecorino e pimenta.", "Massa", "Disponivel", 68.90, 0, 1, 0.0),
            ("Risotto ai Funghi Porcini", "Arroz arbóreo com funghi porcini, vinho branco e parmesão.", "Massa", "Disponivel", 79.50, 0, 1, 0.0),
            ("Lasagna alla Bolognese", "Camadas de massa ao ragu bolonhesa e molho bechamel.", "Massa", "Disponivel", 64.00, 0, 1, 0.0),
            ("Gnocchi ao Pesto Genovese", "Nhoque de batata artesanal ao molho pesto de manjericão fresco e pinoli.", "Massa", "Disponivel", 61.50, 0, 1, 0.0),
            ("Vinho Chianti Classico DOCG", "Vinho tinto italiano 750ml.", "bebidas", "Disponivel", 135.00, 0, 1, 0.0),
            ("Tomate San Marzano DOP", "Tomates italianos pelados para molho sugo (base dos pratos).", "igrediente", "Indisponivel", 24.90, 0, 15, 24.90),
            ("Massa Grano Duro (Espaguete)", "Massa seca italiana grano duro para preparo na cozinha.", "igrediente", "Disponivel", 36.00, 24, 10, 36.00),
            ("Guanciale Italiano", "Corte curado usado no preparo da Carbonara.", "igrediente", "Disponivel", 84.00, 14, 20, 84.00),
            ("Queijo Pecorino Romano", "Queijo curado de ovelha usado na finalização das massas.", "igrediente", "Disponivel", 96.00, 18, 25, 96.00),
            ("Queijo Parmigiano Reggiano", "Queijo parmesão maturado importado.", "igrediente", "Disponivel", 89.00, 10, 25, 89.00),
            ("Funghi Porcini Seco", "Cogumelos aromáticos para o Risotto ai Funghi.", "igrediente", "Disponivel", 118.00, 16, 40, 118.00),
            ("Arroz Arbóreo", "Grão italiano para risottos cremosos.", "igrediente", "Disponivel", 32.00, 20, 16, 32.00),
            ("Carne Bovina para Ragu", "Corte selecionado para o molho bolonhesa da Lasagna.", "igrediente", "Disponivel", 46.00, 12, 10, 46.00),
        ]
        cur.executemany(
            """INSERT INTO produtos
               (nome_prod, descricao, categoria, status, preco, estoque_un, un_por_kg, custo_kg)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            produtos_iniciais
        )

    if os.path.exists(CARDAPIO_JSON_PATH):
        try:
            with open(CARDAPIO_JSON_PATH, "r", encoding="utf-8") as jf:
                dados_card = json.load(jf)
            for it_c in dados_card.get("itens_cardapio", []):
                nm_c = str(it_c.get("nome_prod", "")).strip()
                if not nm_c:
                    continue
                cur.execute(
                    "SELECT id FROM produtos WHERE categoria IN ('Massa', 'bebidas') AND LOWER(TRIM(nome_prod)) = LOWER(TRIM(?)) LIMIT 1",
                    (nm_c,)
                )
                if not cur.fetchone():
                    cur.execute(
                        "INSERT INTO produtos (nome_prod, descricao, categoria, status, preco) VALUES (?, ?, ?, ?, ?)",
                        (
                            nm_c,
                            str(it_c.get("descricao") or "Sem descrição"),
                            str(it_c.get("categoria") or "Massa"),
                            str(it_c.get("status") or "Disponivel"),
                            float(it_c.get("preco") or 0.0),
                        )
                    )
        except Exception:
            pass
    _sincronizar_json_cardapio(cur)

    cur.execute("SELECT COUNT(*) FROM cadastro_motoboys")
    if cur.fetchone()[0] == 0:
        motos = [
            ("Alessandro Moretti", "(11) 98765-4321", "67MO67", "https://images.unsplash.com/photo-1558981403-c5f9899a28bc?w=300", "Disponivel"),
            ("Lorenzo Bianchi", "(11) 97654-3210", "89IT90", "https://images.unsplash.com/photo-1568772585407-9361f9bf3a87?w=300", "Disponivel"),
            ("Matteo De Luca", "(11) 96543-2109", "45LP22", "https://images.unsplash.com/photo-1558981806-ec527fa84c39?w=300", "Disponivel"),
        ]
        cur.executemany(
            "INSERT INTO cadastro_motoboys (nome_motoboy, telefone, placa, foto, status_entrega) VALUES (?, ?, ?, ?, ?)",
            motos
        )

    cur.execute("SELECT COUNT(*) FROM pedidos")
    if cur.fetchone()[0] == 0:
        pedidos_ini = [
            (1001, None, "Giovanni Romano", "Spaghetti alla Carbonara", 1, "Pix", "Via Roma", "142", "Bela Vista", "São Paulo", "Apto 42", "Entregue", 180, None, 0, "2026-11-25 14:10:00"),
            (1002, None, "Luca Ferrari", "Risotto ai Funghi Porcini", 1, "Cartão Crédito", "Rua Avanhandava", "58", "Bela Vista", "São Paulo", "Casa", "Entregue", 240, None, 0, "2026-11-25 14:25:00"),
            (1003, None, "Francesco Conti", "Lasagna alla Bolognese", 1, "Cartão Débito", "Alameda Santos", "910", "Cerqueira César", "São Paulo", "Bloco B", "Cancelado", 300, None, 0, "2026-11-25 14:40:00"),
        ]
        cur.executemany(
            """INSERT INTO pedidos
               (ticket_id, motoboy_id, cliente_nome, prato_nome, quantidade_item, meio_pagamento, rua, numero, bairro, cidade, complemento, status, duracao_seg, inicio_ts, contabilizado_hoje, data_pedido)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            pedidos_ini
        )

    cur.execute("SELECT COUNT(*) FROM lucro")
    if cur.fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO lucro (faturamento_bruto, despesas, data_registro) VALUES (8450.00, 3120.00, '2026-11-25 15:00:00')"
        )

    conn.commit()
    conn.close()


def cadastrar_funcionario_cozinha(senha):
    inicializar_banco()
    conn = conectar()
    cur = conn.cursor()
    novo_id = gerar_id_funcionario_unico(cur)
    cur.execute(
        "INSERT INTO funcionarios_cozinha (id_func, senha) VALUES (?, ?)",
        (novo_id, str(senha))
    )
    _sincronizar_json_funcionarios(cur)
    conn.commit()
    conn.close()
    return novo_id


def autenticar_funcionario_cozinha(id_func, senha):
    inicializar_banco()
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "SELECT 1 FROM funcionarios_cozinha WHERE id_func = ? AND senha = ?",
        (str(id_func).strip(), str(senha))
    )
    ok = cur.fetchone() is not None
    conn.close()
    return ok


def gerar_id_funcionario_unico(cursor):
    while True:
        num = random.randint(1, 10000000)
        novo_id = f"{num:08d}"
        cursor.execute("SELECT 1 FROM funcionarios_cozinha WHERE id_func = ?", (novo_id,))
        if not cursor.fetchone():
            return novo_id


def gerar_id_unico(cursor):
    while True:
        novo_id = str(random.randint(10000000, 99999999))
        cursor.execute("SELECT 1 FROM usuario WHERE id_user = ?", (novo_id,))
        if not cursor.fetchone():
            return novo_id


def obter_receita_prato(prato_nome):
    chave = str(prato_nome or "").strip().lower()
    if chave in RECEITAS_PRATOS:
        return RECEITAS_PRATOS[chave]
    if "carbonara" in chave:
        return RECEITAS_PRATOS["spaghetti alla carbonara"]
    if "funghi" in chave or "risotto" in chave:
        return RECEITAS_PRATOS["risotto ai funghi porcini"]
    if "lasagna" in chave or "bolognese" in chave:
        return RECEITAS_PRATOS["lasagna alla bolognese"]
    if "gnocchi" in chave or "pesto" in chave:
        return RECEITAS_PRATOS["gnocchi ao pesto genovese"]
    return []


def verificar_e_consumir_estoque_prato(prato_nome, quantidade=1, consumir=True):
    """
    Verifica se todos os ingredientes do prato possuem estoque suficiente e estão disponíveis.
    Se faltar qualquer ingrediente, NÃO permite fazer o pedido e retorna:
      (False, "Faltam ingredientes no estoque (...). Compre mais itens para o estoque antes de fazer este pedido.")
    Se houver estoque suficiente e consumir=True, desconta as unidades usadas.
    """
    inicializar_banco()
    qtd_ped = max(1, int(quantidade or 1))
    receita = obter_receita_prato(prato_nome)
    if not receita:
        return True, ""

    conn = conectar()
    cur = conn.cursor()
    faltando = []
    para_descontar = []

    for ing_nome, qtd_por_prato in receita:
        necessario = int(qtd_por_prato) * qtd_ped
        cur.execute(
            """SELECT id, COALESCE(estoque_un, 0), COALESCE(status, 'Disponivel')
               FROM produtos
               WHERE categoria = 'igrediente' AND LOWER(nome_prod) = LOWER(?)
               LIMIT 1""",
            (ing_nome,)
        )
        row = cur.fetchone()
        if not row:
            faltando.append(f"{ing_nome} (não cadastrado no estoque)")
            continue
        ing_id, est_atual, st_ing = row
        est_atual = int(est_atual or 0)
        if str(st_ing).strip().lower() != "disponivel" or est_atual < necessario:
            faltando.append(f"{ing_nome} (disponível: {est_atual} un, necessário: {necessario} un)")
        else:
            para_descontar.append((ing_id, est_atual - necessario))

    if faltando:
        conn.close()
        lista_str = ", ".join(faltando)
        msg = (
            f"Não é possível fazer este pedido porque faltam ingredientes no estoque: {lista_str}. "
            f"Por favor, compre mais itens para o estoque na tela Gestão de Produtos."
        )
        return False, msg

    if consumir:
        for ing_id, novo_est in para_descontar:
            novo_st = "Disponivel" if novo_est > 0 else "Indisponivel"
            cur.execute(
                "UPDATE produtos SET estoque_un = ?, status = ? WHERE id = ?",
                (novo_est, novo_st, ing_id)
            )
        conn.commit()

    conn.close()
    return True, ""


def gerar_pedido_simulado_apresentacao(forcar=False):
    """
    A cada 20-42 segundos (ou imediatamente se forcar=True), cria um novo pedido automático
    com cliente, prato disponível no estoque e meio de pagamento aleatório para exibição
    na nova tela de Pedidos Recebidos (Apresentação) do funcionário.
    """
    inicializar_banco()
    agora = time.time()
    conn = conectar()
    cur = conn.cursor()

    cur.execute("SELECT COALESCE(prox_sim_ts, 0) FROM configuracoes WHERE id = 1")
    row_ts = cur.fetchone()
    prox_ts = float(row_ts[0] or 0.0) if row_ts else 0.0

    if not forcar and prox_ts > 0 and agora < prox_ts:
        restante = int(prox_ts - agora)
        conn.close()
        return False, restante

    # Agenda o próximo disparo aleatório entre 20 e 42 segundos
    intervalo = random.randint(20, 42)
    novo_prox = agora + intervalo
    cur.execute("UPDATE configuracoes SET prox_sim_ts = ? WHERE id = 1", (novo_prox,))
    conn.commit()
    conn.close()

    pratos_candidatos = [
        "Spaghetti alla Carbonara",
        "Risotto ai Funghi Porcini",
        "Gnocchi ao Pesto Genovese",
        "Lasagna alla Bolognese",
    ]
    random.shuffle(pratos_candidatos)

    prato_escolhido = None
    qtd_escolhida = random.randint(1, 2)
    for p_cand in pratos_candidatos:
        ok_est, _ = verificar_e_consumir_estoque_prato(p_cand, qtd_escolhida, consumir=False)
        if ok_est:
            prato_escolhido = p_cand
            break

    if not prato_escolhido:
        return False, intervalo

    clientes_demo = [
        ("Giulia Conti", "Bela Vista"),
        ("Marco Bellini", "Consolação"),
        ("Sofia Ricci", "Jardins"),
        ("Lorenzo Gallo", "Pinheiros"),
        ("Chiara Esposito", "Moema"),
        ("Matteo Lombardi", "Perdizes"),
    ]
    cli_nome, bairro = random.choice(clientes_demo)
    meio_pgto = random.choice(MEIOS_PAGAMENTO_PADRAO)
    ticket_num = random.randint(3000, 9999)

    conn = conectar()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO pedidos_cozinha
        (pedido_id, codigo_pedido, prato_nome, quantidade, observacao, meio_pagamento, origem, status_cozinha, enviado_gerente)
        VALUES (NULL, ?, ?, ?, ?, ?, 'SIMULADOR', 'PREPARANDO', 0)
    """, (
        f"#{ticket_num}",
        prato_escolhido,
        qtd_escolhida,
        f"{cli_nome} — {bairro}",
        meio_pgto,
    ))
    conn.commit()
    conn.close()
    return True, intervalo


def processar_entregas_e_fila(now_ts=None):
    """
    Verifica entregas em andamento:
    - Quando o tempo restante chega a 0:
      * Marca o pedido como 'Entregue'
      * Incrementa +1 em 'pedidos_hoje_extra'
      * Gera recibo em 'recibos_entregas' com o meio de pagamento do cliente (ou aleatório se vazio)
      * Libera o motoboy vinculado ('Disponivel')
    - Aloca pedidos 'Aguardando motoboy' na fila caso haja motoboy disponível.
    """
    if now_ts is None:
        now_ts = time.time()

    inicializar_banco()
    conn = conectar()
    cur = conn.cursor()

    cur.execute("""
        SELECT id, motoboy_id, duracao_seg, inicio_ts, contabilizado_hoje
        FROM pedidos
        WHERE status = 'Em entrega'
        ORDER BY id ASC
    """)
    em_andamento = cur.fetchall()

    for pid, mid, dur_seg, ini_ts, contab in em_andamento:
        dur_val = int(dur_seg or 240)
        ini_val = float(ini_ts) if ini_ts is not None else now_ts
        restante = dur_val - (now_ts - ini_val)
        if restante <= 0:
            cur.execute(
                "SELECT prato_nome, COALESCE(quantidade_item, 1), COALESCE(meio_pagamento, '') FROM pedidos WHERE id = ?",
                (pid,)
            )
            ped_info = cur.fetchone()
            prato_entregue = (ped_info[0] if ped_info and ped_info[0] else "Prato La Pasta").strip()
            qtd_entregue = int(ped_info[1]) if (ped_info and ped_info[1] and int(ped_info[1]) > 0) else 1
            meio_salvo = (ped_info[2] if ped_info and ped_info[2] else "").strip()

            cur.execute("UPDATE pedidos SET status = 'Entregue' WHERE id = ?", (pid,))
            if not contab:
                cur.execute("UPDATE pedidos SET contabilizado_hoje = 1 WHERE id = ?", (pid,))
                cur.execute("UPDATE configuracoes SET pedidos_hoje_extra = COALESCE(pedidos_hoje_extra, 0) + 1 WHERE id = 1")
                cur.execute("""
                    INSERT INTO vendas_ranking (item_nome, total_vendido)
                    VALUES (?, ?)
                    ON CONFLICT(item_nome) DO UPDATE SET
                        total_vendido = COALESCE(vendas_ranking.total_vendido, 0) + excluded.total_vendido
                """, (prato_entregue, qtd_entregue))
                cur.execute("SELECT COALESCE(preco, 0.0) FROM produtos WHERE nome_prod = ? LIMIT 1", (prato_entregue,))
                preco_row = cur.fetchone()
                preco_unit = float(preco_row[0] or 0.0) if preco_row else 0.0
                valor_pedido = float(qtd_entregue) * preco_unit
                if valor_pedido > 0:
                    cur.execute("INSERT INTO lucro (faturamento_bruto, despesas) VALUES (?, 0.0)", (valor_pedido,))

                cur.execute("SELECT ticket_id FROM pedidos WHERE id = ?", (pid,))
                t_row = cur.fetchone()
                ticket_str = str(t_row[0]) if (t_row and t_row[0]) else str(random.randint(1000000000, 9999999999))
                meio_escolhido = meio_salvo if meio_salvo else random.choice(MEIOS_PAGAMENTO_PADRAO)
                data_emissao_str = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
                cur.execute("""
                    INSERT INTO recibos_entregas
                    (ticket_id, pedido_id, prato_nome, quantidade, total_compra, status_recibo, meio_pagamento, data_emissao)
                    VALUES (?, ?, ?, ?, ?, 'Aprovado', ?, ?)
                """, (ticket_str, pid, prato_entregue, qtd_entregue, valor_pedido, meio_escolhido, data_emissao_str))
            if mid is not None:
                cur.execute("UPDATE cadastro_motoboys SET status_entrega = 'Disponivel' WHERE id = ?", (mid,))

    cur.execute("""
        SELECT id, duracao_seg
        FROM pedidos
        WHERE status = 'Aguardando motoboy'
        ORDER BY id ASC
    """)
    aguardando = cur.fetchall()

    for pid, dur_seg in aguardando:
        cur.execute("""
            SELECT id FROM cadastro_motoboys
            WHERE COALESCE(status_entrega, 'Disponivel') = 'Disponivel'
            ORDER BY id ASC
            LIMIT 1
        """)
        moto_row = cur.fetchone()
        if moto_row:
            mid = moto_row[0]
            dur_val = int(dur_seg) if (dur_seg and int(dur_seg) >= 120) else random.randint(2 * 60, 8 * 60)
            cur.execute("""
                UPDATE pedidos
                SET motoboy_id = ?, status = 'Em entrega', duracao_seg = ?, inicio_ts = ?
                WHERE id = ?
            """, (mid, dur_val, now_ts, pid))
            cur.execute("""
                UPDATE cadastro_motoboys
                SET status_entrega = 'Em entrega'
                WHERE id = ?
            """, (mid,))
        else:
            break

    conn.commit()
    conn.close()


def registrar_pedido_recente_dashboard(prato_nome, status_ped="Em entrega", hora_str=None):
    if hora_str is None:
        hora_str = datetime.datetime.now().strftime("%H:%M")
    if status_ped == "Entregue":
        cor = "#1E5631"
    elif status_ped == "Cancelado":
        cor = "#A61C1C"
    else:
        cor = "#C9972C"
    inicializar_banco()
    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT COALESCE(MAX(codigo_num), 1206) FROM pedidos_recentes_dash")
    prox_num = int(cur.fetchone()[0] or 1206) + 1
    cur.execute(
        "INSERT INTO pedidos_recentes_dash (codigo_num, prato_nome, cor_status, hora_str) VALUES (?, ?, ?, ?)",
        (prox_num, (prato_nome or "Prato La Pasta").strip(), cor, hora_str)
    )
    cur.execute("""
        DELETE FROM pedidos_recentes_dash
        WHERE id NOT IN (
            SELECT id FROM pedidos_recentes_dash ORDER BY id DESC LIMIT 6
        )
    """)
    conn.commit()
    conn.close()
    return prox_num


def despachar_pedido_cozinha_para_entrega(codigo_pedido, prato_nome, quantidade=1, observacao="", meio_pagamento=""):
    """
    Verifica e desconta os ingredientes do estoque. Se faltar algum ingrediente,
    bloqueia o envio e retorna (False, mensagem_erro).
    Caso contrário, cria o pedido para o motoboy com cronômetro de 2 a 8 minutos
    e preserva o meio de pagamento do cliente.
    """
    inicializar_banco()
    ok_est, msg_est = verificar_e_consumir_estoque_prato(prato_nome, quantidade, consumir=True)
    if not ok_est:
        return False, msg_est

    agora = time.time()
    processar_entregas_e_fila(agora)

    digitos = "".join(ch for ch in str(codigo_pedido or "") if ch.isdigit())
    ticket_num = int(digitos) if digitos else random.randint(2000, 9999)
    duracao_aleatoria = random.randint(2 * 60, 8 * 60)
    pgto_final = (meio_pagamento or "").strip() or random.choice(MEIOS_PAGAMENTO_PADRAO)

    cli_nome = "Cliente Cozinha"
    bairro_dest = "Bela Vista"
    if observacao and "—" in str(observacao):
        partes = [p.strip() for p in str(observacao).split("—", 1)]
        if partes[0]:
            cli_nome = partes[0]
        if len(partes) > 1 and partes[1]:
            bairro_dest = partes[1]
    elif observacao:
        cli_nome = str(observacao).strip()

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
        cur.execute("""
            INSERT INTO pedidos
            (ticket_id, motoboy_id, cliente_nome, prato_nome, quantidade_item, meio_pagamento, rua, numero, bairro, cidade, complemento, status, duracao_seg, inicio_ts, contabilizado_hoje)
            VALUES (?, ?, ?, ?, ?, ?, 'Via Roma', '142', ?, 'São Paulo', ?, ?, ?, ?, 0)
        """, (
            ticket_num,
            moto_id,
            cli_nome,
            prato_nome,
            int(quantidade or 1),
            pgto_final,
            bairro_dest,
            str(observacao or ""),
            status_ped,
            duracao_aleatoria,
            agora,
        ))
        cur.execute("UPDATE cadastro_motoboys SET status_entrega = 'Em entrega' WHERE id = ?", (moto_id,))
    else:
        status_ped = "Aguardando motoboy"
        cur.execute("""
            INSERT INTO pedidos
            (ticket_id, motoboy_id, cliente_nome, prato_nome, quantidade_item, meio_pagamento, rua, numero, bairro, cidade, complemento, status, duracao_seg, inicio_ts, contabilizado_hoje)
            VALUES (?, NULL, ?, ?, ?, ?, 'Via Roma', '142', ?, 'São Paulo', ?, ?, ?, NULL, 0)
        """, (
            ticket_num,
            cli_nome,
            prato_nome,
            int(quantidade or 1),
            pgto_final,
            bairro_dest,
            str(observacao or ""),
            status_ped,
            duracao_aleatoria,
        ))

    conn.commit()
    conn.close()
    registrar_pedido_recente_dashboard(prato_nome, status_ped)
    return True, f"Pedido #{ticket_num} enviado ao gerente ({status_ped})!"


if __name__ == "__main__":
    inicializar_banco()


_APP_RESET_EXECUTADO_NO_PROCESSO = False


def resetar_gastos_historico_dashboard():
    """
    Reseta o histórico de gastos exibido no Dashboard (números vermelhos/verdes
    de estoque em compras_estoque_dash) como se fosse um novo dia, preservando
    todo o restante da estrutura e dados do sistema.
    """
    inicializar_banco()
    conn = conectar()
    cur = conn.cursor()
    cur.execute("DELETE FROM compras_estoque_dash")
    conn.commit()
    conn.close()


def resetar_gastos_ao_ligar_app():
    """
    Executa automaticamente apenas quando o app é ligado/iniciado no VS Code
    (uma vez por processo Python), resetando o quanto foi gasto no histórico do Dashboard.
    """
    global _APP_RESET_EXECUTADO_NO_PROCESSO
    if not _APP_RESET_EXECUTADO_NO_PROCESSO:
        _APP_RESET_EXECUTADO_NO_PROCESSO = True
        resetar_gastos_historico_dashboard()


def _sincronizar_json_cardapio(cur):
    try:
        cur.execute("""
            SELECT nome_prod, descricao, categoria, status, preco
            FROM produtos
            WHERE categoria IN ('Massa', 'bebidas')
            ORDER BY id ASC
        """)
        itens = [
            {
                "nome_prod": r[0],
                "descricao": r[1],
                "categoria": r[2],
                "status": r[3],
                "preco": float(r[4] or 0.0),
            }
            for r in cur.fetchall()
        ]
        with open(CARDAPIO_JSON_PATH, "w", encoding="utf-8") as jf:
            json.dump({"itens_cardapio": itens}, jf, ensure_ascii=False, indent=2)
    except Exception:
        pass


def salvar_item_cardapio_json(nome_prod, descricao, categoria, status, preco):
    inicializar_banco()
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """SELECT id FROM produtos
           WHERE categoria IN ('Massa', 'bebidas') AND LOWER(TRIM(nome_prod)) = LOWER(TRIM(?))
           LIMIT 1""",
        (nome_prod,)
    )
    row = cur.fetchone()
    if row:
        cur.execute(
            """UPDATE produtos
               SET descricao = ?, categoria = ?, status = ?, preco = ?
               WHERE id = ?""",
            (descricao or "Sem descrição", categoria, status, float(preco), row[0])
        )
    else:
        cur.execute(
            """INSERT INTO produtos (nome_prod, descricao, categoria, status, preco)
               VALUES (?, ?, ?, ?, ?)""",
            (nome_prod.strip(), descricao or "Sem descrição", categoria, status, float(preco))
        )
    _sincronizar_json_cardapio(cur)
    conn.commit()
    conn.close()


def atualizar_item_cardapio_json(prod_id, descricao=None, preco=None, status=None):
    inicializar_banco()
    conn = conectar()
    cur = conn.cursor()
    if descricao is not None and preco is not None:
        cur.execute(
            "UPDATE produtos SET descricao = ?, preco = ? WHERE id = ?",
            (descricao, float(preco), int(prod_id))
        )
    if status is not None:
        cur.execute(
            "UPDATE produtos SET status = ? WHERE id = ?",
            (status, int(prod_id))
        )
    _sincronizar_json_cardapio(cur)
    conn.commit()
    conn.close()
