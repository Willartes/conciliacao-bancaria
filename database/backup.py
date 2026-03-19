"""
Sistema de Backup Automático — Módulo database/backup.py
=========================================================
Responsabilidades:
  - Executar backup via SQLite Online Backup API (seguro, sem lock)
  - Gerenciar configurações persistentes (JSON)
  - Agendar backups automáticos em thread daemon
  - Manter histórico de backups (log interno)
  - Aplicar retenção: remover backups antigos além do limite
  - Restaurar backup para o banco ativo
  - Verificar integridade do backup
"""

import sqlite3
import shutil
import json
import threading
import time
import os
from pathlib import Path
from datetime import datetime, timedelta

# ─── Caminhos base ───────────────────────────────────────────────
_RAIZ         = Path(__file__).parent.parent
DB_PATH       = _RAIZ / "data" / "conciliacao.db"
BACKUP_DIR    = _RAIZ / "data" / "backups"
CONFIG_PATH   = _RAIZ / "data" / "backup_config.json"
HIST_PATH     = _RAIZ / "data" / "backup_historico.json"

# ─── Configuração padrão ─────────────────────────────────────────
CONFIG_PADRAO = {
    "ativo":           True,          # backup automático ligado?
    "intervalo_horas": 24,            # a cada quantas horas
    "max_backups":     10,            # quantos backups manter
    "backup_ao_iniciar": True,        # fazer backup ao abrir o sistema
    "pasta_customizada": "",          # pasta alternativa (vazio = padrão)
    "ultimo_backup":   None,          # ISO timestamp do último backup
}


# ══════════════════════════════════════════════════════════════════
#  CONFIGURAÇÃO
# ══════════════════════════════════════════════════════════════════

def carregar_config() -> dict:
    """Lê config do disco; completa com padrões se campos faltarem."""
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            # Garantir que campos novos existam
            for k, v in CONFIG_PADRAO.items():
                cfg.setdefault(k, v)
            return cfg
        except Exception:
            pass
    return dict(CONFIG_PADRAO)


def salvar_config(cfg: dict):
    """Persiste configuração no disco."""
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


# ══════════════════════════════════════════════════════════════════
#  HISTÓRICO
# ══════════════════════════════════════════════════════════════════

