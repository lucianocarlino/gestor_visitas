"""Generador de PDFs para reportes de servicio técnico Sunkist."""

from __future__ import annotations

import base64
import io
import re
from datetime import date, datetime
from pathlib import Path

from PIL import Image
from reportlab.lib.colors import Color
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen import canvas

from app.db.config import PDF_STORAGE_DIR
from app.schemas.domain import Visita
from app.schemas.sunkist import (
    SUNKIST_EMPRESA_TEMPLATE,
    SUNKIST_PROPIA_TEMPLATE,
    ModoCalibradorSunkist,
    ReporteSunkist,
    SunkistChecklistTemplateItem,
)

MARGIN_MM = 10.0
PAGE_W_MM = 210.0
PAGE_H_MM = 297.0
CONTENT_W_MM = PAGE_W_MM - 2 * MARGIN_MM
BOTTOM_LIMIT_MM = 278.0
GRAY_BORDER = Color(0.55, 0.55, 0.55)
GRAY_LIGHT_BG = Color(220 / 255, 220 / 255, 220 / 255)
GRAY_WOP_ACTIVE = Color(200 / 255, 200 / 255, 200 / 255)
BLACK = Color(0, 0, 0)


def _ry(y_top_mm: float) -> float:
    """Convierte coordenada top-down en mm a coordenada ReportLab bottom-up."""
    return (PAGE_H_MM - y_top_mm) * mm


def _fmt_date(value: date | datetime | str | None) -> str:
    if isinstance(value, (date, datetime)):
        return value.strftime("%d/%m/%Y")
    if isinstance(value, str) and value:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).strftime("%d/%m/%Y")
        except ValueError:
            return value[:10]
    return datetime.now().strftime("%d/%m/%Y")


def _fmt_num(value: float | None) -> str:
    if value is None:
        return "-"
    return str(int(value)) if float(value).is_integer() else f"{value:.2f}"


def _wrap_lines(text: str, font_name: str, font_size: float, max_w_mm: float) -> list[str]:
    clean = (text or "-").strip() or "-"
    lines: list[str] = []
    for paragraph in clean.splitlines() or ["-"]:
        wrapped = simpleSplit(paragraph or " ", font_name, font_size, max_w_mm * mm)
        lines.extend(wrapped or [" "])
    return lines


def _draw_box_mm(
    c: canvas.Canvas,
    x_mm: float,
    y_top_mm: float,
    w_mm: float,
    h_mm: float,
    *,
    fill_color: Color | None = None,
    stroke_color: Color = GRAY_BORDER,
    line_width: float = 0.5,
) -> None:
    c.setStrokeColor(stroke_color)
    c.setLineWidth(line_width)
    bottom_pt = _ry(y_top_mm + h_mm)
    if fill_color is not None:
        c.setFillColor(fill_color)
        c.rect(x_mm * mm, bottom_pt, w_mm * mm, h_mm * mm, stroke=1, fill=1)
        return
    c.rect(x_mm * mm, bottom_pt, w_mm * mm, h_mm * mm, stroke=1, fill=0)


def _ensure_space(c: canvas.Canvas, y_top_mm: float, needed_mm: float) -> float:
    if y_top_mm + needed_mm <= BOTTOM_LIMIT_MM:
        return y_top_mm
    c.showPage()
    return MARGIN_MM + 4.0


