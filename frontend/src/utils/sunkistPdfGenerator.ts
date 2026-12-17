/**
 * Sunkist Service Report PDF Generator
 * Replicates the layout of Reportes_Sunkist.html in A4 jsPDF format.
 */

import jsPDF from 'jspdf';
import { isNativeApp } from '../platform/nativePlatform';
import { exportFileNativeSafely } from '../platform/nativeFileExport';
import {
  CreateSunkistVisitDTO,
  DEFAULT_SUNKIST_TEMPLATE,
  ItemsClienteSunkist,
  ItemsSunkist,
  Visita,
} from '../types/domain';

const PAGE_X = 10;
const PAGE_W = 190;

function formatTime24(val?: string): string {
  if (!val) return '';
  if (val.includes('T')) return val.split('T')[1].slice(0, 5);
  return val.slice(0, 5);
}

function formatDateAR(val?: string): string {
  const src = val ? val.split('T')[0] : new Date().toISOString().split('T')[0];
  const parts = src.split('-');
  if (parts.length === 3 && parts[0].length === 4) {
    return `${parts[2]}/${parts[1]}/${parts[0]}`;
  }
  return src;
}

function drawMetricCell(
  doc: jsPDF,
  label: string,
  value: string,
  x: number,
  y: number,
  width: number
): void {
  doc.setFont('helvetica', 'normal');
  doc.setFontSize(7);
  doc.text(label, x + width / 2, y, { align: 'center' });
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(7.5);
  doc.text(value, x + width / 2, y + 4.3, { align: 'center' });
  doc.setLineWidth(0.2);
  doc.line(x + 1, y + 5.5, x + width - 1, y + 5.5);
  doc.setFont('helvetica', 'normal');
}

function drawMachineSpecGrid(
  doc: jsPDF,
  dto: CreateSunkistVisitDTO,
  xStart: number,
  yStart: number,
  boxH: number
): void {
  const cells = [
    { lbl: 'L', w: 8, active: false },
    { lbl: dto.L != null ? String(dto.L) : '', w: 12, active: false },
    { lbl: 'D', w: 8, active: false },
    { lbl: dto.D != null ? String(dto.D) : '', w: 12, active: false },
    { lbl: 'W', w: 11, active: dto.w_o_p === 'W' },
    { lbl: 'P', w: 11, active: dto.w_o_p === 'P' },
  ];
  let cx = xStart;
  doc.setLineWidth(0.25);
  doc.setFontSize(7.5);
  cells.forEach((cell) => {
    if (cell.active) {
      doc.setFillColor(200, 200, 200);
      doc.rect(cx, yStart, cell.w, boxH, 'FD');
      doc.setFont('helvetica', 'bold');
    } else {
      doc.rect(cx, yStart, cell.w, boxH);
      doc.setFont('helvetica', 'normal');
    }
    doc.setTextColor(0, 0, 0);
    doc.text(cell.lbl, cx + cell.w / 2, yStart + boxH * 0.68, { align: 'center' });
    cx += cell.w;
  });
  doc.setFont('helvetica', 'normal');
}

