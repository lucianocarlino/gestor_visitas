/**
 * Schedule overlap validation and remote-assistance helpers for VisitForm.
 */

import type { Empaque, Tecnico, Visita } from '../types/domain';
import type { PendingVisitItem } from '../services/offlineSync';

export function parseTimeToMinutes(raw?: string | null): number | null {
  if (!raw) return null;
  const trimmed = raw.trim();
  if (!trimmed) return null;
  const timePart = trimmed.includes('T')
    ? trimmed.split('T')[1]
    : trimmed.includes(' ')
    ? trimmed.split(' ')[1]
    : trimmed;
  const match = timePart.match(/^(\d{1,2}):(\d{2})/);
  if (!match) return null;
  const hours = Number(match[1]);
  const minutes = Number(match[2]);
  if (isNaN(hours) || isNaN(minutes) || hours < 0 || hours > 23 || minutes < 0 || minutes > 59) {
    return null;
  }
  return hours * 60 + minutes;
}

export function formatMinutesHHMM(totalMinutes: number): string {
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  return `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}`;
}

export function extractLocalDateKey(raw?: string | null): string {
  if (raw) {
    const trimmed = raw.trim();
    const datePrefix = trimmed.match(/^(\d{4}-\d{2}-\d{2})/);
    if (datePrefix && !trimmed.endsWith('Z')) {
      return datePrefix[1];
    }
  }
  const dt = raw ? new Date(raw) : new Date();
  if (isNaN(dt.getTime())) {
    return extractLocalDateKey();
  }
  const year = dt.getFullYear();
  const month = String(dt.getMonth() + 1).padStart(2, '0');
  const day = String(dt.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

function formatDateKeyAR(dateKey: string): string {
  const [y, m, d] = dateKey.split('-');
  return y && m && d ? `${d}/${m}/${y}` : dateKey;
}

export function appendRemoteAssistanceNote(text: string, isRemote: boolean): string {
  const cleaned = text.trim();
  if (!isRemote) return cleaned;
  if (/asistencia remota/i.test(cleaned)) return cleaned;
  return cleaned ? `${cleaned}\nAsistencia remota.` : 'Asistencia remota.';
}

export interface ScheduleValidationParams {
  fecha?: string;
  horaInicio: string;
  horaFin: string;
  tecnicoIds: string[];
  existingVisits: Visita[];
  pendingOfflineVisits: PendingVisitItem[];
  tecnicos: Tecnico[];
  empaques: Empaque[];
  excludeVisitId?: string;
}

function findOverlapInExistingVisits(
  params: ScheduleValidationParams,
  targetDateKey: string,
  startMin: number,
  endMin: number
): string | null {
  const selectedSet = new Set(params.tecnicoIds);
  for (const visit of params.existingVisits) {
    if (params.excludeVisitId && visit.id === params.excludeVisitId) continue;
    if (extractLocalDateKey(visit.fecha) !== targetDateKey) continue;
    const shared = visit.tecnicos.filter((t) => selectedSet.has(t.id));
    if (shared.length === 0) continue;
    const report = visit.reporte || visit.reporte_sunkist;
    const exStart = parseTimeToMinutes(report?.hora_inicio);
    const exEnd = parseTimeToMinutes(report?.hora_fin);
    if (exStart === null || exEnd === null) continue;
    if (startMin < exEnd && endMin > exStart) {
      const names = shared.map((t) => t.nombre).join(', ');
      const empaqueName = visit.empaque?.nombre || 'otro empaque';
      return (
        `Superposición horaria: ${names} ya tiene una visita el ${formatDateKeyAR(targetDateKey)} ` +
        `de ${formatMinutesHHMM(exStart)} a ${formatMinutesHHMM(exEnd)} (${empaqueName}).`
      );
    }
  }
  return null;
}

function findOverlapInPendingOffline(
  params: ScheduleValidationParams,
  targetDateKey: string,
  startMin: number,
  endMin: number
): string | null {
  const selectedSet = new Set(params.tecnicoIds);
  for (const item of params.pendingOfflineVisits) {
    const pending = item.dto;
    if (params.excludeVisitId && (item.id === params.excludeVisitId || pending.id === params.excludeVisitId)) {
      continue;
    }
    if (extractLocalDateKey(pending.fecha || item.timestamp) !== targetDateKey) continue;
    const sharedIds = (pending.tecnico_ids || []).filter((id) => selectedSet.has(id));
    if (sharedIds.length === 0) continue;
    const pStart = parseTimeToMinutes(pending.hora_inicio);
    const pEnd = parseTimeToMinutes(pending.hora_fin);
    if (pStart === null || pEnd === null) continue;
    if (startMin < pEnd && endMin > pStart) {
      const names = sharedIds
        .map((id) => params.tecnicos.find((t) => t.id === id)?.nombre || id)
        .join(', ');
      const empaqueName =
        params.empaques.find((e) => e.id === pending.empaque_id)?.nombre || 'empaque asignado';
      return (
        `Superposición horaria (visita offline pendiente): ${names} ya tiene una visita el ` +
        `${formatDateKeyAR(targetDateKey)} de ${formatMinutesHHMM(pStart)} a ${formatMinutesHHMM(pEnd)} (${empaqueName}).`
      );
    }
  }
  return null;
}

export function findVisitScheduleError(params: ScheduleValidationParams): string | null {
  const startMin = parseTimeToMinutes(params.horaInicio);
  const endMin = parseTimeToMinutes(params.horaFin);
  if (startMin === null || endMin === null) return null;

  if (endMin <= startMin) {
    return `Horario inválido: la hora de fin (${params.horaFin}) debe ser posterior a la hora de inicio (${params.horaInicio}).`;
  }
  if (params.tecnicoIds.length === 0) return null;

  const targetDateKey = extractLocalDateKey(params.fecha);
  return (
    findOverlapInExistingVisits(params, targetDateKey, startMin, endMin) ||
    findOverlapInPendingOffline(params, targetDateKey, startMin, endMin)
  );
}
