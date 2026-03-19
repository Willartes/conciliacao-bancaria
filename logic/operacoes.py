"""
Camada de lógica - Operações CRUD e regras de negócio
"""
import re
from database.db import get_connection


# ─────────────────────────── UTILITÁRIOS ───────────────────────────

def formatar_cnpj(cnpj: str) -> str:
    """Remove formatação e retorna apenas números."""
    return re.sub(r'\D', '', cnpj)


def validar_cnpj(cnpj: str) -> bool:
    """Validação básica de CNPJ (14 dígitos)."""
    nums = formatar_cnpj(cnpj)
    return len(nums) == 14


def cnpj_formatado(cnpj: str) -> str:
    """Formata CNPJ para exibição: XX.XXX.XXX/XXXX-XX"""
    n = formatar_cnpj(cnpj)
    if len(n) == 14:
        return f"{n[:2]}.{n[2:5]}.{n[5:8]}/{n[8:12]}-{n[12:]}"
    return cnpj


# ─────────────────────────── HISTÓRICOS ────────────────────────────

def listar_historicos():
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM historicos ORDER BY CAST(codigo AS INTEGER)"
        ).fetchall()


def buscar_historico_por_id(id_):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM historicos WHERE id = ?", (id_,)
        ).fetchone()


def criar_historico(codigo: str, descricao: str):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO historicos (codigo, descricao) VALUES (?, ?)",
            (codigo.strip(), descricao.strip())
        )
        conn.commit()


def atualizar_historico(id_: int, codigo: str, descricao: str):
    with get_connection() as conn:
        conn.execute(
            "UPDATE historicos SET codigo=?, descricao=?, atualizado_em=CURRENT_TIMESTAMP WHERE id=?",
            (codigo.strip(), descricao.strip(), id_)
        )
        conn.commit()


def excluir_historico(id_: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM historicos WHERE id=?", (id_,))
        conn.commit()


def sugerir_historicos(termo: str):
    with get_connection() as conn:
        like = f"%{termo}%"
        return conn.execute(
            "SELECT * FROM historicos WHERE codigo LIKE ? OR descricao LIKE ? LIMIT 10",
            (like, like)
        ).fetchall()


# ──────────────────────── CÓDIGOS CONCILIAÇÃO ──────────────────────

def listar_codigos_conciliacao():
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM codigos_conciliacao ORDER BY CAST(codigo AS INTEGER)"
        ).fetchall()


def buscar_codigo_conciliacao_por_id(id_):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM codigos_conciliacao WHERE id = ?", (id_,)
        ).fetchone()


def criar_codigo_conciliacao(codigo: str, descricao: str):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO codigos_conciliacao (codigo, descricao) VALUES (?, ?)",
            (codigo.strip(), descricao.strip())
        )
        conn.commit()


def atualizar_codigo_conciliacao(id_: int, codigo: str, descricao: str):
    with get_connection() as conn:
        conn.execute(
            "UPDATE codigos_conciliacao SET codigo=?, descricao=?, atualizado_em=CURRENT_TIMESTAMP WHERE id=?",
            (codigo.strip(), descricao.strip(), id_)
        )
        conn.commit()


def excluir_codigo_conciliacao(id_: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM codigos_conciliacao WHERE id=?", (id_,))
        conn.commit()


def sugerir_codigos(termo: str):
    with get_connection() as conn:
        like = f"%{termo}%"
        return conn.execute(
            "SELECT * FROM codigos_conciliacao WHERE codigo LIKE ? OR descricao LIKE ? LIMIT 10",
            (like, like)
        ).fetchall()


# ─────────────────────────── EMPRESAS ──────────────────────────────

def listar_empresas():
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM empresas WHERE ativo=1 ORDER BY razao_social"
        ).fetchall()


def buscar_empresa_por_id(id_):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM empresas WHERE id = ?", (id_,)
        ).fetchone()


def criar_empresa(razao_social: str, cnpj: str, grupo: str = None):
    cnpj_limpo = formatar_cnpj(cnpj)
    if not validar_cnpj(cnpj_limpo):
        raise ValueError("CNPJ inválido. Deve conter 14 dígitos.")
    with get_connection() as conn:
        # Verificar duplicidade
        existe = conn.execute(
            "SELECT id FROM empresas WHERE cnpj=?", (cnpj_limpo,)
        ).fetchone()
        if existe:
            raise ValueError("CNPJ já cadastrado para outra empresa.")
        conn.execute(
            "INSERT INTO empresas (razao_social, cnpj, grupo) VALUES (?, ?, ?)",
            (razao_social.strip(), cnpj_limpo, grupo.strip() if grupo else None)
        )
        conn.commit()