def _draw_header(
    c: canvas.Canvas,
    visit: Visita,
    rep: ReporteSunkist,
    report_number: str,
) -> float:
    y0 = 10.0
    _draw_box_mm(c, 10.0, y0, 90.0, 24.0, stroke_color=BLACK, line_width=1.4)
    c.setFillColor(BLACK)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(13.0 * mm, _ry(y0 + 6.0), "Sunkist Growers, Inc.")
    c.setFont("Helvetica", 8)
    c.drawString(13.0 * mm, _ry(y0 + 10.5), "Research & Technical Service")
    c.setFont("Helvetica-Bold", 8.5)
    subtitle = _wrap_lines(
        "Reporte de servicio - Control mecánico – Control óptico y Stock de repuestos",
        "Helvetica-Bold",
        8.5,
        84.0,
    )
    for idx, line in enumerate(subtitle[:2]):
        c.drawString(13.0 * mm, _ry(y0 + 16.0 + idx * 4.2), line)

    num_txt = report_number or rep.numero or "-"
    psr_txt = rep.psr or "TUC"
    c.setFont("Helvetica-Bold", 10)
    c.drawString(103.0 * mm, _ry(y0 + 6.5), f"PSR {psr_txt}")
    c.setFont("Helvetica-Bold", 11)
    c.drawString(103.0 * mm, _ry(y0 + 13.0), f"N° {num_txt}")
    c.setFont("Helvetica", 8.5)
    c.drawString(103.0 * mm, _ry(y0 + 20.0), f"Fecha: {_fmt_date(visit.fecha)}")

    _draw_time_grid(c, y0, rep)
    return y0 + 28.0


def _draw_time_grid(c: canvas.Canvas, y0: float, rep: ReporteSunkist) -> None:
    cells = [
        (138.0, y0, "Entrada", rep.hora_inicio or "-"),
        (169.0, y0, "Salida", rep.hora_fin or "-"),
        (138.0, y0 + 12.0, "T. Servicio", f"{rep.tiempo_servicio:.2f} hs"),
        (169.0, y0 + 12.0, "T. Viaje", f"{rep.tiempo_viaje:.2f} hs"),
    ]
    for cx, cy, title, val in cells:
        _draw_box_mm(c, cx, cy, 31.0, 12.0, stroke_color=GRAY_BORDER, line_width=0.5)
        c.setFillColor(BLACK)
        c.setFont("Helvetica-Bold", 7.5)
        c.drawString((cx + 2.0) * mm, _ry(cy + 4.3), title)
        c.setFont("Helvetica", 8.5)
        c.drawString((cx + 2.0) * mm, _ry(cy + 9.5), val)


def _draw_metadata(c: canvas.Canvas, visit: Visita, rep: ReporteSunkist, y: float) -> float:
    emp_name = visit.empaque.nombre if visit.empaque else "-"
    maq_txt = rep.tipo_maquina or "-"
    if rep.ubicacion_maquina:
        maq_txt = f"{maq_txt} ({rep.ubicacion_maquina})"

    _draw_labeled_cell(c, 10.0, y, 61.0, 9.0, "Empresa:", emp_name)
    _draw_labeled_cell(c, 74.0, y, 61.0, 9.0, "Tpo. Máq.:", maq_txt)
    _draw_wop_grid(c, 138.0, y, rep)
    y += 12.0

    tecs = ", ".join(t.nombre for t in visit.tecnicos if t.nombre) or "-"
    staff = [
        (10.0, 61.0, "Llamó:", rep.llamo or visit.solicitado_por or "-"),
        (74.0, 61.0, "Operador:", rep.operador or "-"),
        (138.0, 62.0, "Téc. Sunkist:", tecs),
    ]
    for sx, sw, label, val in staff:
        _draw_labeled_cell(c, sx, y, sw, 8.0, label, val)
    return y + 11.0


def _draw_labeled_cell(
    c: canvas.Canvas,
    x_mm: float,
    y_mm: float,
    w_mm: float,
    h_mm: float,
    label: str,
    value: str,
) -> None:
    _draw_box_mm(c, x_mm, y_mm, w_mm, h_mm)
    c.setFillColor(BLACK)
    c.setFont("Helvetica-Bold", 7.5)
    c.drawString((x_mm + 2.0) * mm, _ry(y_mm + 3.6), label)
    c.setFont("Helvetica", 8)
    clipped = _wrap_lines(value, "Helvetica", 8.0, w_mm - 4.0)[0]
    c.drawString((x_mm + 2.0) * mm, _ry(y_mm + 7.4), clipped)