function drawHeaderSection(doc: jsPDF, dto: CreateSunkistVisitDTO, yStart: number): number {
  const headerH = 24;
  const titleW = 90;
  const psrW = 38;
  const rightW = PAGE_W - titleW - psrW;

  // Title box (thick border like .tit in HTML)
  doc.setLineWidth(0.6);
  doc.rect(PAGE_X, yStart, titleW, headerH);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(12);
  doc.text('Sunkist Growers, Inc.', PAGE_X + titleW / 2, yStart + 6, { align: 'center' });
  doc.setFontSize(9);
  doc.text('Research & Technical Service', PAGE_X + titleW / 2, yStart + 11, { align: 'center' });
  doc.setFontSize(7.5);
  const subtitle = doc.splitTextToSize(
    'Reporte de servicio - Control mecánico – Control óptico y Stock de repuestos',
    titleW - 6
  );
  doc.text(subtitle, PAGE_X + titleW / 2, yStart + 16, { align: 'center' });

  // PSR / N° / Fecha block
  const psrX = PAGE_X + titleW + 3;
  doc.setLineWidth(0.25);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(10.5);
  doc.text(`PSR ${dto.psr || 'TUC'}`, psrX, yStart + 7);
  doc.setFontSize(8.5);
  const nroLines = doc.splitTextToSize(`N° ${dto.numero || '-'}`, psrW - 5);
  doc.text(nroLines, psrX, yStart + 13);
  doc.setFont('helvetica', 'normal');
  doc.text(formatDateAR(dto.fecha), psrX, yStart + 21);

  // Right metrics: Entrada/Salida and T. Servicio/T. Viaje with value below title
  const rx = PAGE_X + titleW + psrW;
  const colW = rightW / 2;
  drawMetricCell(doc, 'Entrada', formatTime24(dto.hora_inicio) || '-', rx, yStart + 3.5, colW);
  drawMetricCell(doc, 'Salida', formatTime24(dto.hora_fin) || '-', rx + colW, yStart + 3.5, colW);
  drawMetricCell(doc, 'T. Servicio', `${dto.tiempo_servicio} hs`, rx, yStart + 14.5, colW);
  drawMetricCell(doc, 'T. Viaje', `${dto.tiempo_viaje} hs`, rx + colW, yStart + 14.5, colW);

  return yStart + headerH + 4;
}

function drawVisitMetadata(
  doc: jsPDF,
  dto: CreateSunkistVisitDTO,
  empaqueName: string,
  tecnicosNames: string[],
  yStart: number
): number {
  const boxH = 6.5;
  const textY = yStart + 4.5;
  doc.setFontSize(7.5);
  doc.setFont('helvetica', 'normal');

  const maqLabel = dto.ubicacion_maquina
    ? `${dto.tipo_maquina || '-'} (${dto.ubicacion_maquina})`
    : dto.tipo_maquina || '-';
  const empLine = doc.splitTextToSize(`Empresa: ${empaqueName || dto.empaque_id}`, 61)[0] || '';
  const maqLine = doc.splitTextToSize(`Tpo. Máq.: ${maqLabel}`, 61)[0] || '';

  doc.text(empLine, PAGE_X, textY);
  doc.text(maqLine, PAGE_X + 64, textY);
  drawMachineSpecGrid(doc, dto, PAGE_X + 128, yStart, boxH);

  let y = yStart + 10.5;
  doc.text(`Llamó: ${dto.llamo || dto.solicitado_por || '-'}`, PAGE_X, y);
  doc.text(`Operador: ${dto.operador || '-'}`, PAGE_X + 62, y);
  doc.text(`Téc. Sunkist: ${tecnicosNames.join(', ') || '-'}`, PAGE_X + 122, y);
  y += 3.5;

  const drawTextBlock = (label: string, content: string, minH: number) => {
    const lines = doc.splitTextToSize(`${label} ${content || '-'}`, PAGE_W - 4);
    const h = Math.max(minH, lines.length * 3.5 + 3);
    doc.rect(PAGE_X, y, PAGE_W, h);
    doc.text(lines, PAGE_X + 2, y + 4);
    y += h;
  };

  drawTextBlock('Motivo visita:', dto.motivo_visita || dto.motivo, 7);
  drawTextBlock('Trabajo realizado:', dto.trabajo_realizado, 9);
  drawTextBlock('Repuestos provistos:', dto.repuestos_provistos, 8);
  return y + 3;
}

