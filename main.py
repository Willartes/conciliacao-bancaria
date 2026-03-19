"""
Interface principal - Aplicação Desktop de Conciliação Bancária
Versão 1.3 — com tela de login e controle de acesso por perfil
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from database.db import inicializar_banco
import logic.operacoes as op
import logic.auth as auth
import database.backup as bkp

# ─────────────────────────── PALETA DE CORES ───────────────────────
CORES = {
    "bg_principal":    "#F0F4F8",
    "bg_sidebar":      "#1E2A3A",
    "bg_sidebar_hover":"#2D3F55",
    "bg_card":         "#FFFFFF",
    "azul_primario":   "#2563EB",
    "azul_hover":      "#1D4ED8",
    "verde":           "#16A34A",
    "vermelho":        "#DC2626",
    "amarelo":         "#D97706",
    "roxo":            "#7C3AED",
    "texto_claro":     "#FFFFFF",
    "texto_escuro":    "#1E293B",
    "texto_secundario":"#64748B",
    "borda":           "#E2E8F0",
    "linha_par":       "#F8FAFC",
    "linha_impar":     "#FFFFFF",
    "selecao":         "#DBEAFE",
}



# ══════════════════════════════════════════════════════════════════
#  TELA DE LOGIN
# ══════════════════════════════════════════════════════════════════

class LoginWindow(tk.Toplevel):
    """Janela modal de login — exibida antes da aplicação principal."""

    def __init__(self, app: "AppConciliacao"):
        super().__init__()
        self._app = app
        self.title("Conciliação Bancária — Login")
        self.geometry("440x540")
        self.resizable(False, False)
        self.configure(bg=CORES["bg_sidebar"])
        self.protocol("WM_DELETE_WINDOW", self._fechar)
        # Centralizar na tela
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x  = (sw - 440) // 2
        y  = (sh - 540) // 2
        self.geometry(f"440x540+{x}+{y}")
        self._tentativas = 0
        self._construir()
        self.grab_set()
        self.focus_force()

    def _construir(self):
        # ── Topo com logo ──────────────────────────────────────────
        topo = tk.Frame(self, bg=CORES["bg_sidebar"], pady=30)
        topo.pack(fill="x")
        tk.Label(topo, text="⚖", font=("Segoe UI", 44),
                 bg=CORES["bg_sidebar"], fg="#60A5FA").pack()
        tk.Label(topo, text="Conciliação Bancária",
                 font=("Segoe UI", 16, "bold"),
                 bg=CORES["bg_sidebar"], fg=CORES["texto_claro"]).pack()
        tk.Label(topo, text="Acesso ao sistema",
                 font=("Segoe UI", 10),
                 bg=CORES["bg_sidebar"], fg="#94A3B8").pack(pady=(2, 0))

        # ── Card de login ──────────────────────────────────────────
        card = tk.Frame(self, bg=CORES["bg_card"],
                        highlightbackground="#334155",
                        highlightthickness=1)
        card.pack(fill="x", padx=40, pady=(0, 10))
        card.pack_propagate(False)
        card.configure(height=260)

        inner = tk.Frame(card, bg=CORES["bg_card"], padx=28, pady=24)
        inner.pack(fill="both", expand=True)

        # Login
        tk.Label(inner, text="Login", font=("Segoe UI", 10, "bold"),
                 bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                 anchor="w").pack(fill="x")
        self._entry_login = tk.Entry(
            inner, font=("Segoe UI", 12), relief="flat", bd=0,
            bg="#F8FAFC", fg=CORES["texto_escuro"],
            insertbackground=CORES["azul_primario"],
            highlightbackground=CORES["borda"],
            highlightthickness=1,
        )
        self._entry_login.pack(fill="x", ipady=8, pady=(3, 14))

        # Senha
        tk.Label(inner, text="Senha", font=("Segoe UI", 10, "bold"),
                 bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                 anchor="w").pack(fill="x")
        senha_frame = tk.Frame(inner, bg="#F8FAFC",
                                highlightbackground=CORES["borda"],
                                highlightthickness=1)
        senha_frame.pack(fill="x", pady=(3, 0))
        self._entry_senha = tk.Entry(
            senha_frame, font=("Segoe UI", 12), relief="flat", bd=0,
            bg="#F8FAFC", fg=CORES["texto_escuro"], show="●",
            insertbackground=CORES["azul_primario"],
        )
        self._entry_senha.pack(side="left", fill="x", expand=True, ipady=8, padx=(6, 0))
        self._var_mostrar = tk.BooleanVar(value=False)
        self._btn_olho = tk.Label(
            senha_frame, text="👁", font=("Segoe UI", 12),
            bg="#F8FAFC", fg="#94A3B8", cursor="hand2", padx=8
        )
        self._btn_olho.pack(side="right")
        self._btn_olho.bind("<Button-1>", self._toggle_senha)

        # Mensagem de erro
        self._lbl_erro = tk.Label(inner, text="", font=("Segoe UI", 9),
                                   bg=CORES["bg_card"], fg=CORES["vermelho"],
                                   wraplength=340)
        self._lbl_erro.pack(pady=(10, 0))

        # Enter para logar
        self._entry_login.bind("<Return>", lambda e: self._entry_senha.focus())
        self._entry_senha.bind("<Return>", lambda e: self._autenticar())
        self._entry_login.focus()

        # ── Botão entrar ───────────────────────────────────────────
        btn_frame = tk.Frame(self, bg=CORES["bg_sidebar"])
        btn_frame.pack(fill="x", padx=40)

        self._btn_entrar = tk.Button(
            btn_frame, text="ENTRAR", font=("Segoe UI", 12, "bold"),
            bg=CORES["azul_primario"], fg="white", relief="flat",
            pady=12, cursor="hand2",
            activebackground=CORES["azul_hover"], activeforeground="white",
            command=self._autenticar
        )
        self._btn_entrar.pack(fill="x")
        self._btn_entrar.bind("<Enter>", lambda e: self._btn_entrar.config(bg=CORES["azul_hover"]))
        self._btn_entrar.bind("<Leave>", lambda e: self._btn_entrar.config(bg=CORES["azul_primario"]))

        # ── Rodapé com perfis padrão ───────────────────────────────
        rodape = tk.Frame(self, bg=CORES["bg_sidebar"])
        rodape.pack(fill="x", padx=40, pady=(18, 0))
        tk.Label(rodape, text="Usuários padrão do sistema:",
                 font=("Segoe UI", 8, "bold"),
                 bg=CORES["bg_sidebar"], fg="#64748B").pack(anchor="w")

        perfis = [
            ("admin",    "admin123",    "#EF4444"),
            ("gestor",   "gestor123",   "#F59E0B"),
            ("operador", "operador123", "#10B981"),
        ]
        for login, senha, cor in perfis:
            linha = tk.Frame(rodape, bg=CORES["bg_sidebar"])
            linha.pack(fill="x", pady=1)
            tk.Label(linha, text=f"  {login}", font=("Segoe UI", 8, "bold"),
                     bg=CORES["bg_sidebar"], fg=cor, width=10, anchor="w").pack(side="left")
            tk.Label(linha, text=f"/ {senha}", font=("Segoe UI", 8),
                     bg=CORES["bg_sidebar"], fg="#475569").pack(side="left")
            # Clique rápido para preencher
            def _preencher(e, l=login, s=senha):
                self._entry_login.delete(0, "end"); self._entry_login.insert(0, l)
                self._entry_senha.delete(0, "end"); self._entry_senha.insert(0, s)
            linha.bind("<Button-1>", _preencher)
            for child in linha.winfo_children():
                child.bind("<Button-1>", _preencher)
                child.config(cursor="hand2")

    def _toggle_senha(self, e=None):
        if self._entry_senha.cget("show") == "●":
            self._entry_senha.config(show="")
            self._btn_olho.config(fg=CORES["azul_primario"])
        else:
            self._entry_senha.config(show="●")
            self._btn_olho.config(fg="#94A3B8")

    def _autenticar(self):
        login = self._entry_login.get().strip()
        senha = self._entry_senha.get()

        if not login or not senha:
            self._lbl_erro.config(text="Preencha login e senha.")
            return

        # Visual: botão travado durante validação
        self._btn_entrar.config(text="Verificando...", state="disabled")
        self.update_idletasks()

        sessao = auth.autenticar(login, senha)

        self._btn_entrar.config(text="ENTRAR", state="normal")

        if sessao:
            self._lbl_erro.config(text="")
            self.destroy()
            self._app.on_login_sucesso()
        else:
            self._tentativas += 1
            if self._tentativas >= 5:
                self._lbl_erro.config(
                    text="Muitas tentativas. Verifique suas credenciais.")
                self._btn_entrar.config(state="disabled")
                self.after(10000, lambda: self._btn_entrar.config(state="normal"))
                self._tentativas = 0
            else:
                self._lbl_erro.config(
                    text=f"Login ou senha incorretos. "
                         f"(tentativa {self._tentativas}/5)")
            self._entry_senha.delete(0, "end")
            self._entry_senha.focus()

    def _fechar(self):
        """Fechar login = encerrar aplicação."""
        self._app.destroy()


# ══════════════════════════════════════════════════════════════════
#  APP PRINCIPAL
# ══════════════════════════════════════════════════════════════════

class AppConciliacao(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sistema de Conciliação Bancária — v1.3")
        self.geometry("1360x820")
        self.minsize(1100, 680)
        self.configure(bg=CORES["bg_principal"])
        self._frame_atual = None
        self._configurar_estilos()
        # Mostra login antes de qualquer coisa
        self._mostrar_login()

    # ── Login ──────────────────────────────────────────────────────

    def _mostrar_login(self):
        """Oculta janela principal e abre tela de login."""
        self.withdraw()
        LoginWindow(self)

    def on_login_sucesso(self):
        """Chamado pela LoginWindow após autenticação bem-sucedida."""
        self.deiconify()
        self._construir_layout()
        self._navegar("dashboard")
        self.after(1500, self._iniciar_backup_sistema)

    def _logout(self):
        if not messagebox.askyesno("Sair", "Deseja encerrar a sessão?"):
            return
        auth.logout()
        # Destruir layout atual
        for w in self.winfo_children():
            w.destroy()
        self._frame_atual = None
        self._mostrar_login()

    # ── Backup ────────────────────────────────────────────────────

    def _iniciar_backup_sistema(self):
        cfg = bkp.carregar_config()
        if cfg.get("backup_ao_iniciar", True):
            resultado = bkp.executar_backup("abertura")
            if resultado["ok"]:
                self._notificar_backup(resultado, silencioso=True)
        bkp.agendador.iniciar(
            app_ref=self,
            callback_sucesso=lambda r: self._notificar_backup(r, silencioso=True)
        )
        self._atualizar_status_bar()

    def _notificar_backup(self, resultado: dict, silencioso: bool = False):
        msg = f"💾 Backup: {resultado['mensagem']}  ({resultado['tamanho_kb']} KB)"
        self._lbl_status.config(text=msg, fg=CORES["verde"])
        if not silencioso:
            messagebox.showinfo("Backup Concluído", resultado["mensagem"])

    def _atualizar_status_bar(self):
        proximo = bkp.agendador.proximo_backup()
        cfg = bkp.carregar_config()
        if cfg.get("ativo", True):
            self._lbl_proximo.config(text=f"⏰ Próximo backup: {proximo}")
        else:
            self._lbl_proximo.config(text="⏰ Backup automático: Desativado")
        self.after(60_000, self._atualizar_status_bar)

    # ── Estilos ───────────────────────────────────────────────────

    def _configurar_estilos(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("Treeview",
            background=CORES["bg_card"], foreground=CORES["texto_escuro"],
            fieldbackground=CORES["bg_card"], rowheight=28,
            font=("Segoe UI", 10), borderwidth=0)
        s.configure("Treeview.Heading",
            background=CORES["azul_primario"], foreground=CORES["texto_claro"],
            font=("Segoe UI", 10, "bold"), relief="flat", padding=(8, 6))
        s.map("Treeview",
            background=[("selected", CORES["selecao"])],
            foreground=[("selected", CORES["texto_escuro"])])
        s.configure("Vertical.TScrollbar",
            background=CORES["borda"], troughcolor=CORES["bg_principal"],
            borderwidth=0, arrowsize=14)
        s.configure("TCombobox",
            fieldbackground=CORES["bg_card"], background=CORES["bg_card"],
            foreground=CORES["texto_escuro"], padding=6)

    # ── Layout ────────────────────────────────────────────────────

    def _construir_layout(self):
        # Limpar widgets antigos se houver (re-login)
        for w in self.winfo_children():
            w.destroy()

        main_frame = tk.Frame(self, bg=CORES["bg_principal"])
        main_frame.pack(fill="both", expand=True)

        # Sidebar
        self.sidebar = tk.Frame(main_frame, bg=CORES["bg_sidebar"], width=220)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Logo
        logo = tk.Frame(self.sidebar, bg=CORES["bg_sidebar"], pady=16)
        logo.pack(fill="x")
        tk.Label(logo, text="⚖", font=("Segoe UI", 26),
                 bg=CORES["bg_sidebar"], fg="#60A5FA").pack()
        tk.Label(logo, text="Conciliação\nBancária", font=("Segoe UI", 11, "bold"),
                 bg=CORES["bg_sidebar"], fg=CORES["texto_claro"], justify="center").pack()

        ttk.Separator(self.sidebar, orient="horizontal").pack(fill="x", pady=4, padx=15)

        # Info do usuário logado
        perfil_cores = {
            "admin":    ("#EF4444", "Admin"),
            "gestor":   ("#F59E0B", "Gestor"),
            "operador": ("#10B981", "Operador"),
        }
        cor_badge, label_perfil = perfil_cores.get(auth.get_perfil(), ("#94A3B8", "—"))

        user_frame = tk.Frame(self.sidebar, bg=CORES["bg_sidebar"], padx=14, pady=8)
        user_frame.pack(fill="x")
        tk.Label(user_frame, text=f"👤  {auth.get_nome()}",
                 font=("Segoe UI", 9, "bold"),
                 bg=CORES["bg_sidebar"], fg="#E2E8F0", anchor="w").pack(fill="x")
        badge = tk.Label(user_frame, text=f"  {label_perfil.upper()}  ",
                          font=("Segoe UI", 8, "bold"),
                          bg=cor_badge, fg="white",
                          relief="flat", padx=4, pady=1)
        badge.pack(anchor="w", pady=(2, 0))

        ttk.Separator(self.sidebar, orient="horizontal").pack(fill="x", pady=4, padx=15)

        # Menu dinâmico por perfil
        self._botoes_menu = {}
        todos_menus = [
            ("🔍", "Busca Rápida",     "dashboard"),
            ("📋", "Históricos",        "historicos"),
            ("🔢", "Cód. Conciliação",  "codigos"),
            ("🏢", "Empresas",          "empresas"),
            ("🔗", "Regras",            "regras"),
            ("📥", "Importar Planilha", "importacao"),
            ("📊", "Relatórios",        "relatorios"),
            ("💾", "Backup",            "backup"),
            ("👥", "Usuários",          "usuarios"),
        ]
        visiveis = auth.menu_visivel()
        for icon, label, chave in todos_menus:
            if chave not in visiveis:
                continue
            btn = SidebarButton(self.sidebar, icon, label,
                                lambda c=chave: self._navegar(c))
            btn.pack(fill="x", padx=8, pady=2)
            self._botoes_menu[chave] = btn

        # Botão Sair
        ttk.Separator(self.sidebar, orient="horizontal").pack(fill="x", pady=4, padx=15)
        SidebarButton(self.sidebar, "🚪", "Sair",
                      self._logout).pack(fill="x", padx=8, pady=2)

        tk.Label(self.sidebar, text="v1.3 — 2025",
                 font=("Segoe UI", 8), bg=CORES["bg_sidebar"],
                 fg=CORES["texto_secundario"]).pack(side="bottom", pady=8)

        # Área de conteúdo
        self.content_area = tk.Frame(main_frame, bg=CORES["bg_principal"])
        self.content_area.pack(side="left", fill="both", expand=True)

        # Status bar
        status_bar = tk.Frame(self, bg=CORES["bg_sidebar"], height=26)
        status_bar.pack(side="bottom", fill="x")
        status_bar.pack_propagate(False)
        self._lbl_status = tk.Label(
            status_bar, text="Sistema pronto.", font=("Segoe UI", 8),
            bg=CORES["bg_sidebar"], fg="#94A3B8", anchor="w")
        self._lbl_status.pack(side="left", padx=12)
        self._lbl_proximo = tk.Label(
            status_bar, text="", font=("Segoe UI", 8),
            bg=CORES["bg_sidebar"], fg="#94A3B8", anchor="e")
        self._lbl_proximo.pack(side="right", padx=12)

    def _navegar(self, destino: str):
        for chave, btn in self._botoes_menu.items():
            btn.set_ativo(chave == destino)
        if self._frame_atual:
            self._frame_atual.destroy()
        frames = {
            "dashboard":  FrameDashboard,
            "historicos": FrameHistoricos,
            "codigos":    FrameCodigos,
            "empresas":   FrameEmpresas,
            "regras":     FrameRegras,
            "importacao": FrameImportacao,
            "relatorios": FrameRelatorios,
            "backup":     FrameBackup,
            "usuarios":   FrameUsuarios,
        }
        cls = frames.get(destino, FrameDashboard)
        self._frame_atual = cls(self.content_area)
        self._frame_atual.pack(fill="both", expand=True)


# ══════════════════════════════════════════════════════════════════
#  WIDGETS REUTILIZÁVEIS
# ══════════════════════════════════════════════════════════════════

class SidebarButton(tk.Frame):
    def __init__(self, parent, icon, label, comando):
        super().__init__(parent, bg=CORES["bg_sidebar"], cursor="hand2", pady=2)
        self._ativo = False
        self.inner = tk.Frame(self, bg=CORES["bg_sidebar"], padx=12, pady=8, cursor="hand2")
        self.inner.pack(fill="x")
        tk.Label(self.inner, text=icon, font=("Segoe UI", 14),
                 bg=CORES["bg_sidebar"], fg="#94A3B8").pack(side="left")
        self.lbl = tk.Label(self.inner, text=label, font=("Segoe UI", 10),
                            bg=CORES["bg_sidebar"], fg="#CBD5E1", anchor="w")
        self.lbl.pack(side="left", padx=8, fill="x", expand=True)
        for w in [self, self.inner, self.lbl]:
            w.bind("<Button-1>", lambda e: comando())
            w.bind("<Enter>",    self._on_enter)
            w.bind("<Leave>",    self._on_leave)

    def _on_enter(self, e=None):
        if not self._ativo:
            for w in [self.inner, self.lbl]: w.config(bg=CORES["bg_sidebar_hover"])

    def _on_leave(self, e=None):
        if not self._ativo:
            for w in [self.inner, self.lbl]: w.config(bg=CORES["bg_sidebar"])

    def set_ativo(self, ativo: bool):
        self._ativo = ativo
        bg = CORES["azul_primario"] if ativo else CORES["bg_sidebar"]
        fg = CORES["texto_claro"]   if ativo else "#CBD5E1"
        for w in [self.inner, self.lbl]: w.config(bg=bg)
        self.lbl.config(fg=fg)


class TituloFrame(tk.Frame):
    def __init__(self, parent, titulo, subtitulo=""):
        super().__init__(parent, bg=CORES["bg_principal"])
        tk.Label(self, text=titulo, font=("Segoe UI", 18, "bold"),
                 bg=CORES["bg_principal"], fg=CORES["texto_escuro"]).pack(anchor="w")
        if subtitulo:
            tk.Label(self, text=subtitulo, font=("Segoe UI", 10),
                     bg=CORES["bg_principal"], fg=CORES["texto_secundario"]).pack(anchor="w")


class BotaoAcao(tk.Button):
    _MAP = {
        "azul":     ("#2563EB", "#1D4ED8"),
        "verde":    ("#16A34A", "#15803D"),
        "vermelho": ("#DC2626", "#B91C1C"),
        "cinza":    ("#64748B", "#475569"),
        "roxo":     ("#7C3AED", "#6D28D9"),
        "amarelo":  ("#D97706", "#B45309"),
    }
    def __init__(self, parent, texto, comando, cor="azul", **kwargs):
        bg, hv = self._MAP.get(cor, self._MAP["azul"])
        super().__init__(parent, text=texto, command=comando,
                         bg=bg, fg="white", font=("Segoe UI", 10, "bold"),
                         relief="flat", padx=14, pady=7, cursor="hand2",
                         activebackground=hv, activeforeground="white", bd=0, **kwargs)
        self.bind("<Enter>", lambda e: self.config(bg=hv))
        self.bind("<Leave>", lambda e: self.config(bg=bg))


class CampoTexto(tk.Frame):
    def __init__(self, parent, placeholder="", largura=200, **kwargs):
        super().__init__(parent, bg=CORES["bg_card"],
                         highlightbackground=CORES["borda"], highlightthickness=1, bd=0)
        self.entry = tk.Entry(self, font=("Segoe UI", 11), bg=CORES["bg_card"],
                              fg=CORES["texto_escuro"], relief="flat",
                              width=largura // 8,
                              insertbackground=CORES["azul_primario"], bd=4)
        self.entry.pack(fill="x", expand=True)
        self._ph = placeholder
        self._mostrar_ph()
        self.entry.bind("<FocusIn>",  self._remover_ph)
        self.entry.bind("<FocusOut>", self._mostrar_ph)

    def _mostrar_ph(self, e=None):
        if not self.entry.get():
            self.entry.insert(0, self._ph)
            self.entry.config(fg="#9CA3AF")

    def _remover_ph(self, e=None):
        if self.entry.get() == self._ph:
            self.entry.delete(0, "end")
            self.entry.config(fg=CORES["texto_escuro"])

    def get(self):
        v = self.entry.get()
        return "" if v == self._ph else v

    def set(self, valor):
        self.entry.delete(0, "end")
        self.entry.config(fg=CORES["texto_escuro"])
        self.entry.insert(0, valor)

    def limpar(self):
        self.entry.delete(0, "end")
        self._mostrar_ph()


class TabelaBase(tk.Frame):
    def __init__(self, parent, colunas, larguras=None, **kwargs):
        super().__init__(parent, bg=CORES["bg_card"],
                         highlightbackground=CORES["borda"], highlightthickness=1, **kwargs)
        ft = tk.Frame(self, bg=CORES["bg_card"])
        ft.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(ft, columns=colunas, show="headings", selectmode="browse")
        for i, col in enumerate(colunas):
            w = larguras[i] if larguras else 150
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w, minwidth=40)
        sy = ttk.Scrollbar(ft, orient="vertical",   command=self.tree.yview)
        sx = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sy.pack(side="right", fill="y")
        sx.pack(side="bottom", fill="x")
        self.tree.tag_configure("par",   background=CORES["linha_par"])
        self.tree.tag_configure("impar", background=CORES["linha_impar"])
        self.tree.tag_configure("ok",    background="#DCFCE7")
        self.tree.tag_configure("erro",  background="#FEE2E2")
        self.tree.tag_configure("ign",   background="#FEF9C3")

    def limpar(self):
        for i in self.tree.get_children(): self.tree.delete(i)

    def inserir(self, valores, tag=None):
        if tag is None:
            tag = "par" if len(self.tree.get_children()) % 2 == 0 else "impar"
        return self.tree.insert("", "end", values=valores, tags=(tag,))

    def selecionado(self):
        sel = self.tree.selection()
        return self.tree.item(sel[0], "values") if sel else None


# ── Banner de acesso restrito ──────────────────────────────────────

def _banner_somente_leitura(parent):
    """Exibe faixa informando que o perfil tem acesso somente leitura."""
    f = tk.Frame(parent, bg="#FEF9C3",
                 highlightbackground="#FDE047", highlightthickness=1)
    f.pack(fill="x", padx=30, pady=(16, 0))
    tk.Label(f, text="🔒  Seu perfil (Operador) tem acesso somente leitura. "
                     "Cadastros, edições e exclusões não estão disponíveis.",
             font=("Segoe UI", 9), bg="#FEF9C3", fg="#92400E",
             pady=7, padx=12, anchor="w").pack(fill="x")


# ══════════════════════════════════════════════════════════════════
#  HELPER DE EXPORTAÇÃO (abre janela de opções)
# ══════════════════════════════════════════════════════════════════

def _exportar_dados(janela_pai, titulo_rel, fn_dados):
    from logic.exportacao import exportar_excel, exportar_pdf, pasta_padrao_exportacao
    from datetime import datetime

    win = tk.Toplevel(janela_pai)
    win.title("Exportar Relatório")
    win.geometry("480x270")
    win.resizable(False, False)
    win.configure(bg=CORES["bg_card"])
    win.grab_set()

    tk.Label(win, text="📤 Exportar Relatório", font=("Segoe UI", 14, "bold"),
             bg=CORES["bg_card"], fg=CORES["texto_escuro"]).pack(pady=(20, 4))
    tk.Label(win, text=titulo_rel, font=("Segoe UI", 10),
             bg=CORES["bg_card"], fg=CORES["texto_secundario"]).pack()
    ttk.Separator(win, orient="horizontal").pack(fill="x", padx=20, pady=12)

    fmt_frame = tk.Frame(win, bg=CORES["bg_card"])
    fmt_frame.pack()
    tk.Label(fmt_frame, text="Formato:", font=("Segoe UI", 10, "bold"),
             bg=CORES["bg_card"]).pack(side="left", padx=(0, 10))
    formato_var = tk.StringVar(value="xlsx")
    tk.Radiobutton(fmt_frame, text="Excel (.xlsx)", variable=formato_var, value="xlsx",
                   bg=CORES["bg_card"], font=("Segoe UI", 10)).pack(side="left", padx=8)
    tk.Radiobutton(fmt_frame, text="PDF (.pdf)", variable=formato_var, value="pdf",
                   bg=CORES["bg_card"], font=("Segoe UI", 10)).pack(side="left", padx=8)

    lbl_status = tk.Label(win, text="", font=("Segoe UI", 10),
                          bg=CORES["bg_card"], wraplength=440)
    lbl_status.pack(pady=8)

    def executar():
        fmt = formato_var.get()
        ts  = datetime.now().strftime("%Y%m%d_%H%M%S")
        nome = f"{titulo_rel.replace(' ', '_').replace('/', '-')}_{ts}.{fmt}"
        caminho = filedialog.asksaveasfilename(
            parent=win, initialdir=pasta_padrao_exportacao(),
            initialfile=nome, defaultextension=f".{fmt}",
            filetypes=[("Excel", "*.xlsx")] if fmt == "xlsx" else [("PDF", "*.pdf")],
            title="Salvar relatório"
        )
        if not caminho: return
        lbl_status.config(text="⏳ Gerando arquivo...", fg=CORES["amarelo"])
        win.update_idletasks()
        try:
            colunas, dados = fn_dados()
            if not dados:
                lbl_status.config(text="⚠ Nenhum dado para exportar.", fg=CORES["amarelo"]); return
            if fmt == "xlsx":
                exportar_excel(dados, colunas, titulo_rel, caminho)
            else:
                exportar_pdf(dados, colunas, titulo_rel, caminho)
            lbl_status.config(text=f"✓ Exportado com sucesso!\n{caminho}", fg=CORES["verde"])
        except Exception as e:
            lbl_status.config(text=f"✗ Erro: {e}", fg=CORES["vermelho"])

    btn_f = tk.Frame(win, bg=CORES["bg_card"])
    btn_f.pack(pady=(4, 16))
    BotaoAcao(btn_f, "💾 Salvar", executar,    "azul" ).pack(side="left", padx=8)
    BotaoAcao(btn_f, "✖ Fechar", win.destroy, "cinza").pack(side="left", padx=8)


# ══════════════════════════════════════════════════════════════════
#  FRAME DASHBOARD
# ══════════════════════════════════════════════════════════════════

class FrameDashboard(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=CORES["bg_principal"])
        self._ultimo_resultado = []
        self._construir()

    def _construir(self):
        pad = tk.Frame(self, bg=CORES["bg_principal"])
        pad.pack(fill="both", expand=True, padx=30, pady=25)

        TituloFrame(pad, "🔍 Busca Rápida",
                    "Pesquise por empresa, CNPJ, código de histórico ou conciliação"
                    ).pack(anchor="w", pady=(0, 20))

        busca_frame = tk.Frame(pad, bg=CORES["bg_card"],
                                highlightbackground=CORES["azul_primario"],
                                highlightthickness=2, bd=0)
        busca_frame.pack(fill="x", pady=(0, 6))
        tk.Label(busca_frame, text="🔍", font=("Segoe UI", 14),
                 bg=CORES["bg_card"], fg=CORES["azul_primario"]).pack(side="left", padx=12)
        self.campo_busca = tk.Entry(busca_frame, font=("Segoe UI", 13),
                                     bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                                     relief="flat", bd=8,
                                     insertbackground=CORES["azul_primario"])
        self.campo_busca.pack(side="left", fill="x", expand=True)
        self.campo_busca.insert(0, "Digite empresa, CNPJ, código ou descrição...")
        self.campo_busca.config(fg="#9CA3AF")
        self.campo_busca.bind("<FocusIn>",    self._clear_hint)
        self.campo_busca.bind("<FocusOut>",   self._set_hint)
        self.campo_busca.bind("<Return>",     lambda e: self._buscar())
        self.campo_busca.bind("<KeyRelease>", self._busca_ao_digitar)

        btn_row = tk.Frame(busca_frame, bg=CORES["bg_card"])
        btn_row.pack(side="right", padx=6, pady=6)
        BotaoAcao(btn_row, "Buscar",       self._buscar,          "azul").pack(side="left", padx=(0, 4))
        BotaoAcao(btn_row, "📤 Exportar",  self._exportar_resultado, "roxo").pack(side="left")

        self.lbl_resultado = tk.Label(pad, text="", font=("Segoe UI", 10),
                                       bg=CORES["bg_principal"], fg=CORES["texto_secundario"])
        self.lbl_resultado.pack(anchor="w", pady=(0, 8))

        colunas  = ["ID", "Empresa", "CNPJ", "Histórico", "Desc. Histórico",
                    "Cód. Conc.", "Desc. Conciliação", "Tipo", "Observação"]
        larguras = [40, 200, 140, 80, 200, 90, 200, 80, 200]
        self.tabela = TabelaBase(pad, colunas, larguras)
        self.tabela.pack(fill="both", expand=True)

        stats_frame = tk.Frame(pad, bg=CORES["bg_principal"])
        stats_frame.pack(fill="x", pady=(15, 0))
        stats = op.estatisticas_gerais()
        for icon, label, valor, cor in [
            ("📋", "Históricos",        stats["historicos"], CORES["azul_primario"]),
            ("🔢", "Cód. Conciliação",  stats["codigos"],    CORES["roxo"]),
            ("🏢", "Empresas",          stats["empresas"],   CORES["verde"]),
            ("🔗", "Regras",            stats["regras"],     CORES["amarelo"]),
            ("🔍", "Buscas Realizadas", stats["buscas"],     CORES["texto_secundario"]),
        ]:
            card = tk.Frame(stats_frame, bg=CORES["bg_card"],
                            highlightbackground=CORES["borda"],
                            highlightthickness=1, padx=16, pady=12)
            card.pack(side="left", padx=(0, 12), ipadx=4)
            tk.Label(card, text=icon,       font=("Segoe UI", 18), bg=CORES["bg_card"]).pack()
            tk.Label(card, text=str(valor), font=("Segoe UI", 20, "bold"),
                     bg=CORES["bg_card"], fg=cor).pack()
            tk.Label(card, text=label,      font=("Segoe UI", 9),
                     bg=CORES["bg_card"], fg=CORES["texto_secundario"]).pack()

    def _clear_hint(self, e):
        if self.campo_busca.get() == "Digite empresa, CNPJ, código ou descrição...":
            self.campo_busca.delete(0, "end")
            self.campo_busca.config(fg=CORES["texto_escuro"])

    def _set_hint(self, e):
        if not self.campo_busca.get():
            self.campo_busca.insert(0, "Digite empresa, CNPJ, código ou descrição...")
            self.campo_busca.config(fg="#9CA3AF")

    def _busca_ao_digitar(self, e):
        t = self.campo_busca.get()
        if t and t != "Digite empresa, CNPJ, código ou descrição..." and len(t) >= 2:
            self._buscar()

    def _buscar(self):
        termo = self.campo_busca.get().strip()
        if not termo or termo == "Digite empresa, CNPJ, código ou descrição...": return
        resultados = op.busca_geral(termo)
        self._ultimo_resultado = resultados
        self.tabela.limpar()
        tipo_map = {"debito": "Débito", "credito": "Crédito", "ambos": "Ambos"}
        for r in resultados:
            self.tabela.inserir([
                r["id"], r["razao_social"], op.cnpj_formatado(r["cnpj"]),
                r["hist_codigo"], r["hist_descricao"],
                r["conc_codigo"], r["conc_descricao"],
                tipo_map.get(r["tipo"], r["tipo"]),
                r["observacao"] or ""
            ])
        n = len(resultados)
        self.lbl_resultado.config(
            text=f"✓ {n} resultado(s) encontrado(s)" if n else "Nenhum resultado encontrado.",
            fg=CORES["verde"] if n else CORES["vermelho"]
        )

    def _exportar_resultado(self):
        if not self._ultimo_resultado:
            messagebox.showinfo("Aviso", "Realize uma busca antes de exportar."); return
        tipo_map = {"debito": "Débito", "credito": "Crédito", "ambos": "Ambos"}
        colunas = ["ID", "Empresa", "CNPJ", "Histórico", "Desc. Histórico",
                   "Cód. Conciliação", "Desc. Conciliação", "Tipo", "Observação"]
        cache = list(self._ultimo_resultado)
        def fn():
            return colunas, [
                [r["id"], r["razao_social"], op.cnpj_formatado(r["cnpj"]),
                 r["hist_codigo"], r["hist_descricao"],
                 r["conc_codigo"], r["conc_descricao"],
                 tipo_map.get(r["tipo"], r["tipo"]),
                 r["observacao"] or ""]
                for r in cache
            ]
        _exportar_dados(self, "Resultado da Busca", fn)


# ══════════════════════════════════════════════════════════════════
#  FRAME HISTÓRICOS
# ══════════════════════════════════════════════════════════════════

class FrameHistoricos(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=CORES["bg_principal"])
        self._id_editando = None
        self._construir()
        self._carregar()

    def _construir(self):
        pad = tk.Frame(self, bg=CORES["bg_principal"])
        pad.pack(fill="both", expand=True, padx=30, pady=25)

        header = tk.Frame(pad, bg=CORES["bg_principal"])
        header.pack(fill="x", pady=(0, 15))
        TituloFrame(header, "📋 Históricos",
                    "Gerencie os códigos de histórico contábil").pack(side="left", anchor="w")
        br = tk.Frame(header, bg=CORES["bg_principal"])
        br.pack(side="right")
        BotaoAcao(br, "📤 Exportar", self._exportar, "roxo").pack(side="left", padx=(0, 8))
        if auth.pode("editar"):
            BotaoAcao(br, "+ Novo", self._novo, "verde").pack(side="left")

        if not auth.pode("editar"):
            _banner_somente_leitura(pad)

        if auth.pode("editar"):
            form = tk.LabelFrame(pad, text=" Cadastro/Edição ",
                                 font=("Segoe UI", 10, "bold"),
                                 bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                                 bd=1, relief="groove", padx=16, pady=12)
            form.pack(fill="x", pady=(12, 12))

            row = tk.Frame(form, bg=CORES["bg_card"])
            row.pack(fill="x")
            tk.Label(row, text="Código:",    font=("Segoe UI", 10, "bold"), bg=CORES["bg_card"]).pack(side="left")
            self.campo_codigo = CampoTexto(row, "Ex: 59", 100)
            self.campo_codigo.pack(side="left", padx=(4, 20))
            tk.Label(row, text="Descrição:", font=("Segoe UI", 10, "bold"), bg=CORES["bg_card"]).pack(side="left")
            self.campo_descricao = CampoTexto(row, "Ex: Valor referente", 400)
            self.campo_descricao.pack(side="left", padx=4, fill="x", expand=True)

            btns = tk.Frame(form, bg=CORES["bg_card"])
            btns.pack(fill="x", pady=(10, 0))
            BotaoAcao(btns, "💾 Salvar",             self._salvar,  "azul"   ).pack(side="left", padx=(0, 8))
            BotaoAcao(btns, "✏️ Editar Selecionado", self._editar,  "cinza"  ).pack(side="left", padx=(0, 8))
            BotaoAcao(btns, "🗑️ Excluir",            self._excluir, "vermelho").pack(side="left")
            BotaoAcao(btns, "✖ Limpar",              self._limpar,  "cinza"  ).pack(side="right")

        self.lbl_msg = tk.Label(pad, text="", font=("Segoe UI", 10), bg=CORES["bg_principal"])
        self.lbl_msg.pack(anchor="w", pady=(0, 6))

        self.tabela = TabelaBase(pad, ["ID", "Código", "Descrição", "Criado em"],
                                  [50, 80, 420, 160])
        self.tabela.pack(fill="both", expand=True)
        if auth.pode("editar"):
            self.tabela.tree.bind("<Double-1>", lambda e: self._editar())

    def _carregar(self):
        self.tabela.limpar()
        for h in op.listar_historicos():
            self.tabela.inserir([h["id"], h["codigo"], h["descricao"],
                                  h["criado_em"][:16] if h["criado_em"] else ""])

    def _limpar(self):
        self._id_editando = None
        self.campo_codigo.limpar(); self.campo_descricao.limpar()
        self.lbl_msg.config(text="")

    def _novo(self): self._limpar(); self.campo_codigo.entry.focus()

    def _editar(self):
        vals = self.tabela.selecionado()
        if not vals: messagebox.showwarning("Atenção", "Selecione um registro."); return
        self._id_editando = int(vals[0])
        self.campo_codigo.set(vals[1]); self.campo_descricao.set(vals[2])

    def _salvar(self):
        codigo = self.campo_codigo.get().strip()
        desc   = self.campo_descricao.get().strip()
        if not codigo or not desc: self._msg("⚠ Preencha código e descrição.", CORES["amarelo"]); return
        try:
            if self._id_editando:
                op.atualizar_historico(self._id_editando, codigo, desc)
                self._msg("✓ Atualizado!", CORES["verde"])
            else:
                op.criar_historico(codigo, desc)
                self._msg("✓ Cadastrado!", CORES["verde"])
            self._limpar(); self._carregar()
        except Exception as e: self._msg(f"✗ Erro: {e}", CORES["vermelho"])

    def _excluir(self):
        vals = self.tabela.selecionado()
        if not vals: messagebox.showwarning("Atenção", "Selecione um registro."); return
        if messagebox.askyesno("Confirmar", f"Excluir histórico {vals[1]}? As regras vinculadas serão removidas."):
            op.excluir_historico(int(vals[0]))
            self._msg("✓ Excluído.", CORES["verde"]); self._limpar(); self._carregar()

    def _exportar(self): _exportar_dados(self, "Históricos", op.dados_exportacao_historicos)
    def _msg(self, t, c): self.lbl_msg.config(text=t, fg=c)


# ══════════════════════════════════════════════════════════════════
#  FRAME CÓDIGOS CONCILIAÇÃO
# ══════════════════════════════════════════════════════════════════

class FrameCodigos(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=CORES["bg_principal"])
        self._id_editando = None
        self._construir()
        self._carregar()

    def _construir(self):
        pad = tk.Frame(self, bg=CORES["bg_principal"])
        pad.pack(fill="both", expand=True, padx=30, pady=25)

        header = tk.Frame(pad, bg=CORES["bg_principal"])
        header.pack(fill="x", pady=(0, 15))
        TituloFrame(header, "🔢 Códigos de Conciliação",
                    "Gerencie os códigos financeiros de lançamento").pack(side="left", anchor="w")
        br = tk.Frame(header, bg=CORES["bg_principal"])
        br.pack(side="right")
        BotaoAcao(br, "📤 Exportar", self._exportar, "roxo").pack(side="left", padx=(0, 8))
        BotaoAcao(br, "+ Novo",      self._novo,     "verde").pack(side="left")

        form = tk.LabelFrame(pad, text=" Cadastro/Edição ",
                             font=("Segoe UI", 10, "bold"),
                             bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                             bd=1, relief="groove", padx=16, pady=12)
        form.pack(fill="x", pady=(0, 12))

        row = tk.Frame(form, bg=CORES["bg_card"])
        row.pack(fill="x")
        tk.Label(row, text="Código:",    font=("Segoe UI", 10, "bold"), bg=CORES["bg_card"]).pack(side="left")
        self.campo_codigo = CampoTexto(row, "Ex: 492", 100)
        self.campo_codigo.pack(side="left", padx=(4, 20))
        tk.Label(row, text="Descrição:", font=("Segoe UI", 10, "bold"), bg=CORES["bg_card"]).pack(side="left")
        self.campo_descricao = CampoTexto(row, "Ex: Lançamento financeiro padrão", 400)
        self.campo_descricao.pack(side="left", padx=4, fill="x", expand=True)

        btns = tk.Frame(form, bg=CORES["bg_card"])
        btns.pack(fill="x", pady=(10, 0))
        BotaoAcao(btns, "💾 Salvar",             self._salvar,  "azul"   ).pack(side="left", padx=(0, 8))
        BotaoAcao(btns, "✏️ Editar Selecionado", self._editar,  "cinza"  ).pack(side="left", padx=(0, 8))
        BotaoAcao(btns, "🗑️ Excluir",            self._excluir, "vermelho").pack(side="left")
        BotaoAcao(btns, "✖ Limpar",              self._limpar,  "cinza"  ).pack(side="right")

        self.lbl_msg = tk.Label(pad, text="", font=("Segoe UI", 10), bg=CORES["bg_principal"])
        self.lbl_msg.pack(anchor="w", pady=(0, 6))

        self.tabela = TabelaBase(pad, ["ID", "Código", "Descrição", "Criado em"],
                                  [50, 80, 440, 160])
        self.tabela.pack(fill="both", expand=True)
        self.tabela.tree.bind("<Double-1>", lambda e: self._editar())

    def _carregar(self):
        self.tabela.limpar()
        for c in op.listar_codigos_conciliacao():
            self.tabela.inserir([c["id"], c["codigo"], c["descricao"],
                                  c["criado_em"][:16] if c["criado_em"] else ""])

    def _limpar(self):
        self._id_editando = None
        self.campo_codigo.limpar(); self.campo_descricao.limpar()
        self.lbl_msg.config(text="")

    def _novo(self): self._limpar(); self.campo_codigo.entry.focus()

    def _editar(self):
        vals = self.tabela.selecionado()
        if not vals: messagebox.showwarning("Atenção", "Selecione um registro."); return
        self._id_editando = int(vals[0])
        self.campo_codigo.set(vals[1]); self.campo_descricao.set(vals[2])

    def _salvar(self):
        codigo = self.campo_codigo.get().strip()
        desc   = self.campo_descricao.get().strip()
        if not codigo or not desc: self._msg("⚠ Preencha código e descrição.", CORES["amarelo"]); return
        try:
            if self._id_editando:
                op.atualizar_codigo_conciliacao(self._id_editando, codigo, desc)
                self._msg("✓ Atualizado!", CORES["verde"])
            else:
                op.criar_codigo_conciliacao(codigo, desc)
                self._msg("✓ Cadastrado!", CORES["verde"])
            self._limpar(); self._carregar()
        except Exception as e: self._msg(f"✗ Erro: {e}", CORES["vermelho"])

    def _excluir(self):
        vals = self.tabela.selecionado()
        if not vals: messagebox.showwarning("Atenção", "Selecione um registro."); return
        if messagebox.askyesno("Confirmar", f"Excluir código {vals[1]}? As regras vinculadas serão removidas."):
            op.excluir_codigo_conciliacao(int(vals[0]))
            self._msg("✓ Excluído.", CORES["verde"]); self._limpar(); self._carregar()

    def _exportar(self): _exportar_dados(self, "Códigos de Conciliação", op.dados_exportacao_codigos)
    def _msg(self, t, c): self.lbl_msg.config(text=t, fg=c)


# ══════════════════════════════════════════════════════════════════
#  FRAME EMPRESAS
# ══════════════════════════════════════════════════════════════════

class FrameEmpresas(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=CORES["bg_principal"])
        self._id_editando = None
        self._construir()
        self._carregar()

    def _construir(self):
        pad = tk.Frame(self, bg=CORES["bg_principal"])
        pad.pack(fill="both", expand=True, padx=30, pady=25)

        header = tk.Frame(pad, bg=CORES["bg_principal"])
        header.pack(fill="x", pady=(0, 15))
        TituloFrame(header, "🏢 Empresas",
                    "Gerencie as empresas (CNPJ único obrigatório)").pack(side="left")
        br = tk.Frame(header, bg=CORES["bg_principal"])
        br.pack(side="right")
        BotaoAcao(br, "📤 Exportar",    self._exportar, "roxo" ).pack(side="left", padx=(0, 8))
        BotaoAcao(br, "+ Nova Empresa", self._nova,     "verde").pack(side="left")

        form = tk.LabelFrame(pad, text=" Cadastro/Edição ",
                             font=("Segoe UI", 10, "bold"),
                             bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                             bd=1, relief="groove", padx=16, pady=12)
        form.pack(fill="x", pady=(0, 12))

        r1 = tk.Frame(form, bg=CORES["bg_card"])
        r1.pack(fill="x", pady=(0, 8))
        tk.Label(r1, text="Razão Social:", font=("Segoe UI", 10, "bold"),
                 bg=CORES["bg_card"], width=12, anchor="w").pack(side="left")
        self.campo_razao = CampoTexto(r1, "Nome completo da empresa", 500)
        self.campo_razao.pack(side="left", padx=4, fill="x", expand=True)

        r2 = tk.Frame(form, bg=CORES["bg_card"])
        r2.pack(fill="x", pady=(0, 8))
        tk.Label(r2, text="CNPJ:", font=("Segoe UI", 10, "bold"),
                 bg=CORES["bg_card"], width=12, anchor="w").pack(side="left")
        self.campo_cnpj = CampoTexto(r2, "XX.XXX.XXX/XXXX-XX", 200)
        self.campo_cnpj.pack(side="left", padx=4)
        tk.Label(r2, text="Grupo:", font=("Segoe UI", 10, "bold"),
                 bg=CORES["bg_card"]).pack(side="left", padx=(20, 4))
        self.campo_grupo = CampoTexto(r2, "Grupo A (opcional)", 200)
        self.campo_grupo.pack(side="left", padx=4)

        btns = tk.Frame(form, bg=CORES["bg_card"])
        btns.pack(fill="x", pady=(10, 0))
        BotaoAcao(btns, "💾 Salvar",             self._salvar,  "azul"   ).pack(side="left", padx=(0, 8))
        BotaoAcao(btns, "✏️ Editar Selecionado", self._editar,  "cinza"  ).pack(side="left", padx=(0, 8))
        BotaoAcao(btns, "🗑️ Excluir",            self._excluir, "vermelho").pack(side="left")
        BotaoAcao(btns, "✖ Limpar",              self._limpar,  "cinza"  ).pack(side="right")

        self.lbl_msg = tk.Label(pad, text="", font=("Segoe UI", 10), bg=CORES["bg_principal"])
        self.lbl_msg.pack(anchor="w", pady=(0, 6))

        self.tabela = TabelaBase(pad,
                                  ["ID", "Razão Social", "CNPJ", "Grupo", "Criado em"],
                                  [40, 290, 165, 130, 140])
        self.tabela.pack(fill="both", expand=True)
        self.tabela.tree.bind("<Double-1>", lambda e: self._editar())

    def _carregar(self):
        self.tabela.limpar()
        for e in op.listar_empresas():
            self.tabela.inserir([e["id"], e["razao_social"],
                                  op.cnpj_formatado(e["cnpj"]),
                                  e["grupo"] or "",
                                  e["criado_em"][:10] if e["criado_em"] else ""])

    def _limpar(self):
        self._id_editando = None
        self.campo_razao.limpar(); self.campo_cnpj.limpar(); self.campo_grupo.limpar()
        self.lbl_msg.config(text="")

    def _nova(self): self._limpar(); self.campo_razao.entry.focus()

    def _editar(self):
        vals = self.tabela.selecionado()
        if not vals: messagebox.showwarning("Atenção", "Selecione uma empresa."); return
        self._id_editando = int(vals[0])
        self.campo_razao.set(vals[1]); self.campo_cnpj.set(vals[2]); self.campo_grupo.set(vals[3])

    def _salvar(self):
        razao = self.campo_razao.get().strip()
        cnpj  = self.campo_cnpj.get().strip()
        grupo = self.campo_grupo.get().strip()
        if not razao or not cnpj: self._msg("⚠ Razão Social e CNPJ são obrigatórios.", CORES["amarelo"]); return
        try:
            if self._id_editando:
                op.atualizar_empresa(self._id_editando, razao, cnpj, grupo or None)
                self._msg("✓ Atualizada!", CORES["verde"])
            else:
                op.criar_empresa(razao, cnpj, grupo or None)
                self._msg("✓ Cadastrada!", CORES["verde"])
            self._limpar(); self._carregar()
        except Exception as e: self._msg(f"✗ Erro: {e}", CORES["vermelho"])

    def _excluir(self):
        vals = self.tabela.selecionado()
        if not vals: messagebox.showwarning("Atenção", "Selecione uma empresa."); return
        if messagebox.askyesno("Confirmar", f"Desativar empresa {vals[1]}?"):
            op.excluir_empresa(int(vals[0]))
            self._msg("✓ Desativada.", CORES["verde"]); self._limpar(); self._carregar()

    def _exportar(self): _exportar_dados(self, "Empresas", op.dados_exportacao_empresas)
    def _msg(self, t, c): self.lbl_msg.config(text=t, fg=c)


# ══════════════════════════════════════════════════════════════════
#  FRAME REGRAS
# ══════════════════════════════════════════════════════════════════

class FrameRegras(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=CORES["bg_principal"])
        self._id_editando = None
        self._construir()
        self._carregar_combos()
        self._carregar_tabela()

    def _construir(self):
        pad = tk.Frame(self, bg=CORES["bg_principal"])
        pad.pack(fill="both", expand=True, padx=30, pady=25)
        self._pad = pad

        header = tk.Frame(pad, bg=CORES["bg_principal"])
        header.pack(fill="x", pady=(0, 15))
        TituloFrame(header, "🔗 Regras de Conciliação",
                    "Vincule empresas, históricos e códigos").pack(side="left")
        br = tk.Frame(header, bg=CORES["bg_principal"])
        br.pack(side="right")
        BotaoAcao(br, "📤 Exportar",  self._exportar, "roxo" ).pack(side="left", padx=(0, 8))
        BotaoAcao(br, "+ Nova Regra", self._nova,     "verde").pack(side="left")

        # ── Formulário ────────────────────────────────────────────
        self._form = tk.LabelFrame(pad, text=" ✏️ Nova Regra ",
                             font=("Segoe UI", 10, "bold"),
                             bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                             bd=1, relief="groove", padx=16, pady=12)
        self._form.pack(fill="x", pady=(0, 12))

        r1 = tk.Frame(self._form, bg=CORES["bg_card"])
        r1.pack(fill="x", pady=(0, 8))
        tk.Label(r1, text="Empresa:", font=("Segoe UI", 10, "bold"),
                 bg=CORES["bg_card"], width=14, anchor="w").pack(side="left")
        self.combo_empresa = ttk.Combobox(r1, state="readonly",
                                           font=("Segoe UI", 10), width=44)
        self.combo_empresa.pack(side="left", padx=4)

        r2 = tk.Frame(self._form, bg=CORES["bg_card"])
        r2.pack(fill="x", pady=(0, 8))
        tk.Label(r2, text="Histórico:", font=("Segoe UI", 10, "bold"),
                 bg=CORES["bg_card"], width=14, anchor="w").pack(side="left")
        self.combo_historico = ttk.Combobox(r2, state="readonly",
                                             font=("Segoe UI", 10), width=44)
        self.combo_historico.pack(side="left", padx=4)
        tk.Label(r2, text="Tipo:", font=("Segoe UI", 10, "bold"),
                 bg=CORES["bg_card"]).pack(side="left", padx=(20, 4))
        self.combo_tipo = ttk.Combobox(r2, state="readonly", font=("Segoe UI", 10),
                                        width=12, values=["debito", "credito", "ambos"])
        self.combo_tipo.set("ambos")
        self.combo_tipo.pack(side="left", padx=4)

        r3 = tk.Frame(self._form, bg=CORES["bg_card"])
        r3.pack(fill="x", pady=(0, 8))
        tk.Label(r3, text="Cód. Conciliação:", font=("Segoe UI", 10, "bold"),
                 bg=CORES["bg_card"], width=14, anchor="w").pack(side="left")
        self.combo_codigo = ttk.Combobox(r3, state="readonly",
                                          font=("Segoe UI", 10), width=44)
        self.combo_codigo.pack(side="left", padx=4)

        r4 = tk.Frame(self._form, bg=CORES["bg_card"])
        r4.pack(fill="x", pady=(0, 8))
        tk.Label(r4, text="Observação:", font=("Segoe UI", 10, "bold"),
                 bg=CORES["bg_card"], width=14, anchor="w").pack(side="left")
        self.campo_obs = CampoTexto(r4, "Observação opcional...", 600)
        self.campo_obs.pack(side="left", padx=4, fill="x", expand=True)

        btns = tk.Frame(self._form, bg=CORES["bg_card"])
        btns.pack(fill="x", pady=(10, 0))
        BotaoAcao(btns, "💾 Salvar Regra",       self._salvar,  "azul"   ).pack(side="left", padx=(0, 8))
        BotaoAcao(btns, "✏️ Editar Selecionada", self._editar,  "cinza"  ).pack(side="left", padx=(0, 8))
        BotaoAcao(btns, "🗑️ Excluir",            self._excluir, "vermelho").pack(side="left")
        BotaoAcao(btns, "✖ Limpar",              self._limpar,  "cinza"  ).pack(side="right")

        self.lbl_msg = tk.Label(pad, text="", font=("Segoe UI", 10),
                                 bg=CORES["bg_principal"])
        self.lbl_msg.pack(anchor="w", pady=(0, 6))

        colunas  = ["ID", "Empresa", "CNPJ", "Histórico", "Desc. Histórico",
                    "Cód. Concil.", "Desc. Concil.", "Tipo", "Observação"]
        larguras = [40, 200, 140, 80, 200, 80, 200, 80, 200]
        self.tabela = TabelaBase(pad, colunas, larguras)
        self.tabela.pack(fill="both", expand=True)
        self.tabela.tree.bind("<Double-1>", lambda e: self._editar())

    def _carregar_combos(self):
        self._empresas   = {f"{e['razao_social']} ({op.cnpj_formatado(e['cnpj'])})": e["id"]
                            for e in op.listar_empresas()}
        self._historicos = {f"{h['codigo']} — {h['descricao']}": h["id"]
                            for h in op.listar_historicos()}
        self._codigos    = {f"{c['codigo']} — {c['descricao']}": c["id"]
                            for c in op.listar_codigos_conciliacao()}
        self.combo_empresa["values"]   = list(self._empresas.keys())
        self.combo_historico["values"] = list(self._historicos.keys())
        self.combo_codigo["values"]    = list(self._codigos.keys())

    def _carregar_tabela(self):
        self.tabela.limpar()
        tipo_map = {"debito": "Débito", "credito": "Crédito", "ambos": "Ambos"}
        for r in op.listar_regras():
            self.tabela.inserir([
                r["id"], r["razao_social"], op.cnpj_formatado(r["cnpj"]),
                r["hist_codigo"], r["hist_descricao"],
                r["conc_codigo"], r["conc_descricao"],
                tipo_map.get(r["tipo"], r["tipo"]),
                r["observacao"] or ""
            ])

    def _limpar_combos(self):
        """Limpa combos de forma robusta — funciona em todas as versões do Tkinter."""
        for combo in (self.combo_empresa, self.combo_historico, self.combo_codigo):
            combo.set("")
            combo.selection_clear()
        self.combo_tipo.set("ambos")

    def _limpar(self):
        self._id_editando = None
        self._limpar_combos()
        self.campo_obs.limpar()
        self.lbl_msg.config(text="")
        # Restaurar título e borda do formulário para modo "nova"
        self._form.config(
            text=" ✏️ Nova Regra ",
            highlightbackground=CORES["borda"]
        )
        # Deselecionar linha da tabela
        self.tabela.tree.selection_remove(self.tabela.tree.selection())

    def _nova(self):
        """Prepara formulário para uma nova regra com feedback visual claro."""
        self._limpar()
        self._carregar_combos()
        # Destaque visual no formulário
        self._form.config(
            text=" ✏️ Nova Regra — preencha os campos abaixo ",
            fg=CORES["verde"]
        )
        self.lbl_msg.config(
            text="📝 Formulário pronto. Selecione empresa, histórico e código.",
            fg=CORES["azul_primario"]
        )
        # Focar no primeiro combo
        self.combo_empresa.focus_set()

    def _editar(self):
        vals = self.tabela.selecionado()
        if not vals:
            messagebox.showwarning("Atenção", "Selecione uma regra para editar.")
            return
        regra = op.buscar_regra_por_id(int(vals[0]))
        if not regra:
            return
        self._id_editando = regra["id"]

        # Atualizar combos com os dados da regra
        self._carregar_combos()
        for k, v in self._empresas.items():
            if v == regra["empresa_id"]:
                self.combo_empresa.set(k)
                break
        for k, v in self._historicos.items():
            if v == regra["historico_id"]:
                self.combo_historico.set(k)
                break
        for k, v in self._codigos.items():
            if v == regra["codigo_conciliacao_id"]:
                self.combo_codigo.set(k)
                break
        self.combo_tipo.set(regra["tipo"])
        self.campo_obs.set(regra["observacao"] or "")

        # Feedback visual modo edição
        self._form.config(
            text=f" ✏️ Editando Regra ID {regra['id']} ",
            fg=CORES["amarelo"]
        )
        self.lbl_msg.config(
            text=f"✏️ Editando regra #{regra['id']}. Altere os campos e clique em Salvar.",
            fg=CORES["amarelo"]
        )

    def _salvar(self):
        ek   = self.combo_empresa.get()
        hk   = self.combo_historico.get()
        ck   = self.combo_codigo.get()
        tipo = self.combo_tipo.get()
        if not ek or not hk or not ck:
            self._msg("⚠ Selecione empresa, histórico e código de conciliação.",
                      CORES["amarelo"])
            return
        obs = self.campo_obs.get().strip() or None
        try:
            if self._id_editando:
                op.atualizar_regra(self._id_editando,
                    self._empresas[ek], self._historicos[hk],
                    self._codigos[ck], tipo, obs)
                self._msg("✓ Regra atualizada com sucesso!", CORES["verde"])
            else:
                op.criar_regra(self._empresas[ek], self._historicos[hk],
                               self._codigos[ck], tipo, obs)
                self._msg("✓ Regra cadastrada com sucesso!", CORES["verde"])
            self._limpar()
            self._carregar_tabela()
        except Exception as e:
            self._msg(f"✗ Erro: {e}", CORES["vermelho"])

    def _excluir(self):
        vals = self.tabela.selecionado()
        if not vals:
            messagebox.showwarning("Atenção", "Selecione uma regra para excluir.")
            return
        if messagebox.askyesno("Confirmar", "Excluir esta regra de conciliação?"):
            op.excluir_regra(int(vals[0]))
            self._msg("✓ Regra excluída.", CORES["verde"])
            self._limpar()
            self._carregar_tabela()

    def _exportar(self):
        _exportar_dados(self, "Regras de Conciliação", op.dados_exportacao_regras)

    def _msg(self, t, c):
        self.lbl_msg.config(text=t, fg=c)


# ══════════════════════════════════════════════════════════════════
#  FRAME IMPORTAÇÃO
# ══════════════════════════════════════════════════════════════════

class FrameImportacao(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=CORES["bg_principal"])
        self._construir()

    def _construir(self):
        pad = tk.Frame(self, bg=CORES["bg_principal"])
        pad.pack(fill="both", expand=True, padx=30, pady=25)

        TituloFrame(pad, "📥 Importar Regras via Planilha",
                    "Importe regras de conciliação a partir de uma planilha Excel (.xlsx)"
                    ).pack(anchor="w", pady=(0, 20))

        # ── Passo 1: Modelo ──────────────────────────────────────
        mod = tk.LabelFrame(pad, text=" 📋 Passo 1 — Baixar o Modelo ",
                             font=("Segoe UI", 10, "bold"),
                             bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                             bd=1, relief="groove", padx=16, pady=14)
        mod.pack(fill="x", pady=(0, 14))

        tk.Label(mod,
                 text="Baixe o modelo, preencha a partir da linha 3 e depois importe.",
                 font=("Segoe UI", 10), bg=CORES["bg_card"],
                 fg=CORES["texto_secundario"]).pack(anchor="w", pady=(0, 10))

        grid = tk.Frame(mod, bg=CORES["bg_card"])
        grid.pack(anchor="w", pady=(0, 10))
        cols_info = [
            ("razao_social",   "obrigatório", "Razão Social da empresa"),
            ("cnpj",           "obrigatório", "CNPJ (formatado ou só números)"),
            ("grupo",          "opcional",    "Grupo da empresa"),
            ("hist_codigo",    "obrigatório", "Código do histórico (ex: 59)"),
            ("hist_descricao", "obrigatório", "Descrição do histórico"),
            ("conc_codigo",    "obrigatório", "Código de conciliação (ex: 492)"),
            ("conc_descricao", "obrigatório", "Descrição do código de conciliação"),
            ("tipo",           "obrigatório", "debito / credito / ambos"),
            ("observacao",     "opcional",    "Observação livre"),
        ]
        for i, (col, obrig, desc) in enumerate(cols_info):
            cor_tag = CORES["verde"] if obrig == "obrigatório" else CORES["texto_secundario"]
            tk.Label(grid, text=f"  {col}", font=("Segoe UI", 9, "bold"),
                     bg=CORES["bg_card"], fg=CORES["azul_primario"],
                     width=18, anchor="w").grid(row=i, column=0, sticky="w")
            tk.Label(grid, text=f"[{obrig}]", font=("Segoe UI", 8, "italic"),
                     bg=CORES["bg_card"], fg=cor_tag, width=12, anchor="w").grid(row=i, column=1, sticky="w")
            tk.Label(grid, text=desc, font=("Segoe UI", 9),
                     bg=CORES["bg_card"], fg=CORES["texto_escuro"], anchor="w"
                     ).grid(row=i, column=2, sticky="w", padx=(8, 0))

        BotaoAcao(mod, "⬇ Baixar Modelo Excel", self._baixar_modelo, "azul").pack(anchor="w")

        # ── Passo 2: Importar ────────────────────────────────────
        imp = tk.LabelFrame(pad, text=" 📥 Passo 2 — Importar Arquivo ",
                             font=("Segoe UI", 10, "bold"),
                             bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                             bd=1, relief="groove", padx=16, pady=14)
        imp.pack(fill="x", pady=(0, 14))

        arq = tk.Frame(imp, bg=CORES["bg_card"])
        arq.pack(fill="x", pady=(0, 10))
        tk.Label(arq, text="Arquivo:", font=("Segoe UI", 10, "bold"),
                 bg=CORES["bg_card"]).pack(side="left")
        self.campo_arquivo = CampoTexto(arq, "Clique em 'Selecionar' para escolher o arquivo", 600)
        self.campo_arquivo.pack(side="left", padx=8, fill="x", expand=True)
        BotaoAcao(arq, "📂 Selecionar", self._selecionar, "cinza").pack(side="left")

        BotaoAcao(imp, "🚀 Iniciar Importação", self._importar, "verde").pack(anchor="w")

        # ── Resultado ───────────────────────────────────────────
        self.lbl_resumo = tk.Label(pad, text="", font=("Segoe UI", 11, "bold"),
                                    bg=CORES["bg_principal"])
        self.lbl_resumo.pack(anchor="w", pady=(0, 6))

        res = tk.LabelFrame(pad, text=" 📋 Resultado da Importação ",
                             font=("Segoe UI", 10, "bold"),
                             bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                             bd=1, relief="groove")
        res.pack(fill="both", expand=True)
        self.tabela_result = TabelaBase(
            res,
            ["Linha", "Status", "Empresa", "Histórico", "Cód. Concil.", "Mensagem"],
            [55, 80, 220, 90, 100, 360]
        )
        self.tabela_result.pack(fill="both", expand=True, padx=10, pady=10)

    def _baixar_modelo(self):
        from logic.importacao import gerar_modelo_excel
        caminho = filedialog.asksaveasfilename(
            parent=self, initialfile="modelo_importacao_regras.xlsx",
            defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")],
            title="Salvar modelo"
        )
        if not caminho: return
        try:
            gerar_modelo_excel(caminho)
            messagebox.showinfo("Modelo Gerado",
                f"✓ Modelo salvo!\n\n{caminho}\n\n"
                "• Preencha a partir da linha 3 (linha 2 é exemplo)\n"
                "• Não altere os cabeçalhos da linha 1")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao gerar modelo:\n{e}")

    def _selecionar(self):
        caminho = filedialog.askopenfilename(
            parent=self,
            filetypes=[("Excel", "*.xlsx *.xls"), ("Todos", "*.*")],
            title="Selecionar planilha"
        )
        if caminho: self.campo_arquivo.set(caminho)

    def _importar(self):
        from logic.importacao import importar_planilha
        caminho = self.campo_arquivo.get().strip()
        hint = "Clique em 'Selecionar' para escolher o arquivo"
        if not caminho or caminho == hint:
            messagebox.showwarning("Atenção", "Selecione um arquivo primeiro."); return
        if not os.path.exists(caminho):
            messagebox.showerror("Erro", "Arquivo não encontrado."); return

        self.lbl_resumo.config(text="⏳ Importando...", fg=CORES["amarelo"])
        self.tabela_result.limpar()
        self.update_idletasks()

        try:
            resultado = importar_planilha(caminho)
        except Exception as e:
            self.lbl_resumo.config(text=f"✗ Erro crítico: {e}", fg=CORES["vermelho"]); return

        for det in resultado["detalhes"]:
            tag = {"OK": "ok", "ERRO": "erro", "IGNORADO": "ign"}.get(det["status"])
            self.tabela_result.inserir([
                det["linha"], det["status"],
                det.get("empresa", ""), det.get("historico", ""),
                det.get("codigo", ""), det.get("msg", "")
            ], tag=tag)

        t = resultado["total"]; i = resultado["importados"]
        e = resultado["erros"]; g = resultado["ignorados"]
        self.lbl_resumo.config(
            text=f"✓ Concluído!   Total: {t}   ✅ Importados: {i}   ⚠ Ignorados: {g}   ✗ Erros: {e}",
            fg=CORES["verde"] if e == 0 else CORES["amarelo"]
        )


# ══════════════════════════════════════════════════════════════════
#  FRAME RELATÓRIOS
# ══════════════════════════════════════════════════════════════════

class FrameRelatorios(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=CORES["bg_principal"])
        self._construir_scroll()

    def _construir_scroll(self):
        canvas = tk.Canvas(self, bg=CORES["bg_principal"], highlightthickness=0)
        sb = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        self.pad = tk.Frame(canvas, bg=CORES["bg_principal"])
        wid = canvas.create_window((0, 0), window=self.pad, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(wid, width=e.width))
        self.pad.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        self._construir_conteudo()

    def _construir_conteudo(self):
        pad = self.pad
        for w in pad.winfo_children(): w.destroy()

        # ── Cabeçalho ─────────────────────────────────────────────
        header = tk.Frame(pad, bg=CORES["bg_principal"])
        header.pack(fill="x", padx=30, pady=(25, 0))
        TituloFrame(header, "📊 Relatórios e Estatísticas",
                    "Visão geral do sistema, exportações e logs de uso").pack(side="left", anchor="w")

        # ── Barra de exportações ───────────────────────────────────
        exp_frame = tk.LabelFrame(pad, text=" 📤 Exportar Dados ",
                                   font=("Segoe UI", 10, "bold"),
                                   bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                                   bd=1, relief="groove", padx=16, pady=12)
        exp_frame.pack(fill="x", padx=30, pady=(16, 0))

        tk.Label(exp_frame, text="Escolha o conjunto de dados para exportar em Excel ou PDF:",
                 font=("Segoe UI", 10), bg=CORES["bg_card"],
                 fg=CORES["texto_secundario"]).pack(anchor="w", pady=(0, 8))

        btn_exp = tk.Frame(exp_frame, bg=CORES["bg_card"])
        btn_exp.pack(anchor="w")
        exportar_menu = [
            ("📤 Regras",      lambda: _exportar_dados(pad, "Regras de Conciliação",  op.dados_exportacao_regras)),
            ("📤 Históricos",  lambda: _exportar_dados(pad, "Históricos",              op.dados_exportacao_historicos)),
            ("📤 Cód. Conc.",  lambda: _exportar_dados(pad, "Códigos de Conciliação",  op.dados_exportacao_codigos)),
            ("📤 Empresas",    lambda: _exportar_dados(pad, "Empresas",                op.dados_exportacao_empresas)),
            ("📤 Log Buscas",  lambda: _exportar_dados(pad, "Log de Buscas",           op.dados_exportacao_buscas)),
        ]
        for txt, cmd in exportar_menu:
            BotaoAcao(btn_exp, txt, cmd, "roxo").pack(side="left", padx=(0, 8))

        # ── Ações de gestão ───────────────────────────────────────
        gest_frame = tk.Frame(pad, bg=CORES["bg_principal"])
        gest_frame.pack(fill="x", padx=30, pady=(12, 0))
        BotaoAcao(gest_frame, "🔄 Atualizar Dados",
                  self._construir_conteudo, "azul").pack(side="right", padx=(8, 0))
        BotaoAcao(gest_frame, "🗑 Limpar Log de Buscas",
                  self._limpar_logs, "vermelho").pack(side="right")

        ttk.Separator(pad, orient="horizontal").pack(fill="x", padx=30, pady=(12, 0))

        # ── Cards de estatísticas ──────────────────────────────────
        stats = op.estatisticas_gerais()
        cards = tk.Frame(pad, bg=CORES["bg_principal"])
        cards.pack(fill="x", padx=30, pady=(16, 0))
        for icon, label, valor, cor in [
            ("📋", "Históricos\nCadastrados",        stats["historicos"], CORES["azul_primario"]),
            ("🔢", "Cód. Conciliação\nCadastrados",  stats["codigos"],    CORES["roxo"]),
            ("🏢", "Empresas\nAtivas",               stats["empresas"],   CORES["verde"]),
            ("🔗", "Regras\nVinculadas",             stats["regras"],     CORES["amarelo"]),
            ("🔍", "Buscas\nRealizadas",             stats["buscas"],     CORES["texto_secundario"]),
        ]:
            card = tk.Frame(cards, bg=CORES["bg_card"],
                            highlightbackground=CORES["borda"],
                            highlightthickness=1, padx=24, pady=16)
            card.pack(side="left", padx=(0, 16), ipadx=4)
            tk.Label(card, text=icon,       font=("Segoe UI", 22), bg=CORES["bg_card"]).pack()
            tk.Label(card, text=str(valor), font=("Segoe UI", 26, "bold"),
                     bg=CORES["bg_card"], fg=cor).pack()
            tk.Label(card, text=label,      font=("Segoe UI", 9),
                     bg=CORES["bg_card"], fg=CORES["texto_secundario"], justify="center").pack()

        # ── Regras por empresa ─────────────────────────────────────
        sec_emp = tk.LabelFrame(pad, text=" 🏢 Regras por Empresa ",
                                 font=("Segoe UI", 11, "bold"),
                                 bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                                 bd=1, relief="groove", padx=16, pady=12)
        sec_emp.pack(fill="x", padx=30, pady=(20, 0))

        tab_emp = TabelaBase(sec_emp,
                              ["Empresa", "CNPJ", "Grupo", "Qtd. Regras"],
                              [300, 160, 130, 100])
        tab_emp.pack(fill="x")

        with op.get_connection() as conn:
            dados_emp = conn.execute("""
                SELECT e.razao_social, e.cnpj, e.grupo, COUNT(r.id) as qtd
                FROM empresas e
                LEFT JOIN regras_conciliacao r ON r.empresa_id = e.id
                WHERE e.ativo = 1
                GROUP BY e.id ORDER BY qtd DESC
            """).fetchall()
        for d in dados_emp:
            tab_emp.inserir([d[0], op.cnpj_formatado(d[1]), d[2] or "—", d[3]])

        # ── Top buscas ─────────────────────────────────────────────
        sec_bus = tk.LabelFrame(pad, text=" 🏆 Termos Mais Buscados ",
                                 font=("Segoe UI", 11, "bold"),
                                 bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                                 bd=1, relief="groove", padx=16, pady=12)
        sec_bus.pack(fill="x", padx=30, pady=(16, 30))

        tab_top = TabelaBase(sec_bus,
                              ["Termo", "Vezes Buscado", "Total de Resultados"],
                              [320, 160, 200])
        tab_top.pack(fill="both")

        termos = op.top_termos_buscados(20)
        if termos:
            for row in termos:
                tab_top.inserir([row["termo"], row["vezes"], row["total_resultados"]])
        else:
            tab_top.inserir(["(nenhuma busca registrada ainda)", "—", "—"])

    def _limpar_logs(self):
        qtd = op.estatisticas_gerais()["buscas"]
        if qtd == 0:
            messagebox.showinfo("Aviso", "Não há logs para limpar."); return
        if messagebox.askyesno(
            "Confirmar Limpeza",
            f"Apagar {qtd} registro(s) de log de busca?\n\n"
            "Os dados do sistema (empresas, regras etc.) NÃO serão afetados.\n\n"
            "Deseja continuar?"
        ):
            op.limpar_logs_busca()
            messagebox.showinfo("Concluído", "✓ Log de buscas limpo com sucesso!")
            self._construir_conteudo()


# ══════════════════════════════════════════════════════════════════
#  FRAME BACKUP
# ══════════════════════════════════════════════════════════════════

class FrameBackup(tk.Frame):
    """Tela completa de gerenciamento de backup."""

    def __init__(self, parent):
        super().__init__(parent, bg=CORES["bg_principal"])
        self._construir_scroll()

    # ── Layout base com scroll ─────────────────────────────────────
    def _construir_scroll(self):
        canvas = tk.Canvas(self, bg=CORES["bg_principal"], highlightthickness=0)
        sb = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        self.pad = tk.Frame(canvas, bg=CORES["bg_principal"])
        wid = canvas.create_window((0, 0), window=self.pad, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(wid, width=e.width))
        self.pad.bind("<Configure>",
                      lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        self._construir_conteudo()

    # ── Conteúdo (reconstruível via Atualizar) ─────────────────────
    def _construir_conteudo(self):
        for w in self.pad.winfo_children():
            w.destroy()
        pad = self.pad

        # ── Cabeçalho ─────────────────────────────────────────────
        header = tk.Frame(pad, bg=CORES["bg_principal"])
        header.pack(fill="x", padx=30, pady=(25, 0))
        TituloFrame(header, "💾 Backup do Banco de Dados",
                    "Configure, execute e restaure backups do sistema"
                    ).pack(side="left", anchor="w")
        BotaoAcao(header, "🔄 Atualizar",
                  self._construir_conteudo, "cinza").pack(side="right")

        # ── Status atual ──────────────────────────────────────────
        cfg = bkp.carregar_config()
        ultimo = cfg.get("ultimo_backup") or "Nunca realizado"
        if ultimo != "Nunca realizado":
            try:
                dt = __import__("datetime").datetime.fromisoformat(ultimo)
                ultimo = dt.strftime("%d/%m/%Y às %H:%M:%S")
            except Exception:
                pass

        status_frame = tk.Frame(pad, bg=CORES["bg_card"],
                                 highlightbackground=CORES["borda"],
                                 highlightthickness=1)
        status_frame.pack(fill="x", padx=30, pady=(16, 0))

        # Cards de status
        cards_status = tk.Frame(status_frame, bg=CORES["bg_card"], padx=20, pady=16)
        cards_status.pack(fill="x")

        lista_backups = bkp.listar_backups()
        proximo       = bkp.agendador.proximo_backup()
        cor_ativo     = CORES["verde"] if cfg.get("ativo") else CORES["vermelho"]
        txt_ativo     = "Ativo ✓" if cfg.get("ativo") else "Desativado ✗"

        for icon, titulo, valor, cor in [
            ("💾", "Backups Salvos",      str(len(lista_backups)),         CORES["azul_primario"]),
            ("✅", "Status Automático",   txt_ativo,                       cor_ativo),
            ("🕐", "Último Backup",        ultimo,                          CORES["texto_escuro"]),
            ("⏰", "Próximo Backup",       proximo,                         CORES["amarelo"]),
            ("📁", "Retenção Máx.",        f"{cfg.get('max_backups',10)} backups", CORES["roxo"]),
        ]:
            card = tk.Frame(cards_status, bg=CORES["bg_card"],
                            highlightbackground=CORES["borda"],
                            highlightthickness=1, padx=16, pady=12)
            card.pack(side="left", padx=(0, 12))
            tk.Label(card, text=icon, font=("Segoe UI", 20),
                     bg=CORES["bg_card"]).pack()
            tk.Label(card, text=valor, font=("Segoe UI", 11, "bold"),
                     bg=CORES["bg_card"], fg=cor, wraplength=130, justify="center").pack()
            tk.Label(card, text=titulo, font=("Segoe UI", 8),
                     bg=CORES["bg_card"], fg=CORES["texto_secundario"]).pack()

        # ── Ações rápidas ─────────────────────────────────────────
        acao_frame = tk.LabelFrame(pad, text=" ⚡ Ações Rápidas ",
                                    font=("Segoe UI", 10, "bold"),
                                    bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                                    bd=1, relief="groove", padx=20, pady=14)
        acao_frame.pack(fill="x", padx=30, pady=(16, 0))

        btns = tk.Frame(acao_frame, bg=CORES["bg_card"])
        btns.pack(anchor="w")
        BotaoAcao(btns, "💾 Fazer Backup Agora",
                  self._backup_manual, "verde").pack(side="left", padx=(0, 10))
        BotaoAcao(btns, "📂 Abrir Pasta de Backups",
                  self._abrir_pasta, "cinza").pack(side="left", padx=(0, 10))
        BotaoAcao(btns, "🔍 Verificar Integridade",
                  self._verificar_selecionado, "azul").pack(side="left", padx=(0, 10))
        BotaoAcao(btns, "♻️ Restaurar Selecionado",
                  self._restaurar_selecionado, "amarelo").pack(side="left", padx=(0, 10))
        BotaoAcao(btns, "🗑 Excluir Selecionado",
                  self._excluir_selecionado, "vermelho").pack(side="left")

        self._lbl_acao = tk.Label(acao_frame, text="", font=("Segoe UI", 10),
                                   bg=CORES["bg_card"])
        self._lbl_acao.pack(anchor="w", pady=(8, 0))

        # ── Lista de backups ──────────────────────────────────────
        lista_frame = tk.LabelFrame(pad, text=" 📋 Backups Disponíveis ",
                                     font=("Segoe UI", 10, "bold"),
                                     bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                                     bd=1, relief="groove", padx=16, pady=12)
        lista_frame.pack(fill="x", padx=30, pady=(16, 0))

        self._tabela_bkp = TabelaBase(
            lista_frame,
            ["Arquivo", "Tipo", "Tamanho (KB)", "Data/Hora", "Caminho Completo"],
            [260, 100, 110, 160, 400]
        )
        self._tabela_bkp.pack(fill="x")
        self._preencher_tabela_backups()

        # ── Histórico de operações ─────────────────────────────────
        hist_frame = tk.LabelFrame(pad, text=" 📜 Histórico de Operações ",
                                    font=("Segoe UI", 10, "bold"),
                                    bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                                    bd=1, relief="groove", padx=16, pady=12)
        hist_frame.pack(fill="x", padx=30, pady=(16, 0))

        self._tabela_hist = TabelaBase(
            hist_frame,
            ["Data/Hora", "Tipo", "Status", "Tamanho (KB)", "Mensagem"],
            [160, 130, 90, 110, 420]
        )
        self._tabela_hist.pack(fill="x")
        self._preencher_historico()

        # ── Configurações ─────────────────────────────────────────
        self._construir_configuracoes(pad)

    def _preencher_tabela_backups(self):
        self._tabela_bkp.limpar()
        for b in bkp.listar_backups():
            tipo_map = {
                "manual":               "Manual",
                "automatico":           "Automático",
                "abertura":             "Abertura",
                "seguranca_pre_restore":"Segurança",
                "restauracao":          "Restauração",
            }
            self._tabela_bkp.inserir([
                b["nome"],
                tipo_map.get(b["tipo"], b["tipo"]),
                b["tamanho_kb"],
                b["data_mod"],
                b["caminho"],
            ])
        if not bkp.listar_backups():
            self._tabela_bkp.inserir(["(nenhum backup encontrado)", "—", "—", "—", "—"])

    def _preencher_historico(self):
        self._tabela_hist.limpar()
        hist = bkp.listar_historico()
        if not hist:
            self._tabela_hist.inserir(["(sem registros)", "—", "—", "—", "—"])
            return
        status_tag = {"ok": "ok", "erro": "erro", "restaurado": "ign"}
        for h in hist[:30]:
            try:
                dt = __import__("datetime").datetime.fromisoformat(h["timestamp"])
                ts = dt.strftime("%d/%m/%Y %H:%M:%S")
            except Exception:
                ts = h.get("timestamp", "")
            tipo_map = {
                "manual":               "Manual",
                "automatico":           "Automático",
                "abertura":             "Abertura",
                "seguranca_pre_restore":"Segurança",
                "restauracao":          "Restauração",
            }
            tag = status_tag.get(h.get("status", ""), None)
            self._tabela_hist.inserir([
                ts,
                tipo_map.get(h.get("tipo", ""), h.get("tipo", "")),
                h.get("status", "").upper(),
                h.get("tamanho_kb", "—"),
                h.get("mensagem", ""),
            ], tag=tag)

    def _construir_configuracoes(self, pad):
        cfg = bkp.carregar_config()

        conf_frame = tk.LabelFrame(pad, text=" ⚙️ Configurações de Backup ",
                                    font=("Segoe UI", 10, "bold"),
                                    bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                                    bd=1, relief="groove", padx=20, pady=16)
        conf_frame.pack(fill="x", padx=30, pady=(16, 30))

        # ── Linha 1: Ativo + Backup ao iniciar ────────────────────
        r1 = tk.Frame(conf_frame, bg=CORES["bg_card"])
        r1.pack(fill="x", pady=(0, 10))

        self._var_ativo = tk.BooleanVar(value=cfg.get("ativo", True))
        tk.Checkbutton(r1, text="Backup automático ativado",
                       variable=self._var_ativo,
                       font=("Segoe UI", 10), bg=CORES["bg_card"],
                       fg=CORES["texto_escuro"], selectcolor=CORES["bg_card"],
                       activebackground=CORES["bg_card"]).pack(side="left", padx=(0, 30))

        self._var_ao_iniciar = tk.BooleanVar(value=cfg.get("backup_ao_iniciar", True))
        tk.Checkbutton(r1, text="Fazer backup ao abrir o sistema",
                       variable=self._var_ao_iniciar,
                       font=("Segoe UI", 10), bg=CORES["bg_card"],
                       fg=CORES["texto_escuro"], selectcolor=CORES["bg_card"],
                       activebackground=CORES["bg_card"]).pack(side="left")

        # ── Linha 2: Intervalo + Retenção ─────────────────────────
        r2 = tk.Frame(conf_frame, bg=CORES["bg_card"])
        r2.pack(fill="x", pady=(0, 10))

        tk.Label(r2, text="Intervalo automático (horas):",
                 font=("Segoe UI", 10, "bold"), bg=CORES["bg_card"]).pack(side="left")
        self._var_intervalo = tk.StringVar(value=str(cfg.get("intervalo_horas", 24)))
        spin_intervalo = tk.Spinbox(
            r2, textvariable=self._var_intervalo,
            from_=1, to=168, width=6,
            font=("Segoe UI", 10), relief="flat",
            bg=CORES["bg_card"],
            highlightbackground=CORES["borda"], highlightthickness=1,
        )
        spin_intervalo.pack(side="left", padx=(6, 30))

        tk.Label(r2, text="Máximo de backups retidos:",
                 font=("Segoe UI", 10, "bold"), bg=CORES["bg_card"]).pack(side="left")
        self._var_max = tk.StringVar(value=str(cfg.get("max_backups", 10)))
        spin_max = tk.Spinbox(
            r2, textvariable=self._var_max,
            from_=1, to=99, width=5,
            font=("Segoe UI", 10), relief="flat",
            bg=CORES["bg_card"],
            highlightbackground=CORES["borda"], highlightthickness=1,
        )
        spin_max.pack(side="left", padx=(6, 0))

        # ── Linha 3: Pasta customizada ────────────────────────────
        r3 = tk.Frame(conf_frame, bg=CORES["bg_card"])
        r3.pack(fill="x", pady=(0, 10))

        tk.Label(r3, text="Pasta de backups:",
                 font=("Segoe UI", 10, "bold"), bg=CORES["bg_card"], width=18,
                 anchor="w").pack(side="left")

        self._var_pasta = tk.StringVar(
            value=cfg.get("pasta_customizada") or
                  str(bkp.BACKUP_DIR) + "  (padrão)"
        )
        lbl_pasta = tk.Label(r3, textvariable=self._var_pasta,
                              font=("Segoe UI", 9), bg=CORES["bg_card"],
                              fg=CORES["texto_secundario"], anchor="w")
        lbl_pasta.pack(side="left", padx=(4, 10), fill="x", expand=True)

        BotaoAcao(r3, "📁 Alterar Pasta", self._alterar_pasta, "cinza").pack(side="left", padx=(0, 6))
        BotaoAcao(r3, "↩ Usar Padrão",   self._usar_pasta_padrao, "cinza").pack(side="left")

        # ── Linha 4: Salvar ───────────────────────────────────────
        r4 = tk.Frame(conf_frame, bg=CORES["bg_card"])
        r4.pack(fill="x", pady=(8, 0))

        self._lbl_cfg_msg = tk.Label(r4, text="", font=("Segoe UI", 10),
                                      bg=CORES["bg_card"])
        self._lbl_cfg_msg.pack(side="left")

        BotaoAcao(r4, "💾 Salvar Configurações",
                  self._salvar_configuracoes, "azul").pack(side="right")

    # ── Handlers ──────────────────────────────────────────────────

    def _backup_manual(self):
        self._lbl_acao.config(text="⏳ Executando backup...", fg=CORES["amarelo"])
        self.update_idletasks()
        resultado = bkp.executar_backup("manual")
        if resultado["ok"]:
            self._lbl_acao.config(
                text=f"✓ {resultado['mensagem']}  ({resultado['tamanho_kb']} KB)",
                fg=CORES["verde"]
            )
        else:
            self._lbl_acao.config(
                text=f"✗ Falha: {resultado['mensagem']}",
                fg=CORES["vermelho"]
            )
        self._preencher_tabela_backups()
        self._preencher_historico()

    def _abrir_pasta(self):
        pasta = str(bkp._pasta_backup())
        try:
            import subprocess, platform
            if platform.system() == "Windows":
                os.startfile(pasta)
            elif platform.system() == "Darwin":
                subprocess.Popen(["open", pasta])
            else:
                subprocess.Popen(["xdg-open", pasta])
        except Exception as e:
            messagebox.showinfo("Pasta de Backups", f"Pasta:\n{pasta}")

    def _obter_caminho_selecionado(self) -> str | None:
        vals = self._tabela_bkp.selecionado()
        if not vals or vals[0] == "(nenhum backup encontrado)":
            messagebox.showwarning("Atenção", "Selecione um backup na lista.")
            return None
        return vals[4]  # coluna Caminho Completo

    def _verificar_selecionado(self):
        caminho = self._obter_caminho_selecionado()
        if not caminho: return
        self._lbl_acao.config(text="🔍 Verificando integridade...", fg=CORES["amarelo"])
        self.update_idletasks()
        ok, msg = bkp.verificar_integridade(caminho)
        if ok:
            self._lbl_acao.config(
                text=f"✓ Integridade OK: {os.path.basename(caminho)}",
                fg=CORES["verde"]
            )
        else:
            self._lbl_acao.config(
                text=f"✗ Arquivo corrompido: {msg}",
                fg=CORES["vermelho"]
            )

    def _restaurar_selecionado(self):
        caminho = self._obter_caminho_selecionado()
        if not caminho: return

        nome = os.path.basename(caminho)
        confirmado = messagebox.askyesno(
            "⚠️ Confirmar Restauração",
            f"Você está prestes a RESTAURAR o banco de dados.\n\n"
            f"Backup selecionado:\n  {nome}\n\n"
            f"ATENÇÃO: Todos os dados atuais serão SUBSTITUÍDOS pelos dados deste backup.\n"
            f"Um backup de segurança do estado atual será criado automaticamente antes.\n\n"
            f"Deseja continuar?",
            icon="warning"
        )
        if not confirmado: return

        self._lbl_acao.config(text="♻️ Restaurando backup...", fg=CORES["amarelo"])
        self.update_idletasks()

        resultado = bkp.restaurar_backup(caminho)
        if resultado["ok"]:
            self._lbl_acao.config(text="✓ Restauração concluída!", fg=CORES["verde"])
            messagebox.showinfo("Restauração Concluída", resultado["mensagem"])
        else:
            self._lbl_acao.config(text=f"✗ Erro na restauração.", fg=CORES["vermelho"])
            messagebox.showerror("Erro na Restauração", resultado["mensagem"])

        self._preencher_tabela_backups()
        self._preencher_historico()

    def _excluir_selecionado(self):
        caminho = self._obter_caminho_selecionado()
        if not caminho: return
        nome = os.path.basename(caminho)
        if not messagebox.askyesno("Confirmar", f"Excluir permanentemente o backup:\n{nome}?"):
            return
        try:
            os.remove(caminho)
            self._lbl_acao.config(text=f"✓ Backup excluído: {nome}", fg=CORES["verde"])
        except Exception as e:
            self._lbl_acao.config(text=f"✗ Erro ao excluir: {e}", fg=CORES["vermelho"])
        self._preencher_tabela_backups()
        self._preencher_historico()

    def _alterar_pasta(self):
        pasta = filedialog.askdirectory(
            parent=self, title="Selecionar pasta para salvar backups"
        )
        if pasta:
            self._var_pasta.set(pasta)

    def _usar_pasta_padrao(self):
        self._var_pasta.set(str(bkp.BACKUP_DIR) + "  (padrão)")

    def _salvar_configuracoes(self):
        try:
            intervalo = int(self._var_intervalo.get())
            maximo    = int(self._var_max.get())
            if intervalo < 1 or maximo < 1:
                raise ValueError("Valores devem ser ≥ 1.")
        except ValueError as e:
            self._lbl_cfg_msg.config(
                text=f"⚠ Valor inválido: {e}", fg=CORES["amarelo"]); return

        pasta_val = self._var_pasta.get().replace("  (padrão)", "").strip()
        if pasta_val == str(bkp.BACKUP_DIR):
            pasta_val = ""

        cfg = bkp.carregar_config()
        cfg["ativo"]             = self._var_ativo.get()
        cfg["backup_ao_iniciar"] = self._var_ao_iniciar.get()
        cfg["intervalo_horas"]   = intervalo
        cfg["max_backups"]       = maximo
        cfg["pasta_customizada"] = pasta_val

        bkp.salvar_config(cfg)
        self._lbl_cfg_msg.config(
            text="✓ Configurações salvas com sucesso!", fg=CORES["verde"])
        # Reconstruir para refletir novos dados nos cards
        self.after(1200, self._construir_conteudo)


# ══════════════════════════════════════════════════════════════════
#  FRAME USUARIOS (admin only)
# ══════════════════════════════════════════════════════════════════

class FrameUsuarios(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=CORES["bg_principal"])
        self._id_editando = None
        self._construir()
        self._carregar()

    def _construir(self):
        pad = tk.Frame(self, bg=CORES["bg_principal"])
        pad.pack(fill="both", expand=True, padx=30, pady=25)

        # ── Cabeçalho ─────────────────────────────────────────────
        header = tk.Frame(pad, bg=CORES["bg_principal"])
        header.pack(fill="x", pady=(0, 15))
        TituloFrame(header, "👥 Usuários do Sistema",
                    "Gerencie os usuários e seus perfis de acesso"
                    ).pack(side="left", anchor="w")
        BotaoAcao(header, "+ Novo Usuário", self._novo, "verde").pack(side="right")

        # ── Tabela de perfis de acesso ────────────────────────────
        ref_frame = tk.LabelFrame(pad, text=" 🔐 Perfis de Acesso ",
                                   font=("Segoe UI", 10, "bold"),
                                   bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                                   bd=1, relief="groove", padx=16, pady=10)
        ref_frame.pack(fill="x", pady=(0, 14))

        ref_inner = tk.Frame(ref_frame, bg=CORES["bg_card"])
        ref_inner.pack(anchor="w")
        perfis_ref = [
            ("🔴 Admin",    "#FEE2E2", "#991B1B",
             "Acesso total — cadastros, usuários, backup, relatórios"),
            ("🟡 Gestor",   "#FEF9C3", "#92400E",
             "Acesso total exceto gerenciar usuários e backup"),
            ("🟢 Operador", "#DCFCE7", "#166534",
             "Somente leitura — busca e relatórios, sem cadastrar/editar"),
        ]
        for titulo, bg, fg, desc in perfis_ref:
            linha = tk.Frame(ref_inner, bg=CORES["bg_card"])
            linha.pack(anchor="w", pady=2)
            tk.Label(linha, text=titulo, font=("Segoe UI", 9, "bold"),
                     bg=bg, fg=fg, padx=8, pady=2, width=12).pack(side="left")
            tk.Label(linha, text=f"  {desc}", font=("Segoe UI", 9),
                     bg=CORES["bg_card"], fg=CORES["texto_secundario"],
                     anchor="w").pack(side="left")

        # ── Formulário ────────────────────────────────────────────
        form = tk.LabelFrame(pad, text=" Cadastro/Edição ",
                             font=("Segoe UI", 10, "bold"),
                             bg=CORES["bg_card"], fg=CORES["texto_escuro"],
                             bd=1, relief="groove", padx=16, pady=12)
        form.pack(fill="x", pady=(0, 12))

        r1 = tk.Frame(form, bg=CORES["bg_card"])
        r1.pack(fill="x", pady=(0, 8))
        tk.Label(r1, text="Nome completo:", font=("Segoe UI", 10, "bold"),
                 bg=CORES["bg_card"], width=15, anchor="w").pack(side="left")
        self.campo_nome = CampoTexto(r1, "Nome do usuário", 300)
        self.campo_nome.pack(side="left", padx=(4, 20))
        tk.Label(r1, text="Login:", font=("Segoe UI", 10, "bold"),
                 bg=CORES["bg_card"]).pack(side="left")
        self.campo_login = CampoTexto(r1, "ex: joao.silva", 180)
        self.campo_login.pack(side="left", padx=4)

        r2 = tk.Frame(form, bg=CORES["bg_card"])
        r2.pack(fill="x", pady=(0, 8))
        tk.Label(r2, text="Senha:", font=("Segoe UI", 10, "bold"),
                 bg=CORES["bg_card"], width=15, anchor="w").pack(side="left")
        self.campo_senha = CampoTexto(r2, "Mínimo 6 caracteres (vazio = não alterar)", 260)
        self.campo_senha.entry.config(show="●")
        self.campo_senha.pack(side="left", padx=(4, 20))
        tk.Label(r2, text="Perfil:", font=("Segoe UI", 10, "bold"),
                 bg=CORES["bg_card"]).pack(side="left")
        self.combo_perfil = ttk.Combobox(
            r2, state="readonly", font=("Segoe UI", 10), width=12,
            values=["admin", "gestor", "operador"]
        )
        self.combo_perfil.set("operador")
        self.combo_perfil.pack(side="left", padx=4)

        btns = tk.Frame(form, bg=CORES["bg_card"])
        btns.pack(fill="x", pady=(10, 0))
        BotaoAcao(btns, "💾 Salvar",              self._salvar,           "azul"   ).pack(side="left", padx=(0, 8))
        BotaoAcao(btns, "✏️ Editar Selecionado",  self._editar,           "cinza"  ).pack(side="left", padx=(0, 8))
        BotaoAcao(btns, "⏸ Ativar/Desativar",    self._alternar_ativo,   "amarelo").pack(side="left", padx=(0, 8))
        BotaoAcao(btns, "🔑 Trocar Minha Senha",  self._trocar_senha,     "roxo"   ).pack(side="left")
        BotaoAcao(btns, "✖ Limpar",              self._limpar,           "cinza"  ).pack(side="right")

        self.lbl_msg = tk.Label(pad, text="", font=("Segoe UI", 10), bg=CORES["bg_principal"])
        self.lbl_msg.pack(anchor="w", pady=(0, 6))

        # ── Tabela ────────────────────────────────────────────────
        colunas  = ["ID", "Nome", "Login", "Perfil", "Ativo", "Criado em", "Último Acesso"]
        larguras = [40, 200, 140, 90, 70, 140, 160]
        self.tabela = TabelaBase(pad, colunas, larguras)
        self.tabela.pack(fill="both", expand=True)
        self.tabela.tree.bind("<Double-1>", lambda e: self._editar())

    def _carregar(self):
        self.tabela.limpar()
        perfil_cores = {"admin": "erro", "gestor": "ign", "operador": "ok"}
        for u in auth.listar_usuarios():
            tag = perfil_cores.get(u["perfil"])
            ativo_txt = "✅ Sim" if u["ativo"] else "❌ Não"
            ultimo = (u["ultimo_acesso"] or "Nunca")
            if ultimo != "Nunca":
                ultimo = ultimo[:16]
            self.tabela.inserir([
                u["id"], u["nome"], u["login"], u["perfil"].upper(),
                ativo_txt,
                u["criado_em"][:10] if u["criado_em"] else "",
                ultimo,
            ], tag=tag)

    def _limpar(self):
        self._id_editando = None
        self.campo_nome.limpar(); self.campo_login.limpar()
        self.campo_senha.limpar(); self.combo_perfil.set("operador")
        self.lbl_msg.config(text="")

    def _novo(self):
        self._limpar(); self.campo_nome.entry.focus()

    def _editar(self):
        vals = self.tabela.selecionado()
        if not vals: messagebox.showwarning("Atenção", "Selecione um usuário."); return
        self._id_editando = int(vals[0])
        self.campo_nome.set(vals[1]); self.campo_login.set(vals[2])
        self.combo_perfil.set(vals[3].lower())
        self.campo_senha.limpar()

    def _salvar(self):
        nome   = self.campo_nome.get().strip()
        login  = self.campo_login.get().strip()
        senha  = self.campo_senha.get().strip()
        perfil = self.combo_perfil.get()
        if not nome or not login:
            self._msg("⚠ Preencha nome e login.", CORES["amarelo"]); return
        try:
            if self._id_editando:
                auth.atualizar_usuario(self._id_editando, nome, login, perfil,
                                        nova_senha=senha)
                self._msg("✓ Usuário atualizado!", CORES["verde"])
            else:
                if not senha:
                    self._msg("⚠ Informe a senha para novo usuário.", CORES["amarelo"]); return
                auth.criar_usuario(nome, login, senha, perfil)
                self._msg("✓ Usuário criado!", CORES["verde"])
            self._limpar(); self._carregar()
        except Exception as e:
            self._msg(f"✗ Erro: {e}", CORES["vermelho"])

    def _alternar_ativo(self):
        vals = self.tabela.selecionado()
        if not vals: messagebox.showwarning("Atenção", "Selecione um usuário."); return
        try:
            auth.alternar_ativo(int(vals[0]))
            self._msg("✓ Status alterado.", CORES["verde"])
            self._carregar()
        except Exception as e:
            self._msg(f"✗ {e}", CORES["vermelho"])

    def _trocar_senha(self):
        TrocarSenhaWindow(self)

    def _msg(self, t, c): self.lbl_msg.config(text=t, fg=c)


# ══════════════════════════════════════════════════════════════════
#  JANELA TROCAR SENHA (acessível a todos os perfis)
# ══════════════════════════════════════════════════════════════════

class TrocarSenhaWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Trocar Senha")
        self.geometry("380x310")
        self.resizable(False, False)
        self.configure(bg=CORES["bg_card"])
        self.grab_set()
        self._construir()

    def _construir(self):
        pad = tk.Frame(self, bg=CORES["bg_card"], padx=30, pady=24)
        pad.pack(fill="both", expand=True)

        tk.Label(pad, text="🔑 Trocar Senha", font=("Segoe UI", 14, "bold"),
                 bg=CORES["bg_card"], fg=CORES["texto_escuro"]).pack(anchor="w")
        tk.Label(pad, text=f"Usuário: {auth.get_nome()} ({auth.get_perfil()})",
                 font=("Segoe UI", 9), bg=CORES["bg_card"],
                 fg=CORES["texto_secundario"]).pack(anchor="w", pady=(2, 14))

        for label, attr in [
            ("Senha atual:",  "_e_atual"),
            ("Nova senha:",   "_e_nova"),
            ("Confirmar:",    "_e_conf"),
        ]:
            tk.Label(pad, text=label, font=("Segoe UI", 10, "bold"),
                     bg=CORES["bg_card"], anchor="w").pack(fill="x")
            e = tk.Entry(pad, font=("Segoe UI", 11), show="●", relief="flat",
                         bg="#F8FAFC", highlightbackground=CORES["borda"],
                         highlightthickness=1, bd=4)
            e.pack(fill="x", pady=(2, 10))
            setattr(self, attr, e)

        self._lbl_msg = tk.Label(pad, text="", font=("Segoe UI", 9),
                                  bg=CORES["bg_card"], wraplength=300)
        self._lbl_msg.pack()

        btns = tk.Frame(pad, bg=CORES["bg_card"])
        btns.pack(fill="x", pady=(8, 0))
        BotaoAcao(btns, "💾 Salvar",  self._salvar,  "azul" ).pack(side="left", padx=(0, 8))
        BotaoAcao(btns, "✖ Cancelar", self.destroy, "cinza").pack(side="left")

    def _salvar(self):
        atual = self._e_atual.get()
        nova  = self._e_nova.get()
        conf  = self._e_conf.get()
        if nova != conf:
            self._lbl_msg.config(text="⚠ Nova senha e confirmação não coincidem.",
                                  fg=CORES["amarelo"]); return
        try:
            auth.trocar_propria_senha(atual, nova)
            messagebox.showinfo("Sucesso", "✓ Senha alterada com sucesso!")
            self.destroy()
        except Exception as e:
            self._lbl_msg.config(text=f"✗ {e}", fg=CORES["vermelho"])


# ══════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    inicializar_banco()
    app = AppConciliacao()
    app.mainloop()
