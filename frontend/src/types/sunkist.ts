/**
 * Sunkist & Calibradores domain types, templates, and factory helpers
 */

import type { Banco, Vehiculo } from './domain';

export type TipoReporte = 'sinclair' | 'sunkist';
export type MarcaCalibrador = 'Sunkist' | 'Tomra' | 'Reemoon';
export type ModoCalibradorSunkist = 'W' | 'P';

export const STANDARD_CALIBRADOR_LINES = [1, 2, 4, 6] as const;

export interface CalibradorBase {
  id: string;
  sistema_calibrador_id: string;
  marca: MarcaCalibrador;
  fecha_instalacion?: string | null;
  lineas: number;
}

export interface CalibradorSunkist extends CalibradorBase {
  marca: 'Sunkist';
  tipo_maquina?: string | null;
  D?: number | null;
  w_o_p?: ModoCalibradorSunkist | null;
}

export interface CalibradorTomra extends CalibradorBase {
  marca: 'Tomra';
}

export interface CalibradorReemoon extends CalibradorBase {
  marca: 'Reemoon';
}

export type Calibrador = CalibradorSunkist | CalibradorTomra | CalibradorReemoon;

export interface CalibradorInput {
  id?: string;
  marca: MarcaCalibrador;
  fecha_instalacion?: string | null;
  lineas: number;
  tipo_maquina?: string | null;
  D?: number | null;
  w_o_p?: ModoCalibradorSunkist | null;
}

export interface CalibradorCreateRequest extends CalibradorInput {
  sistema_calibrador_id: string;
}

export interface CalibradorUpdateRequest {
  marca?: MarcaCalibrador;
  sistema_calibrador_id?: string;
  fecha_instalacion?: string | null;
  lineas?: number;
  tipo_maquina?: string | null;
  D?: number | null;
  w_o_p?: ModoCalibradorSunkist | null;
}

export interface SistemaCalibrador {
  id: string;
  empaque_id: string;
  ubicacion: string;
  lineas: number;
  calibradores: Calibrador[];
}

export interface SistemaCalibradorInput {
  id?: string;
  ubicacion: string;
  calibradores: CalibradorInput[];
}

export interface SistemaCalibradorCreateRequest extends SistemaCalibradorInput {
  empaque_id: string;
}

export interface SistemaCalibradorUpdateRequest {
  empaque_id?: string;
  ubicacion?: string;
  calibradores?: CalibradorInput[];
}

export interface SunkistSistemaSummary {
  L: number;
  D: number | null;
  w_o_p: ModoCalibradorSunkist | null;
  tipo_maquina: string;
  sunkistCount: number;
  sunkistBreakdown: string;
}

export function summarizeSunkistSistema(sistema: SistemaCalibrador): SunkistSistemaSummary {
  const sunkistCals = sistema.calibradores.filter(
    (c): c is CalibradorSunkist => c.marca === 'Sunkist'
  );
  const totalL = sunkistCals.reduce((sum, c) => sum + (Number(c.lineas) || 0), 0);
  const sharedD = sunkistCals.find((c) => c.D != null)?.D ?? null;
  const sharedWoP = sunkistCals.find((c) => c.w_o_p != null)?.w_o_p ?? null;
  const uniqueTipos = Array.from(
    new Set(
      sunkistCals
        .map((c) => (c.tipo_maquina || '').trim())
        .filter((t) => t.length > 0)
    )
  );
  const breakdown =
    sunkistCals.length > 1
      ? `${sunkistCals.map((c) => `${c.lineas} L`).join(' + ')} = ${totalL} L`
      : '';
  return {
    L: totalL,
    D: sharedD,
    w_o_p: sharedWoP,
    tipo_maquina: uniqueTipos.join(' / '),
    sunkistCount: sunkistCals.length,
    sunkistBreakdown: breakdown,
  };
}

export interface ItemsClienteSunkist {
  eyectores_ok: boolean;
  eyectores: string;
  solenoides_ok: boolean;
  solenoides: string;
  orientadores_camaras_ok: boolean;
  orientadores_camaras: string;
  orientadores_primarios_ok: boolean;
  orientadores_primarios: string;
  polines_ok: boolean;
  polines: string;
  cadena_conveyor_ok: boolean;
  cadena_conveyor: string;
  cadena_conductora_ok: boolean;
  cadena_conductora: string;
  sensor_cadena_ok: boolean;
  sensor_cadena: string;
  limpiador_polines_ok: boolean;
  limpiador_polines: string;
  limpieza_ok: boolean;
  limpieza: string;
  disponibilidad_repuestos_ok: boolean;
  disponibilidad_repuestos: string;
}

