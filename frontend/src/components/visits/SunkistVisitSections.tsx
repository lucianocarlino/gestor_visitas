/**
 * SunkistVisitSections Component
 * Machine selector (by ubicacion, read-only machine specs), visit details,
 * 1:1 Empresa/Sunkist checklists, and optional fruit sampling rows.
 */

import React from "react";
import { CheckSquare, ClipboardList, Cpu, Plus, Trash2 } from "lucide-react";
import {
  ItemsClienteSunkist,
  ItemsSunkist,
  ModoCalibradorSunkist,
  MuestreoFrutaSunkistInput,
  SistemaCalibrador,
  SunkistChecklistTemplateItem,
  SunkistChecklistTemplateResponse,
  summarizeSunkistSistema,
} from "../../types/domain";
import { sortByLabel } from "../../utils/sortOptions";

interface SunkistVisitSectionsProps {
  sistemas: SistemaCalibrador[];
  selectedSistemaId: string;
  onSelectSistema: (sistemaId: string) => void;
  tipoMaquina: string;
  valorL: string;
  valorD: string;
  modoWoP: ModoCalibradorSunkist | null;
  solicitadoPor: string;
  onSolicitadoPorChange: (val: string) => void;
  operador: string;
  onOperadorChange: (val: string) => void;
  motivo: string;
  onMotivoChange: (val: string) => void;
  trabajoRealizado: string;
  onTrabajoRealizadoChange: (val: string) => void;
  repuestosProvistos: string;
  onRepuestosProvistosChange: (val: string) => void;
  itemsCliente: ItemsClienteSunkist;
  onChangeItemCliente: (
    field: keyof ItemsClienteSunkist,
    value: boolean | string,
  ) => void;
  itemsSunkist: ItemsSunkist;
  onChangeItemSunkist: (
    field: keyof ItemsSunkist,
    value: boolean | string,
  ) => void;
  muestreos: MuestreoFrutaSunkistInput[];
  onChangeMuestreo: (
    index: number,
    field: keyof MuestreoFrutaSunkistInput,
    value: string | number,
  ) => void;
  onAddMuestreo: () => void;
  onRemoveMuestreo: (index: number) => void;
  template: SunkistChecklistTemplateResponse;
  showValidationErrors?: boolean;
}

interface ChecklistSectionProps<T extends object> {
  title: string;
  placeholder: string;
  items: SunkistChecklistTemplateItem[];
  values: T;
  onChange: (field: keyof T, value: boolean | string) => void;
  showValidationErrors?: boolean;
}

const NO_CONTROLADO_VALUE = "No controlado";

