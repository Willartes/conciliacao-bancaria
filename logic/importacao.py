"""
Módulo de importação: leitura de planilhas Excel para regras de conciliação.

Formato esperado da planilha (cabeçalho na linha 1):
  Colunas obrigatórias:
    razao_social | cnpj | hist_codigo | hist_descricao | conc_codigo | conc_descricao | tipo
  Colunas opcionais:
    grupo | observacao

O importador:
  - Cria históricos novos se o código não existir
  - Cria códigos de conciliação novos se não existirem
  - Cria empresa se CNPJ não existir (requer razao_social)
  - Cria a regra vinculando tudo
  - Retorna um relatório de importação com linhas OK / ERRO / IGNORADO
"""

from database.db import get_connection
from logic.operacoes import (
    formatar_cnpj, validar_cnpj,
    criar_historico, criar_codigo_conciliacao,
    criar_empresa, criar_regra,
)


COLUNAS_OBRIGATORIAS = {
    "razao_social", "cnpj", "hist_codigo",
    "hist_descricao", "conc_codigo", "conc_descricao", "tipo"
}

TIPOS_VALIDOS = {"debito", "credito", "ambos"}


def gerar_modelo_excel(caminho: str) -> str:
    """Gera planilha modelo para o usuário preencher."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Regras"

    colunas = [
        ("razao_social",    "Razão Social",              "Empresa Exemplo LTDA",          20),
        ("cnpj",            "CNPJ",                      "12.345.678/0001-90",             18),
        ("grupo",           "Grupo (opcional)",          "Grupo A",                        14),
        ("hist_codigo",     "Cód. Histórico",            "59",                             14),
        ("hist_descricao",  "Descrição do Histórico",    "Valor referente",                24),
        ("conc_codigo",     "Cód. Conciliação",          "492",                            16),
        ("conc_descricao",  "Descrição Conciliação",     "Lançamento financeiro padrão",   28),
        ("tipo",            "Tipo (debito/credito/ambos)","debito",                        26),
        ("observacao",      "Observação (opcional)",     "Regra padrão de débito",         28),
    ]

    azul   = "2563EB"
    branco = "FFFFFF"
    cinza  = "F0F4F8"

    # Cabeçalho interno (nome da coluna técnico - linha 1, oculta para referência)
    # Cabeçalho visível (linha 1)
    borda = Border(
        left=Side(style="thin", color="D1D5DB"),
        right=Side(style="thin", color="D1D5DB"),
        bottom=Side(style="medium", color=azul),
    )
    for i, (_, label, _, largura) in enumerate(colunas, start=1):
        c = ws.cell(row=1, column=i, value=label)
        c.font = Font(name="Calibri", bold=True, color=branco, size=10)
        c.fill = PatternFill("solid", fgColor=azul)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = borda
        ws.column_dimensions[get_column_letter(i)].width = largura
    ws.row_dimensions[1].height = 24

    # Linha de exemplo (linha 2)
    for i, (_, _, exemplo, _) in enumerate(colunas, start=1):
        c = ws.cell(row=2, column=i, value=exemplo)
        c.font = Font(name="Calibri", size=10, italic=True, color="64748B")
        c.fill = PatternFill("solid", fgColor=cinza)
        c.alignment = Alignment(vertical="center")

    # Aba de instruções
    ws2 = wb.create_sheet("Instruções")
    instrucoes = [
        ("INSTRUÇÕES DE IMPORTAÇÃO", True),
        ("", False),
        ("1. Preencha a aba 'Regras' a partir da linha 3 (linha 2 é o exemplo).", False),
        ("2. Não altere os cabeçalhos da linha 1.", False),
        ("3. Campos OBRIGATÓRIOS: razao_social, cnpj, hist_codigo,", False),
        ("   hist_descricao, conc_codigo, conc_descricao, tipo", False),
        ("4. Campo 'tipo' aceita apenas: debito | credito | ambos", False),
        ("5. CNPJ pode estar formatado (XX.XXX.XXX/XXXX-XX) ou só números.", False),
        ("6. Se a empresa/histórico/código já existir, será reutilizado.", False),
        ("7. Se não existir, será criado automaticamente.", False),
        ("8. Salve o arquivo antes de importar.", False),
    ]
    for row_i, (texto, negrito) in enumerate(instrucoes, start=1):
        c = ws2.cell(row=row_i, column=1, value=texto)
        c.font = Font(name="Calibri", bold=negrito, size=11 if negrito else 10)
        if negrito:
            c.fill = PatternFill("solid", fgColor=azul)
            c.font = Font(name="Calibri", bold=True, size=13, color=branco)
    ws2.column_dimensions["A"].width = 70

    wb.save(caminho)
    return caminho


def importar_planilha(caminho: str) -> dict:
    """
    Lê a planilha e importa as regras.
    Retorna dict com: total, importados, erros, ignorados, detalhes (lista de dicts).
    """
    from openpyxl import load_workbook

    wb = load_workbook(caminho, read_only=True, data_only=True)
    ws = wb.active

    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return {"total": 0, "importados": 0, "erros": 0, "ignorados": 0, "detalhes": []}

    # Detectar cabeçalho: normaliza para minúsculas sem espaços
    cabecalho_raw = rows[0]
    header_map = {}  # nome_normalizado → índice
    for idx, val in enumerate(cabecalho_raw):
        if val:
            chave = str(val).strip().lower().replace(" ", "_").replace("(", "").replace(")", "")
            # mapeamento de variações comuns
            alias = {
                "razão_social": "razao_social",
                "código_histórico": "hist_codigo",
                "cód._histórico": "hist_codigo",
                "cod._histórico": "hist_codigo",
                "descrição_do_histórico": "hist_descricao",
                "cód._conciliação": "conc_codigo",
                "código_conciliação": "conc_codigo",
                "descrição_conciliação": "conc_descricao",
                "tipodebito/credito/ambos": "tipo",
                "observaçãoopcional": "observacao",
                "grupoocional": "grupo",
                "grupoopcional": "grupo",
            }
            chave = alias.get(chave, chave)
            header_map[chave] = idx

    # Verificar colunas obrigatórias
    faltando = COLUNAS_OBRIGATORIAS - set(header_map.keys())
    if faltando:
        return {
            "total": 0, "importados": 0, "erros": 1, "ignorados": 0,
            "detalhes": [{"linha": 1, "status": "ERRO",
                          "msg": f"Cabeçalho inválido. Colunas faltando: {', '.join(faltando)}"}]
        }

    def _get(row, campo):
        idx = header_map.get(campo)
        if idx is None:
            return None
        val = row[idx] if idx < len(row) else None
        return str(val).strip() if val is not None else None

    total = 0
    importados = 0
    erros = 0
    ignorados = 0
    detalhes = []

    # Pular linha de cabeçalho (row 0) e linha de exemplo se for igual ao modelo
    linhas_dados = rows[1:]
    for linha_num, row in enumerate(linhas_dados, start=2):
        # Pular linha vazia
        if all(v is None or str(v).strip() == "" for v in row):
            continue

        total += 1
        razao   = _get(row, "razao_social")
        cnpj    = _get(row, "cnpj")
        grupo   = _get(row, "grupo")
        h_cod   = _get(row, "hist_codigo")
        h_desc  = _get(row, "hist_descricao")
        c_cod   = _get(row, "conc_codigo")
        c_desc  = _get(row, "conc_descricao")
        tipo    = (_get(row, "tipo") or "ambos").lower().strip()
        obs     = _get(row, "observacao")

        # Validações
        erros_linha = []
        if not razao:
            erros_linha.append("razao_social vazia")
        if not cnpj:
            erros_linha.append("cnpj vazio")
        else:
            cnpj_limpo = formatar_cnpj(cnpj)
            if not validar_cnpj(cnpj_limpo):
                erros_linha.append(f"CNPJ inválido: {cnpj}")
        if not h_cod:
            erros_linha.append("hist_codigo vazio")
        if not h_desc:
            erros_linha.append("hist_descricao vazia")
        if not c_cod:
            erros_linha.append("conc_codigo vazio")
        if not c_desc:
            erros_linha.append("conc_descricao vazia")
        if tipo not in TIPOS_VALIDOS:
            erros_linha.append(f"tipo inválido '{tipo}' (use: debito/credito/ambos)")

        if erros_linha:
            erros += 1
            detalhes.append({
                "linha": linha_num,
                "status": "ERRO",
                "empresa": razao or "—",
                "historico": h_cod or "—",
                "codigo": c_cod or "—",
                "msg": "; ".join(erros_linha),
            })
            continue

        # Importar com tratamento de cada entidade
        try:
            with get_connection() as conn:
                cnpj_limpo = formatar_cnpj(cnpj)

                # Empresa
                emp = conn.execute(
                    "SELECT id FROM empresas WHERE cnpj=?", (cnpj_limpo,)
                ).fetchone()
                if emp:
                    empresa_id = emp["id"]
                else:
                    conn.execute(
                        "INSERT INTO empresas (razao_social, cnpj, grupo) VALUES (?, ?, ?)",
                        (razao, cnpj_limpo, grupo)
                    )
                    conn.commit()
                    empresa_id = conn.execute(
                        "SELECT id FROM empresas WHERE cnpj=?", (cnpj_limpo,)
                    ).fetchone()["id"]

                # Histórico
                hist = conn.execute(
                    "SELECT id FROM historicos WHERE codigo=?", (h_cod,)
                ).fetchone()
                if hist:
                    historico_id = hist["id"]
                else:
                    conn.execute(
                        "INSERT INTO historicos (codigo, descricao) VALUES (?, ?)",
                        (h_cod, h_desc)
                    )
                    conn.commit()
                    historico_id = conn.execute(
                        "SELECT id FROM historicos WHERE codigo=?", (h_cod,)
                    ).fetchone()["id"]

                # Código conciliação
                cod = conn.execute(
                    "SELECT id FROM codigos_conciliacao WHERE codigo=?", (c_cod,)
                ).fetchone()
                if cod:
                    codigo_id = cod["id"]
                else:
                    conn.execute(
                        "INSERT INTO codigos_conciliacao (codigo, descricao) VALUES (?, ?)",
                        (c_cod, c_desc)
                    )
                    conn.commit()
                    codigo_id = conn.execute(
                        "SELECT id FROM codigos_conciliacao WHERE codigo=?", (c_cod,)
                    ).fetchone()["id"]

                # Regra — verificar se já existe a combinação
                regra_existe = conn.execute(
                    """SELECT id FROM regras_conciliacao
                       WHERE empresa_id=? AND historico_id=? AND codigo_conciliacao_id=?""",
                    (empresa_id, historico_id, codigo_id)
                ).fetchone()

                if regra_existe:
                    ignorados += 1
                    detalhes.append({
                        "linha": linha_num,
                        "status": "IGNORADO",
                        "empresa": razao,
                        "historico": h_cod,
                        "codigo": c_cod,
                        "msg": "Regra já existe (combinação duplicada)",
                    })
                else:
                    conn.execute(
                        """INSERT INTO regras_conciliacao
                           (empresa_id, historico_id, codigo_conciliacao_id, tipo, observacao)
                           VALUES (?, ?, ?, ?, ?)""",
                        (empresa_id, historico_id, codigo_id, tipo, obs)
                    )
                    conn.commit()
                    importados += 1
                    detalhes.append({
                        "linha": linha_num,
                        "status": "OK",
                        "empresa": razao,
                        "historico": h_cod,
                        "codigo": c_cod,
                        "msg": "Importado com sucesso",
                    })

        except Exception as e:
            erros += 1
            detalhes.append({
                "linha": linha_num,
                "status": "ERRO",
                "empresa": razao or "—",
                "historico": h_cod or "—",
                "codigo": c_cod or "—",
                "msg": str(e),
            })

    return {
        "total": total,
        "importados": importados,
        "erros": erros,
        "ignorados": ignorados,
        "detalhes": detalhes,
    }
