"""
Módulo de exportação: Excel (openpyxl) e PDF (reportlab)
"""
import os
from datetime import datetime
from pathlib import Path

# ─────────────── EXCEL ───────────────

def exportar_excel(dados: list, colunas: list, titulo: str, caminho: str) -> str:
    """
    Exporta dados para .xlsx com formatação profissional.
    Retorna o caminho do arquivo gerado.
    """
    from openpyxl import Workbook
    from openpyxl.styles import (
        Font, PatternFill, Alignment, Border, Side, GradientFill
    )
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = titulo[:31]  # limite do Excel

    # ── Cabeçalho do relatório (linha 1-2) ──
    azul_escuro = "1E2A3A"
    azul_header = "2563EB"
    cinza_claro  = "F0F4F8"
    branco       = "FFFFFF"

    ws.merge_cells(f"A1:{get_column_letter(len(colunas))}1")
    cell_titulo = ws["A1"]
    cell_titulo.value = f"📊 {titulo}"
    cell_titulo.font = Font(name="Calibri", size=14, bold=True, color=branco)
    cell_titulo.fill = PatternFill("solid", fgColor=azul_escuro)
    cell_titulo.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 32

    ws.merge_cells(f"A2:{get_column_letter(len(colunas))}2")
    cell_data = ws["A2"]
    cell_data.value = f"Gerado em: {datetime.now().strftime('%d/%m/%Y às %H:%M')}"
    cell_data.font = Font(name="Calibri", size=9, italic=True, color="64748B")
    cell_data.fill = PatternFill("solid", fgColor="F8FAFC")
    cell_data.alignment = Alignment(horizontal="center")
    ws.row_dimensions[2].height = 18

    # ── Linha de cabeçalho das colunas (linha 3) ──
    borda = Border(
        left=Side(style="thin", color="D1D5DB"),
        right=Side(style="thin", color="D1D5DB"),
        top=Side(style="thin", color="D1D5DB"),
        bottom=Side(style="medium", color=azul_header),
    )
    for col_idx, col_nome in enumerate(colunas, start=1):
        cell = ws.cell(row=3, column=col_idx, value=col_nome)
        cell.font = Font(name="Calibri", size=10, bold=True, color=branco)
        cell.fill = PatternFill("solid", fgColor=azul_header)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = borda
    ws.row_dimensions[3].height = 22

    # ── Dados ──
    borda_dado = Border(
        left=Side(style="thin", color="E2E8F0"),
        right=Side(style="thin", color="E2E8F0"),
        bottom=Side(style="thin", color="E2E8F0"),
    )
    for row_idx, row in enumerate(dados, start=4):
        cor_fundo = "FFFFFF" if row_idx % 2 == 0 else cinza_claro
        for col_idx, valor in enumerate(row, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=str(valor) if valor is not None else "")
            cell.font = Font(name="Calibri", size=10)
            cell.fill = PatternFill("solid", fgColor=cor_fundo)
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.border = borda_dado
        ws.row_dimensions[row_idx].height = 20

    # ── Ajuste automático de largura das colunas ──
    for col_idx, col_nome in enumerate(colunas, start=1):
        letra = get_column_letter(col_idx)
        max_len = len(str(col_nome))
        for row in ws.iter_rows(min_row=4, min_col=col_idx, max_col=col_idx):
            for cell in row:
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[letra].width = min(max_len + 4, 50)

    # ── Congelar painel no cabeçalho ──
    ws.freeze_panes = "A4"

    wb.save(caminho)
    return caminho


# ─────────────── PDF ───────────────

def exportar_pdf(dados: list, colunas: list, titulo: str, caminho: str) -> str:
    """
    Exporta dados para .pdf com formatação profissional usando reportlab.
    Retorna o caminho do arquivo gerado.
    """
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        SimpleDocTemplate, Table, TableStyle, Paragraph,
        Spacer, HRFlowable
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

    # Usar landscape se muitas colunas
    pagesize = landscape(A4) if len(colunas) > 5 else A4

    doc = SimpleDocTemplate(
        caminho,
        pagesize=pagesize,
        rightMargin=1.5*cm, leftMargin=1.5*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )

    estilos = getSampleStyleSheet()
    azul = colors.HexColor("#2563EB")
    azul_escuro = colors.HexColor("#1E2A3A")
    cinza = colors.HexColor("#64748B")

    estilo_titulo = ParagraphStyle(
        "Titulo",
        parent=estilos["Title"],
        fontSize=16,
        textColor=azul_escuro,
        spaceAfter=4,
        fontName="Helvetica-Bold",
    )
    estilo_sub = ParagraphStyle(
        "Sub",
        parent=estilos["Normal"],
        fontSize=9,
        textColor=cinza,
        spaceAfter=12,
        fontName="Helvetica-Oblique",
    )

    elementos = []

    # Cabeçalho
    elementos.append(Paragraph(f"📊 {titulo}", estilo_titulo))
    elementos.append(Paragraph(
        f"Gerado em: {datetime.now().strftime('%d/%m/%Y às %H:%M')}  |  Total: {len(dados)} registros",
        estilo_sub
    ))
    elementos.append(HRFlowable(width="100%", thickness=2, color=azul, spaceAfter=12))

    # Tabela
    page_w = pagesize[0] - 3*cm
    col_w = page_w / len(colunas)
    col_widths = [col_w] * len(colunas)

    table_data = [colunas]
    for row in dados:
        table_data.append([str(v) if v is not None else "" for v in row])

    tabela = Table(table_data, colWidths=col_widths, repeatRows=1)
    tabela.setStyle(TableStyle([
        # Cabeçalho
        ("BACKGROUND",  (0, 0), (-1, 0), azul),
        ("TEXTCOLOR",   (0, 0), (-1, 0), colors.white),
        ("FONTNAME",    (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, 0), 9),
        ("ALIGN",       (0, 0), (-1, 0), "CENTER"),
        ("VALIGN",      (0, 0), (-1, 0), "MIDDLE"),
        ("TOPPADDING",  (0, 0), (-1, 0), 6),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
        # Dados
        ("FONTNAME",    (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE",    (0, 1), (-1, -1), 8),
        ("VALIGN",      (0, 1), (-1, -1), "MIDDLE"),
        ("TOPPADDING",  (0, 1), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F0F4F8")]),
        # Bordas
        ("GRID",        (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ("LINEBELOW",   (0, 0), (-1, 0), 1.5, azul),
        ("ROUNDEDCORNERS", [2]),
    ]))
    elementos.append(tabela)

    # Rodapé via canvas
    def rodape(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(cinza)
        canvas.drawString(1.5*cm, 1*cm,
            f"Sistema de Conciliação Bancária  |  Página {doc.page}")
        canvas.drawRightString(pagesize[0] - 1.5*cm, 1*cm,
            datetime.now().strftime("%d/%m/%Y"))
        canvas.restoreState()

    doc.build(elementos, onFirstPage=rodape, onLaterPages=rodape)
    return caminho


# ─────────────── UTILITÁRIO ───────────────

def pasta_padrao_exportacao() -> str:
    """Retorna pasta padrão para salvar exportações (Desktop ou home)."""
    desktop = Path.home() / "Desktop"
    if desktop.exists():
        return str(desktop)
    return str(Path.home())