def _draw_wop_grid(c: canvas.Canvas, x_mm: float, y_mm: float, rep: ReporteSunkist) -> None:
    wop_raw = rep.w_o_p.value if isinstance(rep.w_o_p, ModoCalibradorSunkist) else str(rep.w_o_p or "")
    wop = wop_raw.strip().upper()
    cols = [
        ("L", 8.0, False),
        (_fmt_num(rep.L), 12.0, False),
        ("D", 8.0, False),
        (_fmt_num(rep.D), 12.0, False),
        ("W", 11.0, wop == "W"),
        ("P", 11.0, wop == "P"),
    ]
    cur_x = x_mm
    for text, col_w, highlighted in cols:
        fill = GRAY_WOP_ACTIVE if highlighted else None
        _draw_box_mm(c, cur_x, y_mm, col_w, 9.0, fill_color=fill)
        c.setFillColor(BLACK)
        is_header = text in {"L", "D", "W", "P"}
        c.setFont("Helvetica-Bold" if is_header else "Helvetica", 8.5)
        c.drawCentredString((cur_x + col_w / 2.0) * mm, _ry(y_mm + 5.8), text)
        cur_x += col_w


def _draw_text_block(c: canvas.Canvas, title: str, content: str, y: float) -> float:
    lines = _wrap_lines(content, "Helvetica", 8.0, CONTENT_W_MM - 4.0)
    box_h = max(11.0, 6.5 + len(lines) * 3.8)
    y = _ensure_space(c, y, box_h + 2.0)
    _draw_box_mm(c, MARGIN_MM, y, CONTENT_W_MM, box_h)
    c.setFillColor(BLACK)
    c.setFont("Helvetica-Bold", 8)
    c.drawString((MARGIN_MM + 2.0) * mm, _ry(y + 4.0), title)
    c.setFont("Helvetica", 8)
    for idx, line in enumerate(lines):
        c.drawString((MARGIN_MM + 2.0) * mm, _ry(y + 8.0 + idx * 3.8), line)
    return y + box_h + 3.0


def _draw_inspection_table(
    c: canvas.Canvas,
    title: str,
    action_col_title: str,
    rows: list[tuple[str, bool, str]],
    y: float,
) -> float:
    y = _draw_table_header(c, title, action_col_title, y)
    for item_name, is_ok, work_text in rows:
        item_lines = _wrap_lines(item_name, "Helvetica", 7.5, 106.0)
        obs_lines = _wrap_lines(work_text or "-", "Helvetica", 7.5, 64.0)
        row_h = max(6.0, max(len(item_lines), len(obs_lines)) * 3.5 + 2.5)
        if y + row_h > BOTTOM_LIMIT_MM:
            c.showPage()
            y = _draw_table_header(c, title, action_col_title, MARGIN_MM + 4.0)
        _draw_inspection_row(c, y, row_h, item_lines, is_ok, obs_lines)
        y += row_h
    return y + 4.0


def _draw_table_header(c: canvas.Canvas, title: str, action_col_title: str, y: float) -> float:
    y = _ensure_space(c, y, 14.0)
    widths = [110.0, 12.0, 68.0]
    titles = [title, "OK", action_col_title]
    cur_x = MARGIN_MM
    for col_title, col_w in zip(titles, widths):
        _draw_box_mm(c, cur_x, y, col_w, 6.5, fill_color=GRAY_LIGHT_BG)
        c.setFillColor(BLACK)
        c.setFont("Helvetica-Bold", 7.5)
        if col_title == "OK":
            c.drawCentredString((cur_x + col_w / 2.0) * mm, _ry(y + 4.4), col_title)
        else:
            c.drawString((cur_x + 2.0) * mm, _ry(y + 4.4), col_title)
        cur_x += col_w
    return y + 6.5