function ChecklistSection<T extends object>({
  title,
  placeholder,
  items,
  values,
  onChange,
  showValidationErrors = false,
}: ChecklistSectionProps<T>) {
  const map = values as unknown as Record<string, boolean | string>;

  return (
    <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs space-y-3">
      <div>
        <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
          <CheckSquare className="w-4 h-4 text-blue-600" />
          {title}
        </h3>
        <p className="text-[11px] text-slate-500 mt-0.5">
          Todos los ítems son obligatorios: marque OK, No controlado o indique el
          trabajo pendiente.
        </p>
      </div>
      <div className="divide-y divide-slate-100">
        {items.map((item) => {
          const isOk = Boolean(map[item.campo_ok]);
          const obsVal = String(map[item.campo] || "");
          const isNoControlado =
            !isOk &&
            obsVal.trim().toLowerCase() === NO_CONTROLADO_VALUE.toLowerCase();
          const isInvalid = showValidationErrors && !isOk && !obsVal.trim();

          const handleToggleOk = () => {
            const nextOk = !isOk;
            onChange(item.campo_ok as keyof T, nextOk);
            if (nextOk && isNoControlado) {
              onChange(item.campo as keyof T, "");
            }
          };

          const handleToggleNoControlado = () => {
            if (isNoControlado) {
              onChange(item.campo as keyof T, "");
              return;
            }
            onChange(item.campo_ok as keyof T, false);
            onChange(item.campo as keyof T, NO_CONTROLADO_VALUE);
          };

          return (
            <div
              key={item.campo}
              className="py-2.5 first:pt-0 last:pb-0 space-y-1.5"
            >
              <div className="flex items-center justify-between gap-3">
                <div>
                  <div className="text-xs font-bold text-slate-800">
                    {item.nombre} *
                  </div>
                  {item.descripcion && (
                    <div className="text-[11px] text-slate-500">
                      {item.descripcion}
                    </div>
                  )}
                </div>
                <div className="flex items-center gap-1.5 shrink-0">
                  <button
                    type="button"
                    onClick={handleToggleOk}
                    className={`min-w-[54px] px-3 py-1.5 rounded-lg text-xs font-bold border transition ${
                      isOk
                        ? "bg-blue-600 border-blue-600 text-white shadow-2xs"
                        : isInvalid
                          ? "bg-rose-50 border-rose-400 text-rose-700 hover:bg-rose-100"
                          : "bg-slate-50 border-slate-300 text-slate-600 hover:bg-slate-100"
                    }`}
                  >
                    OK
                  </button>
                  <button
                    type="button"
                    onClick={handleToggleNoControlado}
                    className={`px-2.5 py-1.5 rounded-lg text-xs font-bold border transition ${
                      isNoControlado
                        ? "bg-slate-700 border-slate-700 text-white shadow-2xs"
                        : isInvalid
                          ? "bg-rose-50 border-rose-400 text-rose-700 hover:bg-rose-100"
                          : "bg-slate-50 border-slate-300 text-slate-600 hover:bg-slate-100"
                    }`}
                  >
                    No controlado
                  </button>
                </div>
              </div>
              <input
                type="text"
                value={obsVal}
                readOnly={isNoControlado}
                onChange={(e) => {
                  if (!isNoControlado) {
                    onChange(item.campo as keyof T, e.target.value);
                  }
                }}
                placeholder={
                  isOk
                    ? `${placeholder} (opcional si está OK)`
                    : `${placeholder} (obligatorio si no está OK) *`
                }
                required={!isOk}
                className={`w-full p-2 rounded-lg text-xs focus:ring-2 focus:ring-blue-500 focus:outline-none border ${
                  isNoControlado
                    ? "bg-slate-100 border-slate-200 text-slate-600 font-medium cursor-not-allowed"
                    : isInvalid
                      ? "bg-rose-50/40 border-rose-400 text-slate-900"
                      : "bg-slate-50 border-slate-200 text-slate-900"
                }`}
              />
            </div>
          );
        })}
      </div>
    </div>
  );
}

