"""
Modulo de autenticacao e controle de acesso — logic/auth.py

Perfis e permissoes:
  admin    — acesso total: todas as telas + gerenciar usuarios + backup
  gestor   — acesso total exceto gerenciar usuarios e backup
  operador — somente leitura: busca + relatorios (sem cadastrar/editar/excluir)
"""

import hashlib
from database.db import get_connection

# ── Sessao ativa (usuario logado) ─────────────────────────────────
_sessao: dict | None = None


def get_sessao() -> dict | None:
    return _sessao


def get_perfil() -> str:
    return (_sessao or {}).get("perfil", "")


def get_nome() -> str:
    return (_sessao or {}).get("nome", "")


def esta_logado() -> bool:
    return _sessao is not None


# ── Permissoes por perfil ─────────────────────────────────────────
# Cada chave representa uma capacidade. True = permitido.
PERMISSOES = {
    "admin": {
        "ver_busca":        True,
        "ver_historicos":   True,
        "ver_codigos":      True,
        "ver_empresas":     True,
        "ver_regras":       True,
        "ver_importacao":   True,
        "ver_relatorios":   True,
        "ver_backup":       True,
        "ver_usuarios":     True,   # exclusivo admin
        "editar":           True,
        "excluir":          True,
        "importar":         True,
        "exportar":         True,
    },
    "gestor": {
        "ver_busca":        True,
        "ver_historicos":   True,
        "ver_codigos":      True,
        "ver_empresas":     True,
        "ver_regras":       True,
        "ver_importacao":   True,
        "ver_relatorios":   True,
        "ver_backup":       False,
        "ver_usuarios":     False,
        "editar":           True,
        "excluir":          True,
        "importar":         True,
        "exportar":         True,
    },
    "operador": {
        "ver_busca":        True,
        "ver_historicos":   True,
        "ver_codigos":      True,
        "ver_empresas":     True,
        "ver_regras":       True,
        "ver_importacao":   False,
        "ver_relatorios":   True,
        "ver_backup":       False,
        "ver_usuarios":     False,
        "editar":           False,   # so leitura
        "excluir":          False,
        "importar":         False,
        "exportar":         True,
    },
}

# Menu items visiveis por perfil (chave = destino de _navegar)
MENU_POR_PERFIL = {
    "admin":    ["dashboard","historicos","codigos","empresas","regras",
                 "importacao","relatorios","backup","usuarios"],
    "gestor":   ["dashboard","historicos","codigos","empresas","regras",
                 "importacao","relatorios"],
    "operador": ["dashboard","historicos","codigos","empresas","regras",
                 "relatorios"],
}


def pode(permissao: str) -> bool:
    """Verifica se o usuario logado tem a permissao solicitada."""
    perfil = get_perfil()
    return PERMISSOES.get(perfil, {}).get(permissao, False)


def menu_visivel() -> list:
    """Retorna lista de telas visiveis para o perfil logado."""
    return MENU_POR_PERFIL.get(get_perfil(), [])


# ── Hash ──────────────────────────────────────────────────────────

def _hash(senha: str) -> str:
    return hashlib.sha256(senha.encode("utf-8")).hexdigest()


# ── Autenticacao ──────────────────────────────────────────────────

def autenticar(login: str, senha: str) -> dict | None:
    """
    Verifica credenciais. Retorna dict do usuario se OK, None se falhar.
    Atualiza ultimo_acesso no banco.
    """
    global _sessao
    with get_connection() as conn:
        user = conn.execute(
            "SELECT * FROM usuarios WHERE login=? AND ativo=1",
            (login.strip().lower(),)
        ).fetchone()

    if not user:
        return None
    if user["senha_hash"] != _hash(senha):
        return None

    # Atualizar ultimo acesso
    with get_connection() as conn:
        conn.execute(
            "UPDATE usuarios SET ultimo_acesso=CURRENT_TIMESTAMP WHERE id=?",
            (user["id"],)
        )
        conn.commit()

    _sessao = {
        "id":     user["id"],
        "nome":   user["nome"],
        "login":  user["login"],
        "perfil": user["perfil"],
    }
    return _sessao


def logout():
    global _sessao
    _sessao = None