def _draw_inspection_row(
    c: canvas.Canvas,
    y: float,
    row_h: float,
    item_lines: list[str],
    is_ok: bool,
    obs_lines: list[str],
) -> None:
    _draw_box_mm(c, 10.0, y, 110.0, row_h)
    _draw_box_mm(c, 120.0, y, 12.0, row_h)
    _draw_box_mm(c, 132.0, y, 68.0, row_h)
    c.setFillColor(BLACK)
    c.setFont("Helvetica", 7.5)
    for idx, line in enumerate(item_lines):
        c.drawString(12.0 * mm, _ry(y + 4.2 + idx * 3.5), line)
    c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(126.0 * mm, _ry(y + 4.3), "X" if is_ok else "")
    c.setFont("Helvetica", 7.5)
    for idx, line in enumerate(obs_lines):
        c.drawString(134.0 * mm, _ry(y + 4.2 + idx * 3.5), line)


def _format_template_rows(
    template: tuple[SunkistChecklistTemplateItem, ...],
    items_obj: object,
) -> list[tuple[str, bool, str]]:
    rows: list[tuple[str, bool, str]] = []
    for tpl in template:
        label = f"{tpl.nombre} ({tpl.descripcion})" if tpl.descripcion else tpl.nombre
        is_ok = bool(getattr(items_obj, tpl.campo_ok, False))
        obs = str(getattr(items_obj, tpl.campo, "") or "")
        rows.append((label, is_ok, obs))
    return rows


def _draw_muestreo_table(c: canvas.Canvas, rep: ReporteSunkist, y: float) -> float:
    y = _ensure_space(c, y, 18.0)
    cols = [
        ("MUESTREO DE FRUTAS", 30.0),
        ("Tipo", 64.0),
        ("Cantidad", 32.0),
        ("Bien", 32.0),
        ("Mal", 32.0),
    ]
    cur_x = MARGIN_MM
    for label, col_w in cols:
        _draw_box_mm(c, cur_x, y, col_w, 6.5, fill_color=GRAY_LIGHT_BG)
        c.setFillColor(BLACK)
        c.setFont("Helvetica-Bold", 7.5)
        c.drawString((cur_x + 2.0) * mm, _ry(y + 4.4), label)
        cur_x += col_w
    y += 6.5

    rows = rep.muestreos or []
    if not rows:
        _draw_muestreo_values(c, cols, ["-", "-", "-", "-", "-"], y)
        return y + 10.0

    for idx, row in enumerate(rows, start=1):
        y = _ensure_space(c, y, 6.5)
        vals = [
            f"Muestra {row.orden or idx}",
            row.tipo or "-",
            str(row.cantidad),
            str(row.bien),
            str(row.mal),
        ]
        _draw_muestreo_values(c, cols, vals, y)
        y += 6.0
    return y + 4.0


def _draw_muestreo_values(
    c: canvas.Canvas,
    cols: list[tuple[str, float]],
    vals: list[str],
    y: float,
) -> None:
    cur_x = MARGIN_MM
    for (_, col_w), val in zip(cols, vals):
        _draw_box_mm(c, cur_x, y, col_w, 6.0)
        c.setFillColor(BLACK)
        c.setFont("Helvetica", 7.5)
        c.drawString((cur_x + 2.0) * mm, _ry(y + 4.2), val[:36])
        cur_x += col_w


def _draw_signature_footer(c: canvas.Canvas, rep: ReporteSunkist, y: float) -> None:
    y = _ensure_space(c, y, 30.0)
    sig_y = max(y + 4.0, 250.0)
    _draw_signature_image(c, rep.firma_cliente, 30.0, sig_y - 2.0, 50.0, 18.0)

    c.setStrokeColor(BLACK)
    c.setLineWidth(0.6)
    c.line(25.0 * mm, _ry(sig_y + 18.0), 85.0 * mm, _ry(sig_y + 18.0))
    c.line(115.0 * mm, _ry(sig_y + 18.0), 185.0 * mm, _ry(sig_y + 18.0))

    c.setFillColor(BLACK)
    c.setFont("Helvetica", 8.5)
    c.drawCentredString(55.0 * mm, _ry(sig_y + 22.0), "Firma")
    c.drawCentredString(150.0 * mm, _ry(sig_y + 16.0), rep.nombre_cliente or "-")
    c.drawCentredString(150.0 * mm, _ry(sig_y + 22.0), "Aclaración")