function drawChecklistTable(
  doc: jsPDF,
  title: string,
  colHeader: string,
  rows: { nombre: string; descripcion: string; ok: boolean; obs: string }[],
  yStart: number
): number {
  const okW = 12;
  const obsW = 68;
  const descW = PAGE_W - okW - obsW;
  let y = yStart;

  doc.setFillColor(220, 220, 220);
  doc.rect(PAGE_X, y, descW, 6, 'FD');
  doc.rect(PAGE_X + descW, y, okW, 6, 'FD');
  doc.rect(PAGE_X + descW + okW, y, obsW, 6, 'FD');
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(7);
  doc.text(title, PAGE_X + 2, y + 4.2);
  doc.text('OK', PAGE_X + descW + okW / 2, y + 4.2, { align: 'center' });
  doc.text(colHeader, PAGE_X + descW + okW + 2, y + 4.2);
  y += 6;

  doc.setFont('helvetica', 'normal');
  doc.setFontSize(6.6);
  rows.forEach((row) => {
    const label = row.descripcion ? `${row.nombre}: ${row.descripcion}` : row.nombre;
    const leftLines = doc.splitTextToSize(label, descW - 3);
    const rightLines = doc.splitTextToSize(row.obs || '', obsW - 3);
    const rowH = Math.max(5.5, Math.max(leftLines.length, rightLines.length) * 3.1 + 2.2);

    doc.rect(PAGE_X, y, descW, rowH);
    doc.rect(PAGE_X + descW, y, okW, rowH);
    doc.rect(PAGE_X + descW + okW, y, obsW, rowH);

    doc.text(leftLines, PAGE_X + 1.5, y + 3.6);
    if (row.ok) {
      doc.setFont('helvetica', 'bold');
      doc.text('OK', PAGE_X + descW + okW / 2, y + 3.8, { align: 'center' });
      doc.setFont('helvetica', 'normal');
    }
    if (row.obs) {
      doc.text(rightLines, PAGE_X + descW + okW + 1.5, y + 3.6);
    }
    y += rowH;
  });

  return y;
}

function drawMuestreosRows(doc: jsPDF, dto: CreateSunkistVisitDTO, yStart: number): number {
  let y = yStart;
  doc.setFontSize(6.6);
  if (dto.muestreos.length === 0) {
    doc.rect(PAGE_X, y, PAGE_W, 5.5);
    doc.text(
      'MUESTREO DE FRUTAS   Tipo:                    · Cant.:        · Bien:        · Mal:       ',
      PAGE_X + 1.5,
      y + 3.8
    );
    return y + 9.5;
  }
  dto.muestreos.forEach((m) => {
    const txt = `MUESTREO DE FRUTAS   Tipo: ${m.tipo || '-'} · Cant.: ${m.cantidad} · Bien: ${m.bien} · Mal: ${m.mal}`;
    doc.rect(PAGE_X, y, PAGE_W, 5.5);
    doc.text(txt, PAGE_X + 1.5, y + 3.8);
    y += 5.5;
  });
  return y + 4;
}

function drawSignatureFooter(doc: jsPDF, dto: CreateSunkistVisitDTO, yStart: number): void {
  const y = Math.min(yStart + 4, 265);
  const halfW = PAGE_W / 2;
  if (dto.firma_cliente && dto.firma_cliente.startsWith('data:image/')) {
    try {
      doc.addImage(dto.firma_cliente, 'PNG', PAGE_X + 22, y, 45, 16);
    } catch {
      // ignore invalid image
    }
  }
  doc.setFontSize(8);
  doc.text(dto.nombre_cliente || '', PAGE_X + halfW + halfW / 2, y + 13, { align: 'center' });
  doc.line(PAGE_X + 8, y + 17, PAGE_X + halfW - 8, y + 17);
  doc.line(PAGE_X + halfW + 8, y + 17, PAGE_X + PAGE_W - 8, y + 17);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(7.5);
  doc.text('Firma', PAGE_X + halfW / 2, y + 21, { align: 'center' });
  doc.text('Aclaración', PAGE_X + halfW + halfW / 2, y + 21, { align: 'center' });
}