export interface ItemsSunkist {
  balance_lineas_ok: boolean;
  balance_lineas: string;
  limpieza_opticas_ok: boolean;
  limpieza_opticas: string;
  limpieza_computadoras_ok: boolean;
  limpieza_computadoras: string;
  paneles_led_ok: boolean;
  paneles_led: string;
  backup_ok: boolean;
  backup: string;
}

export interface MuestreoFrutaSunkistInput {
  orden?: number;
  tipo: string;
  cantidad: number;
  bien: number;
  mal: number;
}

export interface MuestreoFrutaSunkist {
  orden: number;
  tipo: string;
  cantidad: number;
  bien: number;
  mal: number;
}

export interface ReporteSunkist {
  id: string;
  sistema_calibrador_id?: string | null;
  numero: string;
  psr: string;
  hora_llamada: string;
  hora_inicio: string;
  hora_fin: string;
  fuera_de_hora: boolean;
  asistencia_remota?: boolean;
  tiempo_servicio: number;
  tiempo_viaje: number;
  ubicacion_maquina: string;
  tipo_maquina: string;
  L?: number | null;
  D?: number | null;
  w_o_p?: ModoCalibradorSunkist | null;
  llamo: string;
  operador: string;
  motivo_visita: string;
  trabajo_realizado: string;
  repuestos_provistos: string;
  items_cliente: ItemsClienteSunkist;
  items_sunkist: ItemsSunkist;
  muestreos: MuestreoFrutaSunkist[];
  firma_cliente?: string | null;
  nombre_cliente: string;
  created_at?: string | null;
}

export interface CreateSunkistVisitDTO {
  tipo_reporte: 'sunkist';
  id?: string;
  fecha?: string;
  vehiculo: Vehiculo;
  empaque_id: string;
  tecnico_ids: string[];
  solicitado_por: string;
  motivo: string;
  sistema_calibrador_id: string;
  numero?: string;
  psr: string;
  hora_llamada: string;
  hora_inicio: string;
  hora_fin: string;
  fuera_de_hora: boolean;
  asistencia_remota?: boolean;
  tiempo_servicio: number;
  tiempo_viaje: number;
  ubicacion_maquina?: string;
  tipo_maquina?: string;
  L?: number | null;
  D?: number | null;
  w_o_p?: ModoCalibradorSunkist | null;
  llamo?: string;
  operador: string;
  motivo_visita?: string;
  trabajo_realizado: string;
  repuestos_provistos: string;
  items_cliente: ItemsClienteSunkist;
  items_sunkist: ItemsSunkist;
  muestreos: MuestreoFrutaSunkistInput[];
  firma_cliente: string;
  nombre_cliente: string;
}

export interface SunkistChecklistTemplateItem {
  campo: string;
  campo_ok: string;
  orden: number;
  nombre: string;
  descripcion: string;
}

export interface SunkistChecklistTemplateResponse {
  psr_default: string;
  empresa: SunkistChecklistTemplateItem[];
  sunkist: SunkistChecklistTemplateItem[];
}

export interface EmpaqueReportOptionsResponse {
  empaque_id: string;
  empaque_nombre: string;
  tiene_sinclair: boolean;
  tipos_reporte_disponibles: TipoReporte[];
  marcas_calibradores_disponibles: MarcaCalibrador[];
  bancos: Banco[];
  sistemas_calibradores: SistemaCalibrador[];
  sistemas_por_marca: Record<string, SistemaCalibrador[]>;
}