def _draw_signature_image(
    c: canvas.Canvas,
    data_uri: str | None,
    x_mm: float,
    y_mm: float,
    w_mm: float,
    h_mm: float,
) -> None:
    if not data_uri:
        return
    try:
        raw_b64 = data_uri.split(",", 1)[1] if "," in data_uri else data_uri
        img_bytes = base64.b64decode(raw_b64)
        with Image.open(io.BytesIO(img_bytes)) as img:
            rgba = img.convert("RGBA")
            bg = Image.new("RGB", rgba.size, (255, 255, 255))
            bg.paste(rgba, mask=rgba.split()[3])
            c.drawImage(
                ImageReader(bg),
                x_mm * mm,
                _ry(y_mm + h_mm),
                width=w_mm * mm,
                height=h_mm * mm,
                preserveAspectRatio=True,
                mask="auto",
            )
    except (ValueError, OSError) as exc:
        print(f"Error decodificando firma Sunkist: {exc}")
        return


def generate_sunkist_pdf(visit: Visita, report_number: str = "") -> bytes:
    """Genera el PDF de un reporte Sunkist y retorna sus bytes."""
    if visit.reporte_sunkist is None:
        raise ValueError("La visita no contiene un reporte Sunkist para generar PDF")

    rep = visit.reporte_sunkist
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    c.setTitle(f"Reporte Sunkist {report_number or rep.numero or visit.id}")

    y = _draw_header(c, visit, rep, report_number)
    y = _draw_metadata(c, visit, rep, y)
    y = _draw_text_block(c, "Motivo visita:", rep.motivo_visita or visit.motivo or "-", y)
    y = _draw_text_block(c, "Trabajo realizado:", rep.trabajo_realizado or "-", y)
    y = _draw_text_block(c, "Repuestos provistos:", rep.repuestos_provistos or "-", y)
    y = _draw_inspection_table(
        c,
        "Inspección de los ítems responsabilidad de la Empresa",
        "Trabajos que deben realizar",
        _format_template_rows(SUNKIST_EMPRESA_TEMPLATE, rep.items_cliente),
        y,
    )
    y = _draw_inspection_table(
        c,
        "Inspección de los ítems responsabilidad de Sunkist",
        "Trabajos pendientes",
        _format_template_rows(SUNKIST_PROPIA_TEMPLATE, rep.items_sunkist),
        y,
    )
    y = _draw_muestreo_table(c, rep, y)
    _draw_signature_footer(c, rep, y)

    c.showPage()
    c.save()
    return buffer.getvalue()


def save_sunkist_visit_pdf(
    visit: Visita,
    report_number: str = "",
    output_dir: Path | str | None = None,
) -> Path:
    """Guarda en disco el PDF generado de una visita Sunkist y retorna su ruta."""
    target_dir = Path(output_dir or PDF_STORAGE_DIR)
    target_dir.mkdir(parents=True, exist_ok=True)

    rep = visit.reporte_sunkist
    num_str = str(report_number or (rep.numero if rep else "") or visit.id)
    fecha_str = str(visit.fecha or datetime.now().strftime("%Y-%m-%d")).split("T")[0][:10]
    empaque_name = visit.empaque.nombre if visit.empaque else "Empaque"
    clean_emp = re.sub(r"[^a-zA-Z0-9_-]", "_", empaque_name)[:20]

    filepath = target_dir / f"Reporte_Sunkist_{num_str}_{clean_emp}_{fecha_str}.pdf"
    filepath.write_bytes(generate_sunkist_pdf(visit, report_number))
    return filepath
