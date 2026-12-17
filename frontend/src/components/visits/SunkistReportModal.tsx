/**
 * SunkistReportModal Component
 * Displays the formal Sunkist technical service report summary with PDF print/download.
 */

import React from 'react';
import {
  Car,
  CheckCircle,
  Clock,
  Cpu,
  Download,
  MapPin,
  PhoneOutgoing,
  Printer,
  User,
  X,
} from 'lucide-react';
import {
  DEFAULT_SUNKIST_TEMPLATE,
  SunkistChecklistTemplateItem,
  Visita,
} from '../../types/domain';
import {
  downloadSunkistPDF,
  generateSunkistPDF,
  mapVisitaToSunkistDTO,
} from '../../utils/sunkistPdfGenerator';
import { isNativeApp } from '../../platform/nativePlatform';
import { exportFileNativeSafely } from '../../platform/nativeFileExport';

interface SunkistReportModalProps {
  visita: Visita | null;
  isOpen: boolean;
  onClose: () => void;
}

const formatTime = (timeStr?: string): string => {
  if (!timeStr) return '';
  if (timeStr.includes('T')) return timeStr.split('T')[1].substring(0, 5);
  return timeStr.substring(0, 5);
};

function ChecklistTable({
  title,
  colTitle,
  items,
  values,
}: {
  title: string;
  colTitle: string;
  items: SunkistChecklistTemplateItem[];
  values: object;
}) {
  const map = values as Record<string, boolean | string>;
  return (
    <div>
      <div className="font-bold text-slate-700 text-xs mb-1.5">{title}</div>
      <div className="overflow-x-auto border border-slate-200 rounded-xl">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-100 text-slate-600 font-semibold border-b border-slate-200">
            <tr>
              <th className="p-2.5">Ítem</th>
              <th className="p-2.5 text-center w-14">OK</th>
              <th className="p-2.5">{colTitle}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {items.map((item) => {
              const isOk = Boolean(map[item.campo_ok]);
              const obs = String(map[item.campo] || '');
              return (
                <tr key={item.campo}>
                  <td className="p-2.5">
                    <span className="font-semibold text-slate-900">{item.nombre}</span>
                    {item.descripcion && (
                      <span className="text-slate-500"> — {item.descripcion}</span>
                    )}
                  </td>
                  <td className="p-2.5 text-center font-bold">
                    {isOk ? (
                      <span className="text-blue-700">OK</span>
                    ) : (
                      <span className="text-slate-300">-</span>
                    )}
                  </td>
                  <td className="p-2.5 text-slate-700">{obs || '-'}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export const SunkistReportModal: React.FC<SunkistReportModalProps> = ({
  visita,
  isOpen,
  onClose,
}) => {
  if (!isOpen || !visita || !visita.reporte_sunkist) return null;

  const rep = visita.reporte_sunkist;
  const { empaque, tecnicos } = visita;

  const handlePrint = () => {
    const dto = mapVisitaToSunkistDTO(visita);
    if (!dto) return;
    const doc = generateSunkistPDF(
      dto,
      empaque?.nombre || '',
      tecnicos.map((t) => t.nombre)
    );
    if (isNativeApp()) {
      exportFileNativeSafely(doc.output('blob'), `Reporte_Sunkist_${rep.numero}.pdf`, {
        persist: false,
        dialogTitle: 'Abrir o imprimir reporte con...',
      });
      return;
    }
    doc.autoPrint();
    window.open(doc.output('bloburl'), '_blank');
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6 bg-black/70 backdrop-blur-xs">
      <div
        id="modal-sunkist-report"
        className="bg-white text-slate-900 rounded-3xl w-full max-w-3xl max-h-[92vh] flex flex-col shadow-2xl overflow-hidden animate-in fade-in zoom-in-95"
      >
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 bg-slate-50 flex-shrink-0">
          <div className="flex items-center gap-2">
            <span className="px-2.5 py-1 bg-blue-100 text-blue-800 rounded-lg font-mono text-xs font-bold">
              Reporte Sunkist
            </span>
            {visita.asistencia_remota && (
              <span className="px-2.5 py-1 bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold">
                Asistencia remota
              </span>
            )}
            {visita.estado_sincronizacion === 'synced' ? (
              <span className="flex items-center gap-1 text-emerald-700 text-xs font-semibold">
                <CheckCircle className="w-3.5 h-3.5" /> Sincronizado
              </span>
            ) : (
              <span className="flex items-center gap-1 text-amber-600 text-xs font-semibold">
                <Clock className="w-3.5 h-3.5" /> Local / Pendiente
              </span>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-xl text-slate-400 hover:text-slate-700 hover:bg-slate-200 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-6 sm:p-8 space-y-4 text-xs">
          <div className="flex flex-col sm:flex-row justify-between items-start border-b border-slate-200 pb-4">
            <div>
              <h1 className="text-xl font-bold tracking-tight text-slate-900">
                Reporte de Servicio Sunkist
              </h1>
            </div>
            <div className="text-right mt-2 sm:mt-0 text-xs text-slate-600">
              <div>
                <strong>Fecha:</strong> {new Date(visita.fecha).toLocaleDateString()}
              </div>
              <div>
                <strong>N°:</strong> {rep.numero}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 p-4 bg-slate-50 rounded-2xl border border-slate-100">
            <div>
              <div className="text-slate-500 font-semibold mb-1 flex items-center gap-1">
                <MapPin className="w-3.5 h-3.5 text-blue-600" /> Empresa
              </div>
              <div className="font-bold text-slate-900">
                {empaque.nombre} <span className="text-slate-600">({empaque.ubicacion})</span>
              </div>
              <div className="text-slate-500 font-semibold mb-1 mt-2 flex items-center gap-1">
                <PhoneOutgoing className="w-3.5 h-3.5 text-blue-600" /> Llamó / Operador
              </div>
              <div className="font-bold text-slate-900">
                {rep.llamo || '-'} / {rep.operador || '-'}
              </div>
            </div>
            <div>
              <div className="text-slate-500 font-semibold mb-1 flex items-center gap-1">
                <User className="w-3.5 h-3.5 text-blue-600" /> Técnico
              </div>
              <div className="font-bold text-slate-900">
                {tecnicos.map((t) => t.nombre).join(', ')}
              </div>
              <div className="text-slate-500 font-semibold mb-1 mt-2 flex items-center gap-1">
                <Car className="w-3.5 h-3.5 text-blue-600" /> Vehículo
              </div>
              <div className="font-bold text-slate-900">{visita.vehiculo}</div>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-3 bg-blue-50/70 border border-blue-100 rounded-2xl">
            <div>
              <span className="text-slate-500 block text-[10px] uppercase font-bold">Máquina</span>
              <span className="font-semibold text-blue-950 flex items-center gap-1">
                {rep.ubicacion_maquina || '-'} {rep.tipo_maquina || '-'}</span>
            </div>
            <div>
              <span className="text-slate-500 block text-[10px] uppercase font-bold">L / D / Modo</span>
              <span className="font-semibold text-blue-950 font-mono">
                L:{rep.L ?? '-'} · D:{rep.D ?? '-'} · {rep.w_o_p || '-'}
              </span>
            </div>
            <div>
              <span className="text-slate-500 block text-[10px] uppercase font-bold">Horarios</span>
              <span className="font-semibold text-blue-950">
                {formatTime(rep.hora_inicio)} a {formatTime(rep.hora_fin)}{' '}
                {rep.fuera_de_hora && '(Fuera de hora)'}
              </span>
              <span className="block text-[10px] text-slate-600">
                Llamada: {formatTime(rep.hora_llamada)}
              </span>
            </div>
            <div>
              <span className="text-slate-500 block text-[10px] uppercase font-bold">Tiempos (hs)</span>
              <span className="font-semibold text-blue-950">
                Servicio: {rep.tiempo_servicio} h - Viaje: {rep.tiempo_viaje} h
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl">
              <div className="font-bold text-slate-700 mb-1">Motivo visita</div>
              <div className="text-slate-800 whitespace-pre-wrap">{rep.motivo_visita || '-'}</div>
            </div>
            <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl">
              <div className="font-bold text-slate-700 mb-1">Trabajo realizado</div>
              <div className="text-slate-800 whitespace-pre-wrap">{rep.trabajo_realizado || '-'}</div>
            </div>
            <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl">
              <div className="font-bold text-slate-700 mb-1">Repuestos provistos</div>
              <div className="text-slate-800 whitespace-pre-wrap">{rep.repuestos_provistos || '-'}</div>
            </div>
          </div>

          <ChecklistTable
            title="Inspección de los ítems responsabilidad de la Empresa"
            colTitle="Trabajos que deben realizar"
            items={DEFAULT_SUNKIST_TEMPLATE.empresa}
            values={rep.items_cliente}
          />

          <ChecklistTable
            title="Inspección de los ítems responsabilidad de Sunkist"
            colTitle="Trabajos pendientes"
            items={DEFAULT_SUNKIST_TEMPLATE.sunkist}
            values={rep.items_sunkist}
          />

          <div>
            <div className="font-bold text-slate-700 text-xs mb-1.5">Muestreo de Frutas</div>
            <div className="overflow-x-auto border border-slate-200 rounded-xl">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-100 text-slate-600 font-semibold border-b border-slate-200">
                  <tr>
                    <th className="p-2.5">Tipo</th>
                    <th className="p-2.5 text-center">Cant.</th>
                    <th className="p-2.5 text-center">Bien</th>
                    <th className="p-2.5 text-center">Mal</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {rep.muestreos.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="p-4 text-center text-slate-400 italic">
                        Sin muestreos registrados.
                      </td>
                    </tr>
                  ) : (
                    rep.muestreos.map((m) => (
                      <tr key={m.orden}>
                        <td className="p-2.5 font-medium">{m.tipo || '-'}</td>
                        <td className="p-2.5 text-center font-mono">{m.cantidad}</td>
                        <td className="p-2.5 text-center font-mono text-emerald-700">{m.bien}</td>
                        <td className="p-2.5 text-center font-mono text-rose-700">{m.mal}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>

          <div className="pt-4 border-t border-slate-200 grid grid-cols-2 gap-6 text-xs text-center">
            <div>
              <div className="h-16 border-b border-slate-300 flex items-end justify-center pb-1">
                <span className="font-serif italic text-slate-600">
                  {tecnicos.map((t) => t.nombre).join(', ')}
                </span>
              </div>
              <div className="mt-1 font-bold text-slate-800">Firma Técnico(s)</div>
            </div>
            <div>
              <div className="h-16 border-b border-slate-300 flex items-end justify-center pb-1">
                {rep.firma_cliente ? (
                  <img
                    src={rep.firma_cliente}
                    alt="Firma cliente"
                    className="max-h-14 object-contain mx-auto"
                  />
                ) : (
                  <span className="font-serif italic text-slate-600">{rep.nombre_cliente}</span>
                )}
              </div>
              <div className="mt-1 font-bold text-slate-800">Aclaración: {rep.nombre_cliente}</div>
            </div>
          </div>
        </div>

        <div className="px-6 py-4 bg-slate-50 border-t border-slate-200 flex items-center justify-between flex-shrink-0">
          <button
            type="button"
            onClick={handlePrint}
            className="flex items-center gap-1.5 px-4 py-2 bg-slate-200 hover:bg-slate-300 text-slate-800 rounded-xl text-xs font-bold transition"
          >
            <Printer className="w-4 h-4" /> Imprimir Reporte
          </button>
          <button
            type="button"
            onClick={() => downloadSunkistPDF(visita)}
            className="flex items-center gap-1.5 px-3.5 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-xs font-bold transition shadow-xs"
          >
            <Download className="w-4 h-4" /> Descargar PDF
          </button>
          <button
            type="button"
            onClick={onClose}
            className="px-6 py-2 bg-slate-800 hover:bg-slate-900 text-white font-bold rounded-xl text-xs transition shadow-xs"
          >
            Cerrar
          </button>
        </div>
      </div>
    </div>
  );
};