export const SunkistVisitSections: React.FC<SunkistVisitSectionsProps> = ({
  sistemas,
  selectedSistemaId,
  onSelectSistema,
  tipoMaquina,
  valorL,
  valorD,
  modoWoP,
  solicitadoPor,
  onSolicitadoPorChange,
  operador,
  onOperadorChange,
  motivo,
  onMotivoChange,
  trabajoRealizado,
  onTrabajoRealizadoChange,
  repuestosProvistos,
  onRepuestosProvistosChange,
  itemsCliente,
  onChangeItemCliente,
  itemsSunkist,
  onChangeItemSunkist,
  muestreos,
  onChangeMuestreo,
  onAddMuestreo,
  onRemoveMuestreo,
  template,
  showValidationErrors = false,
}) => {
  const selectedSistema = sistemas.find((s) => s.id === selectedSistemaId);
  const selectedSummary = selectedSistema
    ? summarizeSunkistSistema(selectedSistema)
    : null;
  const modoLabel =
    modoWoP === "W"
      ? "W · Washing (Preselección)"
      : modoWoP === "P"
        ? "P · Packing (Empaque)"
        : "-";

  return (
    <div className="space-y-6">
      {/* 3. Sistema Calibrador Sunkist y Datos de la Visita */}
      <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs space-y-4">
        <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
          <Cpu className="w-4 h-4 text-blue-600" />
          3. Calibrador Sunkist y Datos de visita
        </h3>

        <div className="p-3.5 bg-blue-50/50 border border-blue-200 rounded-xl space-y-3 text-xs">
          <div>
            <label className="block font-semibold text-slate-700 mb-1">
              Ubicación *
            </label>
            {sistemas.length === 0 ? (
              <div className="p-2.5 bg-amber-50 border border-amber-200 rounded-lg text-amber-800 text-xs">
                Este empaque no tiene sistemas con calibradores Sunkist
                registrados. Cárguelos desde Empaques para poder seleccionarlos.
              </div>
            ) : (
              <select
                id="select-sunkist-calibrador"
                value={selectedSistemaId}
                onChange={(e) => onSelectSistema(e.target.value)}
                className="w-full p-2.5 bg-white border border-blue-300 rounded-lg text-slate-900 font-medium focus:ring-2 focus:ring-blue-500 focus:outline-none"
                required
              >
                {sortByLabel(sistemas, (sis) => sis.ubicacion).map((sis) => {
                  const sum = summarizeSunkistSistema(sis);
                  const countText =
                    sum.sunkistCount > 1
                      ? ` (${sum.sunkistCount} máq. Sunkist)`
                      : "";
                  return (
                    <option key={sis.id} value={sis.id}>
                      {sis.ubicacion} — {sum.tipo_maquina || "Sunkist"} · {sum.L} L{countText}
                    </option>
                  );
                })}
              </select>
            )}
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-6 gap-3 items-end">
            <div className="col-span-2">
              <label className="block font-semibold text-slate-600 mb-1">
                Tpo. Máq.
              </label>
              <input
                type="text"
                value={tipoMaquina || "-"}
                readOnly
                className="w-full p-2 bg-slate-100 border border-slate-200 rounded-lg text-slate-700 cursor-not-allowed"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">
                L (Lines)
              </label>
              <input
                type="text"
                value={valorL || "-"}
                readOnly
                className="w-full p-2 bg-slate-100 border border-slate-200 rounded-lg text-slate-700 font-mono cursor-not-allowed"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">
                D (Drops)
              </label>
              <input
                type="text"
                value={valorD || "-"}
                readOnly
                className="w-full p-2 bg-slate-100 border border-slate-200 rounded-lg text-slate-700 font-mono cursor-not-allowed"
              />
            </div>
            <div className="col-span-2">
              <label className="block font-semibold text-slate-600 mb-1">
                Modo
              </label>
              <input
                type="text"
                value={modoLabel}
                readOnly
                className="w-full p-2 bg-slate-100 border border-slate-200 rounded-lg text-slate-700 font-bold cursor-not-allowed"
              />
            </div>
          </div>
          {selectedSummary && selectedSummary.sunkistCount > 1 && (
            <p className="text-[11px] text-blue-800 font-medium">
              Reporte unificado de {selectedSummary.sunkistCount} calibradores
              Sunkist del sistema ({selectedSummary.sunkistBreakdown}).
            </p>
          )}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
          <div>
            <label className="block font-semibold text-slate-700 mb-1">
              Llamó *
            </label>
            <input
              type="text"
              value={solicitadoPor}
              onChange={(e) => onSolicitadoPorChange(e.target.value)}
              placeholder="Ej. Juan Pérez"
              className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900"
              required
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">
              Operador *
            </label>
            <input
              type="text"
              value={operador}
              onChange={(e) => onOperadorChange(e.target.value)}
              placeholder="Nombre del operador"
              className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900"
              required
            />
          </div>
        </div>

        <div className="space-y-3 text-xs">
          <div>
            <label className="block font-semibold text-slate-700 mb-1">
              Motivo visita *
            </label>
            <textarea
              rows={2}
              value={motivo}
              onChange={(e) => onMotivoChange(e.target.value)}
              placeholder="Describa el motivo de la visita..."
              className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900"
              required
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">
              Trabajo realizado *
            </label>
            <textarea
              rows={3}
              value={trabajoRealizado}
              onChange={(e) => onTrabajoRealizadoChange(e.target.value)}
              placeholder="Detalle de tareas realizadas..."
              className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900"
              required
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">
              Repuestos provistos (opcional)
            </label>
            <textarea
              rows={2}
              value={repuestosProvistos}
              onChange={(e) => onRepuestosProvistosChange(e.target.value)}
              placeholder="Listado de repuestos provistos..."
              className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900"
            />
          </div>
        </div>
      </div>

      {/* 4. Ítems responsabilidad de la Empresa */}
      <ChecklistSection
        title="4. Ítems responsabilidad de la Empresa"
        placeholder="Trabajos que deben realizar"
        items={template.empresa}
        values={itemsCliente}
        onChange={onChangeItemCliente}
        showValidationErrors={showValidationErrors}
      />

      {/* 5. Ítems responsabilidad de Sunkist */}
      <ChecklistSection
        title="5. Ítems responsabilidad de Sunkist"
        placeholder="Trabajos pendientes"
        items={template.sunkist}
        values={itemsSunkist}
        onChange={onChangeItemSunkist}
        showValidationErrors={showValidationErrors}
      />

      {/* 6. Muestreo de Frutas */}
      <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
            <ClipboardList className="w-4 h-4 text-blue-600" />
            6. Muestreo de Frutas (Opcional)
          </h3>
          <button
            type="button"
            onClick={onAddMuestreo}
            className="px-2.5 py-1 bg-blue-50 hover:bg-blue-100 text-blue-700 border border-blue-200 rounded-lg text-xs font-bold flex items-center gap-1"
          >
            <Plus className="w-3.5 h-3.5" /> Agregar fila
          </button>
        </div>

        {muestreos.length === 0 ? (
          <div className="p-4 text-center border border-dashed border-slate-200 rounded-xl bg-slate-50/70 text-xs text-slate-500">
            Sin muestreos cargados (puede enviarse vacío o agregar filas con el
            botón).
          </div>
        ) : (
          <div className="space-y-2 text-xs">
            <div className="hidden sm:grid sm:grid-cols-12 gap-2 text-[11px] font-semibold text-slate-500 px-1">
              <span className="sm:col-span-5">Tipo</span>
              <span className="sm:col-span-2">Cant.</span>
              <span className="sm:col-span-2">Bien</span>
              <span className="sm:col-span-2">Mal</span>
              <span className="sm:col-span-1" />
            </div>
            {muestreos.map((m, idx) => (
              <div
                key={idx}
                className="grid grid-cols-2 sm:grid-cols-12 gap-2 items-center"
              >
                <input
                  type="text"
                  placeholder="Tipo (ej. Limón)"
                  value={m.tipo}
                  onChange={(e) =>
                    onChangeMuestreo(idx, "tipo", e.target.value)
                  }
                  className="col-span-2 sm:col-span-5 p-2 bg-slate-50 border border-slate-300 rounded-lg text-slate-900"
                />
                <input
                  type="number"
                  min="0"
                  placeholder="Cant."
                  value={m.cantidad}
                  onChange={(e) =>
                    onChangeMuestreo(idx, "cantidad", Number(e.target.value))
                  }
                  className="sm:col-span-2 p-2 bg-slate-50 border border-slate-300 rounded-lg text-slate-900 font-mono"
                />
                <input
                  type="number"
                  min="0"
                  placeholder="Bien"
                  value={m.bien}
                  onChange={(e) =>
                    onChangeMuestreo(idx, "bien", Number(e.target.value))
                  }
                  className="sm:col-span-2 p-2 bg-slate-50 border border-slate-300 rounded-lg text-slate-900 font-mono"
                />
                <input
                  type="number"
                  min="0"
                  placeholder="Mal"
                  value={m.mal}
                  onChange={(e) =>
                    onChangeMuestreo(idx, "mal", Number(e.target.value))
                  }
                  className="sm:col-span-2 p-2 bg-slate-50 border border-slate-300 rounded-lg text-slate-900 font-mono"
                />
                <button
                  type="button"
                  onClick={() => onRemoveMuestreo(idx)}
                  className="sm:col-span-1 p-2 text-rose-500 hover:bg-rose-50 rounded-lg justify-self-end"
                  title="Eliminar fila"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