# ── CRUD de usuarios (admin only) ─────────────────────────────────

def listar_usuarios():
    with get_connection() as conn:
        return conn.execute(
            "SELECT id, nome, login, perfil, ativo, criado_em, ultimo_acesso "
            "FROM usuarios ORDER BY perfil, nome"
        ).fetchall()


def criar_usuario(nome: str, login: str, senha: str, perfil: str):
    if perfil not in ("admin", "gestor", "operador"):
        raise ValueError("Perfil invalido.")
    if len(senha) < 6:
        raise ValueError("Senha deve ter no minimo 6 caracteres.")
    login = login.strip().lower()
    with get_connection() as conn:
        existe = conn.execute(
            "SELECT id FROM usuarios WHERE login=?", (login,)
        ).fetchone()
        if existe:
            raise ValueError(f"Login '{login}' ja esta em uso.")
        conn.execute(
            "INSERT INTO usuarios (nome, login, senha_hash, perfil) VALUES (?,?,?,?)",
            (nome.strip(), login, _hash(senha), perfil)
        )
        conn.commit()


def atualizar_usuario(id_: int, nome: str, login: str, perfil: str,
                       nova_senha: str = ""):
    if perfil not in ("admin", "gestor", "operador"):
        raise ValueError("Perfil invalido.")
    login = login.strip().lower()
    with get_connection() as conn:
        existe = conn.execute(
            "SELECT id FROM usuarios WHERE login=? AND id!=?", (login, id_)
        ).fetchone()
        if existe:
            raise ValueError(f"Login '{login}' ja esta em uso.")
        if nova_senha:
            if len(nova_senha) < 6:
                raise ValueError("Senha deve ter no minimo 6 caracteres.")
            conn.execute(
                "UPDATE usuarios SET nome=?, login=?, perfil=?, senha_hash=?, "
                "atualizado_em=CURRENT_TIMESTAMP WHERE id=?",
                (nome.strip(), login, perfil, _hash(nova_senha), id_)
            )
        else:
            conn.execute(
                "UPDATE usuarios SET nome=?, login=?, perfil=?, "
                "atualizado_em=CURRENT_TIMESTAMP WHERE id=?",
                (nome.strip(), login, perfil, id_)
            )
        conn.commit()


def alternar_ativo(id_: int):
    """Liga/desliga usuario. Nao permite desativar o proprio usuario logado."""
    if _sessao and _sessao["id"] == id_:
        raise ValueError("Voce nao pode desativar sua propria conta.")
    with get_connection() as conn:
        atual = conn.execute(
            "SELECT ativo FROM usuarios WHERE id=?", (id_,)
        ).fetchone()
        if not atual:
            raise ValueError("Usuario nao encontrado.")
        # Garantir que sempre exista ao menos 1 admin ativo
        if atual["ativo"] == 1:
            u = conn.execute(
                "SELECT perfil FROM usuarios WHERE id=?", (id_,)
            ).fetchone()
            if u["perfil"] == "admin":
                qtd = conn.execute(
                    "SELECT COUNT(*) FROM usuarios WHERE perfil='admin' AND ativo=1"
                ).fetchone()[0]
                if qtd <= 1:
                    raise ValueError("Nao e possivel desativar o unico administrador ativo.")
        novo = 0 if atual["ativo"] == 1 else 1
        conn.execute("UPDATE usuarios SET ativo=? WHERE id=?", (novo, id_))
        conn.commit()


def trocar_propria_senha(senha_atual: str, nova_senha: str):
    """Permite que qualquer usuario troque sua propria senha."""
    if not _sessao:
        raise ValueError("Nenhum usuario logado.")
    if len(nova_senha) < 6:
        raise ValueError("Nova senha deve ter no minimo 6 caracteres.")
    with get_connection() as conn:
        user = conn.execute(
            "SELECT senha_hash FROM usuarios WHERE id=?", (_sessao["id"],)
        ).fetchone()
        if not user or user["senha_hash"] != _hash(senha_atual):
            raise ValueError("Senha atual incorreta.")
        conn.execute(
            "UPDATE usuarios SET senha_hash=? WHERE id=?",
            (_hash(nova_senha), _sessao["id"])
        )
        conn.commit()