def atualizar_empresa(id_: int, razao_social: str, cnpj: str, grupo: str = None):
    cnpj_limpo = formatar_cnpj(cnpj)
    if not validar_cnpj(cnpj_limpo):
        raise ValueError("CNPJ inválido. Deve conter 14 dígitos.")
    with get_connection() as conn:
        existe = conn.execute(
            "SELECT id FROM empresas WHERE cnpj=? AND id!=?", (cnpj_limpo, id_)
        ).fetchone()
        if existe:
            raise ValueError("CNPJ já cadastrado para outra empresa.")
        conn.execute(
            "UPDATE empresas SET razao_social=?, cnpj=?, grupo=?, atualizado_em=CURRENT_TIMESTAMP WHERE id=?",
            (razao_social.strip(), cnpj_limpo, grupo.strip() if grupo else None, id_)
        )
        conn.commit()


def excluir_empresa(id_: int):
    with get_connection() as conn:
        conn.execute("UPDATE empresas SET ativo=0 WHERE id=?", (id_,))
        conn.commit()


# ──────────────────────── REGRAS CONCILIAÇÃO ───────────────────────

def listar_regras(empresa_id: int = None):
    query = """
        SELECT r.id, e.razao_social, e.cnpj,
               h.codigo as hist_codigo, h.descricao as hist_descricao,
               c.codigo as conc_codigo, c.descricao as conc_descricao,
               r.tipo, r.observacao, r.criado_em
        FROM regras_conciliacao r
        JOIN empresas e ON r.empresa_id = e.id
        JOIN historicos h ON r.historico_id = h.id
        JOIN codigos_conciliacao c ON r.codigo_conciliacao_id = c.id
        WHERE e.ativo = 1
    """
    params = []
    if empresa_id:
        query += " AND r.empresa_id = ?"
        params.append(empresa_id)
    query += " ORDER BY e.razao_social, h.codigo"
    with get_connection() as conn:
        return conn.execute(query, params).fetchall()