def _carregar_historico() -> list:
    if HIST_PATH.exists():
        try:
            with open(HIST_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []


def _salvar_historico(hist: list):
    HIST_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(HIST_PATH, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2)


def _registrar_historico(caminho: str, tamanho: int, tipo: str, status: str, mensagem: str = ""):
    hist = _carregar_historico()
    hist.insert(0, {
        "timestamp":  datetime.now().isoformat(timespec="seconds"),
        "caminho":    caminho,
        "tamanho_kb": round(tamanho / 1024, 1),
        "tipo":       tipo,       # "automatico" | "manual"
        "status":     status,     # "ok" | "erro" | "restaurado"
        "mensagem":   mensagem,
    })
    # Manter apenas os 100 registros mais recentes no histórico
    _salvar_historico(hist[:100])


def listar_historico() -> list:
    return _carregar_historico()


# ══════════════════════════════════════════════════════════════════
#  PASTA DE BACKUP
# ══════════════════════════════════════════════════════════════════

def _pasta_backup() -> Path:
    cfg = carregar_config()
    custom = cfg.get("pasta_customizada", "").strip()
    if custom and Path(custom).exists():
        pasta = Path(custom)
    else:
        pasta = BACKUP_DIR
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


# ══════════════════════════════════════════════════════════════════
#  EXECUÇÃO DO BACKUP
# ══════════════════════════════════════════════════════════════════

def executar_backup(tipo: str = "manual") -> dict:
    """
    Realiza o backup usando SQLite Online Backup API.
    Retorna dict com: ok, caminho, tamanho_kb, mensagem
    """
    if not DB_PATH.exists():
        return {"ok": False, "caminho": "", "tamanho_kb": 0,
                "mensagem": "Banco de dados não encontrado."}
    try:
        pasta  = _pasta_backup()
        ts     = datetime.now().strftime("%Y%m%d_%H%M%S")
        nome   = f"backup_{tipo}_{ts}.db"
        destino = pasta / nome

        # SQLite Online Backup API — sem travar o banco
        src  = sqlite3.connect(str(DB_PATH))
        dst  = sqlite3.connect(str(destino))
        src.backup(dst)
        dst.close()
        src.close()

        # Verificar integridade
        ok_integridade, msg_integ = verificar_integridade(str(destino))
        if not ok_integridade:
            destino.unlink(missing_ok=True)
            _registrar_historico("", 0, tipo, "erro",
                                  f"Falha de integridade: {msg_integ}")
            return {"ok": False, "caminho": "", "tamanho_kb": 0,
                    "mensagem": f"Backup corrompido: {msg_integ}"}

        tamanho = destino.stat().st_size
        _registrar_historico(str(destino), tamanho, tipo, "ok", "Backup concluído com sucesso")

        # Atualizar ultimo_backup na config
        cfg = carregar_config()
        cfg["ultimo_backup"] = datetime.now().isoformat(timespec="seconds")
        salvar_config(cfg)

        # Aplicar retenção
        _aplicar_retencao()

        return {
            "ok":         True,
            "caminho":    str(destino),
            "tamanho_kb": round(tamanho / 1024, 1),
            "mensagem":   f"Backup salvo: {nome}",
        }

    except Exception as e:
        _registrar_historico("", 0, tipo, "erro", str(e))
        return {"ok": False, "caminho": "", "tamanho_kb": 0, "mensagem": str(e)}


# ══════════════════════════════════════════════════════════════════
#  RETENÇÃO
# ══════════════════════════════════════════════════════════════════

def _aplicar_retencao():
    """Remove backups mais antigos além do limite configurado."""
    cfg = carregar_config()
    maximo = max(1, int(cfg.get("max_backups", 10)))
    pasta = _pasta_backup()

    arquivos = sorted(
        pasta.glob("backup_*.db"),
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )
    excluidos = 0
    for arq in arquivos[maximo:]:
        try:
            arq.unlink()
            excluidos += 1
        except Exception:
            pass
    return excluidos


# ══════════════════════════════════════════════════════════════════
#  LISTAR BACKUPS EXISTENTES
# ══════════════════════════════════════════════════════════════════

def listar_backups() -> list:
    """
    Retorna lista de dicts com info de cada arquivo .db na pasta de backup.
    Ordenado do mais recente para o mais antigo.
    """
    pasta = _pasta_backup()
    resultado = []
    for arq in sorted(pasta.glob("backup_*.db"),
                      key=lambda p: p.stat().st_mtime, reverse=True):
        stat = arq.stat()
        partes = arq.stem.split("_")           # backup_manual_20250318_143000
        tipo   = partes[1] if len(partes) > 1 else "?"
        resultado.append({
            "nome":       arq.name,
            "caminho":    str(arq),
            "tamanho_kb": round(stat.st_size / 1024, 1),
            "tipo":       tipo,
            "data_mod":   datetime.fromtimestamp(stat.st_mtime).strftime("%d/%m/%Y %H:%M:%S"),
            "timestamp":  stat.st_mtime,
        })
    return resultado


# ══════════════════════════════════════════════════════════════════
#  INTEGRIDADE
# ══════════════════════════════════════════════════════════════════

def verificar_integridade(caminho: str) -> tuple[bool, str]:
    """Executa PRAGMA integrity_check no arquivo informado."""
    try:
        conn = sqlite3.connect(caminho)
        resultado = conn.execute("PRAGMA integrity_check").fetchone()
        conn.close()
        if resultado and resultado[0] == "ok":
            return True, "ok"
        return False, str(resultado[0]) if resultado else "sem resultado"
    except Exception as e:
        return False, str(e)


# ══════════════════════════════════════════════════════════════════
#  RESTAURAÇÃO
# ══════════════════════════════════════════════════════════════════

def restaurar_backup(caminho_backup: str) -> dict:
    """
    Restaura um backup para o banco ativo.
    Antes de restaurar, cria um backup de segurança do banco atual.
    """
    try:
        if not Path(caminho_backup).exists():
            return {"ok": False, "mensagem": "Arquivo de backup não encontrado."}

        # Verificar integridade do backup antes de restaurar
        ok, msg = verificar_integridade(caminho_backup)
        if not ok:
            return {"ok": False, "mensagem": f"Backup corrompido ({msg}). Restauração cancelada."}

        # Backup de segurança do banco atual antes de sobrescrever
        resultado_seg = executar_backup("seguranca_pre_restore")
        if not resultado_seg["ok"]:
            return {"ok": False,
                    "mensagem": f"Não foi possível criar backup de segurança: {resultado_seg['mensagem']}"}

        # Restaurar via Online Backup API (de backup → banco ativo)
        src = sqlite3.connect(caminho_backup)
        dst = sqlite3.connect(str(DB_PATH))
        src.backup(dst)
        dst.close()
        src.close()

        nome_bkp = Path(caminho_backup).name
        _registrar_historico(caminho_backup, Path(caminho_backup).stat().st_size,
                              "restauracao", "restaurado",
                              f"Banco restaurado a partir de: {nome_bkp}")

        return {
            "ok": True,
            "mensagem": (
                f"✓ Banco restaurado com sucesso!\n\n"
                f"Arquivo: {nome_bkp}\n"
                f"Backup de segurança criado antes da restauração."
            ),
        }
    except Exception as e:
        _registrar_historico(caminho_backup, 0, "restauracao", "erro", str(e))
        return {"ok": False, "mensagem": str(e)}


# ══════════════════════════════════════════════════════════════════
#  AGENDADOR (THREAD DAEMON)
# ══════════════════════════════════════════════════════════════════

class AgendadorBackup:
    """
    Thread daemon que executa backups automáticos no intervalo configurado.
    Seguro para Tkinter — nunca toca na UI diretamente.
    Notifica via callback (chamado na thread principal via after()).
    """

    def __init__(self):
        self._thread: threading.Thread | None = None
        self._parar  = threading.Event()
        self._callback_sucesso = None   # fn(resultado_dict) → chamado via after()
        self._app_ref = None            # referência à janela Tk para after()

    def iniciar(self, app_ref=None, callback_sucesso=None):
        """Inicia a thread daemon. Pode ser chamado várias vezes (idempotente)."""
        self._app_ref          = app_ref
        self._callback_sucesso = callback_sucesso
        if self._thread and self._thread.is_alive():
            return
        self._parar.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="BackupScheduler")
        self._thread.start()

    def parar(self):
        self._parar.set()

    def _loop(self):
        """Loop principal — acorda a cada 60 s e verifica se está na hora."""
        while not self._parar.is_set():
            try:
                cfg = carregar_config()
                if cfg.get("ativo") and cfg.get("intervalo_horas", 24) > 0:
                    ultimo_str = cfg.get("ultimo_backup")
                    intervalo  = timedelta(hours=float(cfg["intervalo_horas"]))
                    deve_fazer = False

                    if not ultimo_str:
                        deve_fazer = True
                    else:
                        try:
                            ultimo_dt = datetime.fromisoformat(ultimo_str)
                            deve_fazer = datetime.now() - ultimo_dt >= intervalo
                        except ValueError:
                            deve_fazer = True

                    if deve_fazer:
                        resultado = executar_backup("automatico")
                        # Notificar UI na thread principal
                        if self._app_ref and self._callback_sucesso and resultado["ok"]:
                            try:
                                self._app_ref.after(
                                    0, lambda r=resultado: self._callback_sucesso(r)
                                )
                            except Exception:
                                pass
            except Exception:
                pass

            # Dorme 60 s em pequenos pedaços (responsivo ao sinal de parar)
            for _ in range(60):
                if self._parar.is_set():
                    break
                time.sleep(1)

    def proximo_backup(self) -> str:
        """Retorna string legível com o tempo até o próximo backup automático."""
        cfg = carregar_config()
        if not cfg.get("ativo"):
            return "Desativado"
        ultimo_str = cfg.get("ultimo_backup")
        if not ultimo_str:
            return "Aguardando (primeiro backup)"
        try:
            ultimo_dt = datetime.fromisoformat(ultimo_str)
            proximo   = ultimo_dt + timedelta(hours=float(cfg["intervalo_horas"]))
            delta     = proximo - datetime.now()
            if delta.total_seconds() <= 0:
                return "Em breve"
            h, rem = divmod(int(delta.total_seconds()), 3600)
            m      = rem // 60
            if h > 0:
                return f"Em {h}h {m:02d}min"
            return f"Em {m}min"
        except Exception:
            return "—"


# Instância global do agendador
agendador = AgendadorBackup()