export function generateSunkistPDF(
  dto: CreateSunkistVisitDTO,
  empaqueName: string = '',
  tecnicosNames: string[] = []
): jsPDF {
  const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' });
  let y = drawHeaderSection(doc, dto, 10);
  y = drawVisitMetadata(doc, dto, empaqueName, tecnicosNames, y);

  const empMap = dto.items_cliente as unknown as Record<string, boolean | string>;
  const empresaRows = DEFAULT_SUNKIST_TEMPLATE.empresa.map((tpl) => ({
    nombre: tpl.nombre,
    descripcion: tpl.descripcion,
    ok: Boolean(empMap[tpl.campo_ok]),
    obs: String(empMap[tpl.campo] || ''),
  }));
  y = drawChecklistTable(
    doc,
    'Inspección de los ítems responsabilidad de la Empresa',
    'Trabajos que deben realizar',
    empresaRows,
    y
  );

  y += 3;
  const sunMap = dto.items_sunkist as unknown as Record<string, boolean | string>;
  const sunkistRows = DEFAULT_SUNKIST_TEMPLATE.sunkist.map((tpl) => ({
    nombre: tpl.nombre,
    descripcion: tpl.descripcion,
    ok: Boolean(sunMap[tpl.campo_ok]),
    obs: String(sunMap[tpl.campo] || ''),
  }));
  y = drawChecklistTable(
    doc,
    'Inspección de los ítems responsabilidad de Sunkist',
    'Trabajos pendientes',
    sunkistRows,
    y
  );

  y = drawMuestreosRows(doc, dto, y);
  drawSignatureFooter(doc, dto, y);
  return doc;
}

export function mapVisitaToSunkistDTO(visita: Visita): CreateSunkistVisitDTO | null {
  const rep = visita.reporte_sunkist;
  if (!rep) return null;
  return {
    tipo_reporte: 'sunkist',
    id: visita.id,
    fecha: visita.fecha,
    vehiculo: visita.vehiculo,
    empaque_id: visita.empaque?.id || '',
    tecnico_ids: visita.tecnicos.map((t) => t.id),
    solicitado_por: visita.solicitado_por,
    motivo: visita.motivo,
    sistema_calibrador_id: rep.sistema_calibrador_id || '',
    numero: rep.numero,
    psr: rep.psr,
    hora_llamada: rep.hora_llamada,
    hora_inicio: rep.hora_inicio,
    hora_fin: rep.hora_fin,
    fuera_de_hora: rep.fuera_de_hora,
    asistencia_remota: Boolean(visita.asistencia_remota),
    tiempo_servicio: rep.tiempo_servicio,
    tiempo_viaje: rep.tiempo_viaje,
    ubicacion_maquina: rep.ubicacion_maquina,
    tipo_maquina: rep.tipo_maquina,
    L: rep.L,
    D: rep.D,
    w_o_p: rep.w_o_p,
    llamo: rep.llamo,
    operador: rep.operador,
    motivo_visita: rep.motivo_visita,
    trabajo_realizado: rep.trabajo_realizado,
    repuestos_provistos: rep.repuestos_provistos,
    items_cliente: rep.items_cliente as ItemsClienteSunkist,
    items_sunkist: rep.items_sunkist as ItemsSunkist,
    muestreos: rep.muestreos,
    firma_cliente: rep.firma_cliente || '',
    nombre_cliente: rep.nombre_cliente,
  };
}

export function downloadSunkistPDF(visita: Visita): void {
  const dto = mapVisitaToSunkistDTO(visita);
  if (!dto) return;
  const tecNames = visita.tecnicos.map((t) => t.nombre);
  const doc = generateSunkistPDF(dto, visita.empaque?.nombre || '', tecNames);
  const fileName = `Reporte_Sunkist_${dto.numero || visita.id}.pdf`;
  if (isNativeApp()) {
    exportFileNativeSafely(doc.output('blob'), fileName, { persist: true });
    return;
  }
  doc.save(fileName);
}