def criar_regra(empresa_id, historico_id, codigo_conciliacao_id, tipo, observacao=None):
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO regras_conciliacao
               (empresa_id, historico_id, codigo_conciliacao_id, tipo, observacao)
               VALUES (?, ?, ?, ?, ?)""",
            (empresa_id, historico_id, codigo_conciliacao_id, tipo, observacao)
        )
        conn.commit()


def atualizar_regra(id_, empresa_id, historico_id, codigo_conciliacao_id, tipo, observacao=None):
    with get_connection() as conn:
        conn.execute(
            """UPDATE regras_conciliacao SET empresa_id=?, historico_id=?,
               codigo_conciliacao_id=?, tipo=?, observacao=?, atualizado_em=CURRENT_TIMESTAMP
               WHERE id=?""",
            (empresa_id, historico_id, codigo_conciliacao_id, tipo, observacao, id_)
        )
        conn.commit()


def excluir_regra(id_: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM regras_conciliacao WHERE id=?", (id_,))
        conn.commit()


def buscar_regra_por_id(id_):
    with get_connection() as conn:
        return conn.execute("""
            SELECT r.*, e.razao_social, e.cnpj,
                   h.codigo as hist_codigo, h.descricao as hist_descricao,
                   c.codigo as conc_codigo, c.descricao as conc_descricao
            FROM regras_conciliacao r
            JOIN empresas e ON r.empresa_id = e.id
            JOIN historicos h ON r.historico_id = h.id
            JOIN codigos_conciliacao c ON r.codigo_conciliacao_id = c.id
            WHERE r.id = ?
        """, (id_,)).fetchone()


# ──────────────────────────── BUSCA ────────────────────────────────

def busca_geral(termo: str):
    """Busca em todas as entidades relacionadas."""
    like = f"%{termo}%"
    query = """
        SELECT DISTINCT
            r.id,
            e.razao_social,
            e.cnpj,
            e.grupo,
            h.codigo as hist_codigo,
            h.descricao as hist_descricao,
            c.codigo as conc_codigo,
            c.descricao as conc_descricao,
            r.tipo,
            r.observacao
        FROM regras_conciliacao r
        JOIN empresas e ON r.empresa_id = e.id
        JOIN historicos h ON r.historico_id = h.id
        JOIN codigos_conciliacao c ON r.codigo_conciliacao_id = c.id
        WHERE e.ativo = 1
          AND (
            e.razao_social LIKE ?
            OR e.cnpj LIKE ?
            OR h.codigo LIKE ?
            OR h.descricao LIKE ?
            OR c.codigo LIKE ?
            OR c.descricao LIKE ?
            OR r.observacao LIKE ?
          )
        ORDER BY e.razao_social, h.codigo
        LIMIT 200
    """
    params = [like] * 7
    with get_connection() as conn:
        resultados = conn.execute(query, params).fetchall()
        # Registrar log
        conn.execute(
            "INSERT INTO logs_busca (termo, tipo_busca, resultados) VALUES (?, ?, ?)",
            (termo, "geral", len(resultados))
        )
        conn.commit()
    return resultados


# ────────────────────────── RELATÓRIOS ─────────────────────────────

def top_termos_buscados(limite=10, **_):
    with get_connection() as conn:
        return conn.execute("""
            SELECT termo, COUNT(*) as vezes, SUM(resultados) as total_resultados
            FROM logs_busca
            GROUP BY termo
            ORDER BY vezes DESC
            LIMIT ?
        """, (limite,)).fetchall()


def estatisticas_gerais():
    with get_connection() as conn:
        stats = {}
        stats["historicos"] = conn.execute("SELECT COUNT(*) FROM historicos").fetchone()[0]
        stats["codigos"] = conn.execute("SELECT COUNT(*) FROM codigos_conciliacao").fetchone()[0]
        stats["empresas"] = conn.execute("SELECT COUNT(*) FROM empresas WHERE ativo=1").fetchone()[0]
        stats["regras"] = conn.execute("SELECT COUNT(*) FROM regras_conciliacao").fetchone()[0]
        stats["buscas"] = conn.execute("SELECT COUNT(*) FROM logs_busca").fetchone()[0]
        return stats


def limpar_logs_busca():
    """Remove todos os registros de log de busca."""
    with get_connection() as conn:
        conn.execute("DELETE FROM logs_busca")
        conn.commit()


# ─────────────────── DADOS PARA EXPORTAÇÃO ──────────────────────────

def dados_exportacao_regras():
    """Retorna colunas e dados de todas as regras para exportação."""
    colunas = [
        "Empresa", "CNPJ", "Grupo",
        "Cód. Histórico", "Desc. Histórico",
        "Cód. Conciliação", "Desc. Conciliação",
        "Tipo", "Observação", "Criado em"
    ]
    rows = []
    with get_connection() as conn:
        dados = conn.execute("""
            SELECT e.razao_social, e.cnpj, e.grupo,
                   h.codigo, h.descricao,
                   c.codigo, c.descricao,
                   r.tipo, r.observacao, r.criado_em
            FROM regras_conciliacao r
            JOIN empresas e ON r.empresa_id = e.id
            JOIN historicos h ON r.historico_id = h.id
            JOIN codigos_conciliacao c ON r.codigo_conciliacao_id = c.id
            WHERE e.ativo = 1
            ORDER BY e.razao_social, h.codigo
        """).fetchall()
    tipo_map = {"debito": "Débito", "credito": "Crédito", "ambos": "Ambos"}
    for d in dados:
        rows.append([
            d[0], cnpj_formatado(d[1]), d[2] or "",
            d[3], d[4], d[5], d[6],
            tipo_map.get(d[7], d[7]),
            d[8] or "",
            d[9][:16] if d[9] else ""
        ])
    return colunas, rows


def dados_exportacao_historicos():
    colunas = ["Código", "Descrição", "Criado em"]
    rows = []
    for h in listar_historicos():
        rows.append([h["codigo"], h["descricao"], h["criado_em"][:16] if h["criado_em"] else ""])
    return colunas, rows


def dados_exportacao_codigos():
    colunas = ["Código", "Descrição", "Criado em"]
    rows = []
    for c in listar_codigos_conciliacao():
        rows.append([c["codigo"], c["descricao"], c["criado_em"][:16] if c["criado_em"] else ""])
    return colunas, rows


def dados_exportacao_empresas():
    colunas = ["Razão Social", "CNPJ", "Grupo", "Criado em"]
    rows = []
    for e in listar_empresas():
        rows.append([
            e["razao_social"], cnpj_formatado(e["cnpj"]),
            e["grupo"] or "",
            e["criado_em"][:10] if e["criado_em"] else ""
        ])
    return colunas, rows


def dados_exportacao_buscas():
    colunas = ["Termo", "Vezes Buscado", "Total de Resultados"]
    rows = []
    for r in top_termos_buscados(limite=200):
        rows.append([r["termo"], r["vezes"], r["total_resultados"]])
    return colunas, rows
