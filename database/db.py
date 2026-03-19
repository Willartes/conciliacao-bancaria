"""
Camada de banco de dados - Gerencia conexao e esquema SQLite
"""
import sqlite3
import hashlib
import os
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "conciliacao.db"


def get_connection():
    """Retorna uma conexao com o banco de dados."""
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _hash_senha(senha: str) -> str:
    return hashlib.sha256(senha.encode("utf-8")).hexdigest()


def inicializar_banco():
    """Cria todas as tabelas se nao existirem."""
    conn = get_connection()
    try:
        cursor = conn.cursor()

        # Tabela de usuarios
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                login TEXT NOT NULL UNIQUE,
                senha_hash TEXT NOT NULL,
                perfil TEXT NOT NULL CHECK(perfil IN ('admin','gestor','operador')),
                ativo INTEGER DEFAULT 1,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                ultimo_acesso TIMESTAMP
            )
        """)

        # Tabela de historicos
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS historicos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo TEXT NOT NULL UNIQUE,
                descricao TEXT NOT NULL,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                atualizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Tabela de codigos de conciliacao
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS codigos_conciliacao (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo TEXT NOT NULL UNIQUE,
                descricao TEXT NOT NULL,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                atualizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Tabela de empresas
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS empresas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                razao_social TEXT NOT NULL,
                cnpj TEXT NOT NULL UNIQUE,
                grupo TEXT,
                ativo INTEGER DEFAULT 1,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                atualizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Tabela de regras de conciliacao
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS regras_conciliacao (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                empresa_id INTEGER NOT NULL,
                historico_id INTEGER NOT NULL,
                codigo_conciliacao_id INTEGER NOT NULL,
                tipo TEXT CHECK(tipo IN ('debito', 'credito', 'ambos')) DEFAULT 'ambos',
                observacao TEXT,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                atualizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (empresa_id) REFERENCES empresas(id) ON DELETE CASCADE,
                FOREIGN KEY (historico_id) REFERENCES historicos(id) ON DELETE CASCADE,
                FOREIGN KEY (codigo_conciliacao_id) REFERENCES codigos_conciliacao(id) ON DELETE CASCADE
            )
        """)

        # Tabela de logs de busca
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS logs_busca (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                termo TEXT NOT NULL,
                tipo_busca TEXT,
                resultados INTEGER DEFAULT 0,
                buscado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()
        _inserir_usuarios_padrao(cursor, conn)
        _inserir_dados_exemplo(cursor, conn)
    finally:
        conn.close()


def _inserir_usuarios_padrao(cursor, conn):
    """Cria usuarios padrao na primeira execucao."""
    cursor.execute("SELECT COUNT(*) as total FROM usuarios")
    if cursor.fetchone()["total"] > 0:
        return

    usuarios = [
        ("Administrador", "admin",    _hash_senha("admin123"),    "admin"),
        ("Gestor",        "gestor",   _hash_senha("gestor123"),   "gestor"),
        ("Operador",      "operador", _hash_senha("operador123"), "operador"),
    ]
    cursor.executemany(
        "INSERT OR IGNORE INTO usuarios (nome, login, senha_hash, perfil) VALUES (?,?,?,?)",
        usuarios
    )
    conn.commit()


def _inserir_dados_exemplo(cursor, conn):
    """Insere dados de exemplo se o banco estiver vazio."""
    cursor.execute("SELECT COUNT(*) as total FROM historicos")
    if cursor.fetchone()["total"] > 0:
        return

    historicos = [
        ("59", "Valor referente"),
        ("60", "Pagamento de fornecedor"),
        ("61", "Recebimento de cliente"),
        ("62", "Transferencia entre contas"),
        ("63", "Pagamento de salario"),
        ("64", "Recolhimento de imposto"),
        ("65", "Ajuste de conciliacao"),
        ("66", "Estorno de lancamento"),
        ("70", "Aplicacao financeira"),
        ("71", "Resgate de aplicacao"),
    ]
    cursor.executemany(
        "INSERT OR IGNORE INTO historicos (codigo, descricao) VALUES (?, ?)",
        historicos
    )

    codigos = [
        ("492", "Lancamento financeiro padrao"),
        ("501", "Contas a pagar"),
        ("502", "Contas a receber"),
        ("510", "Folha de pagamento"),
        ("520", "Obrigacoes fiscais"),
        ("530", "Transferencias internas"),
        ("540", "Investimentos"),
        ("550", "Estornos e ajustes"),
    ]
    cursor.executemany(
        "INSERT OR IGNORE INTO codigos_conciliacao (codigo, descricao) VALUES (?, ?)",
        codigos
    )

    empresas = [
        ("Empresa Modelo LTDA", "12345678000190", "Grupo A"),
        ("Comercio Exemplo S/A", "98765432000110", "Grupo B"),
        ("Servicos Demo ME", "11222333000144", None),
    ]
    cursor.executemany(
        "INSERT OR IGNORE INTO empresas (razao_social, cnpj, grupo) VALUES (?, ?, ?)",
        empresas
    )

    conn.commit()

    cursor.execute("SELECT id FROM empresas LIMIT 1")
    emp = cursor.fetchone()
    cursor.execute("SELECT id FROM historicos LIMIT 3")
    hists = cursor.fetchall()
    cursor.execute("SELECT id FROM codigos_conciliacao LIMIT 3")
    cods = cursor.fetchall()

    if emp and hists and cods:
        regras = [
            (emp["id"], hists[0]["id"], cods[0]["id"], "debito",  "Regra padrao de debito"),
            (emp["id"], hists[1]["id"], cods[1]["id"], "credito", "Pagamento a fornecedores"),
            (emp["id"], hists[2]["id"], cods[2]["id"], "ambos",   "Recebimentos gerais"),
        ]
        cursor.executemany(
            "INSERT OR IGNORE INTO regras_conciliacao "
            "(empresa_id, historico_id, codigo_conciliacao_id, tipo, observacao) VALUES (?,?,?,?,?)",
            regras
        )
        conn.commit()