export const DEFAULT_SUNKIST_TEMPLATE: SunkistChecklistTemplateResponse = {
  psr_default: 'TUC',
  empresa: [
    { campo: 'eyectores', campo_ok: 'eyectores_ok', orden: 1, nombre: 'EYECTORES', descripcion: 'Faltantes, rotos' },
    { campo: 'solenoides', campo_ok: 'solenoides_ok', orden: 2, nombre: 'SOLENOIDES', descripcion: 'Ubicación, prueba, eyección suave, estado.' },
    { campo: 'orientadores_camaras', campo_ok: 'orientadores_camaras_ok', orden: 3, nombre: 'ORIENTADORES BAJO CÁMARA', descripcion: 'Correas, tensas, faltantes, resbalan' },
    { campo: 'orientadores_primarios', campo_ok: 'orientadores_primarios_ok', orden: 4, nombre: 'ORIENTADORES PRIMARIOS', descripcion: 'Funcionan, inicio y final correctos' },
    { campo: 'polines', campo_ok: 'polines_ok', orden: 5, nombre: 'POLINES', descripcion: 'Giran correctamente, limpios, rotos, secos.' },
    { campo: 'cadena_conveyor', campo_ok: 'cadena_conveyor_ok', orden: 6, nombre: 'CADENA CONVEYOR', descripcion: 'Lubricación, tensión, condición, alineada' },
    { campo: 'cadena_conductora', campo_ok: 'cadena_conductora_ok', orden: 7, nombre: 'CADENA CONDUCTORA', descripcion: 'Lubricación, tensión, alineada, dientes' },
    { campo: 'sensor_cadena', campo_ok: 'sensor_cadena_ok', orden: 8, nombre: 'SENSOR DE CADENA', descripcion: 'Limpio, LED destella, ejes faltantes, torcidos' },
    { campo: 'limpiador_polines', campo_ok: 'limpiador_polines_ok', orden: 9, nombre: 'LIMPIADOR DE POLINES', descripcion: 'Zapatas gastadas, partes flojas' },
    { campo: 'limpieza', campo_ok: 'limpieza_ok', orden: 10, nombre: 'LIMPIEZA', descripcion: 'Tableros, óptica inferior, polarizadores, guardas bajo óptica' },
    { campo: 'disponibilidad_repuestos', campo_ok: 'disponibilidad_repuestos_ok', orden: 11, nombre: 'DISPONIBILIDAD DE PARTES DE REPUESTOS', descripcion: '' },
  ],
  sunkist: [
    { campo: 'balance_lineas', campo_ok: 'balance_lineas_ok', orden: 1, nombre: 'BALANCE DE LÍNEAS', descripcion: '+/- 10%' },
    { campo: 'limpieza_opticas', campo_ok: 'limpieza_opticas_ok', orden: 2, nombre: 'LIMPIEZA', descripcion: 'Interna de ópticas y lentes' },
    { campo: 'limpieza_computadoras', campo_ok: 'limpieza_computadoras_ok', orden: 3, nombre: 'LIMPIEZA', descripcion: 'Computadoras, monitor, impresora.' },
    { campo: 'paneles_led', campo_ok: 'paneles_led_ok', orden: 4, nombre: 'PANELES DE LED', descripcion: 'Iluminación, coloración de polarizadores, limpieza' },
    { campo: 'backup', campo_ok: 'backup_ok', orden: 5, nombre: 'ARCHIVO Y BACKUP BASE DE DATOS', descripcion: '' },
  ],
};

export function createDefaultItemsCliente(): ItemsClienteSunkist {
  return {
    eyectores_ok: false,
    eyectores: '',
    solenoides_ok: false,
    solenoides: '',
    orientadores_camaras_ok: false,
    orientadores_camaras: '',
    orientadores_primarios_ok: false,
    orientadores_primarios: '',
    polines_ok: false,
    polines: '',
    cadena_conveyor_ok: false,
    cadena_conveyor: '',
    cadena_conductora_ok: false,
    cadena_conductora: '',
    sensor_cadena_ok: false,
    sensor_cadena: '',
    limpiador_polines_ok: false,
    limpiador_polines: '',
    limpieza_ok: false,
    limpieza: '',
    disponibilidad_repuestos_ok: false,
    disponibilidad_repuestos: '',
  };
}

export function createDefaultItemsSunkist(): ItemsSunkist {
  return {
    balance_lineas_ok: false,
    balance_lineas: '',
    limpieza_opticas_ok: false,
    limpieza_opticas: '',
    limpieza_computadoras_ok: false,
    limpieza_computadoras: '',
    paneles_led_ok: false,
    paneles_led: '',
    backup_ok: false,
    backup: '',
  };
}

export function createDefaultMuestreos(): MuestreoFrutaSunkistInput[] {
  return [];
}
