/**
 * SistemasCalibradoresSection Component
 * Manages Empaque -> SistemaCalibrador (calculated lines) -> Calibradores (Sunkist | Tomra | Reemoon).
 * Sunkist machines inside the same system share D (Drops) and w_o_p (W=Washing, P=Packing).
 */

import React from "react";
import { Cpu, Layers, Plus, Trash2 } from "lucide-react";
import {
  CalibradorInput,
  MarcaCalibrador,
  ModoCalibradorSunkist,
  STANDARD_CALIBRADOR_LINES,
  SistemaCalibradorInput,
} from "../../types/domain";

interface SistemasCalibradoresSectionProps {
  sistemas: SistemaCalibradorInput[];
  onChange: (next: SistemaCalibradorInput[]) => void;
}

function createDefaultCalibrador(
  sharedD: number | null = null,
  sharedWoP: ModoCalibradorSunkist = "W",
): CalibradorInput {
  return {
    marca: "Sunkist",
    fecha_instalacion: new Date().toISOString().split("T")[0],
    lineas: 4,
    tipo_maquina: "",
    D: sharedD,
    w_o_p: sharedWoP,
  };
}

function getSharedSunkistConfig(calibradores: CalibradorInput[]): {
  hasSunkist: boolean;
  D: number | null;
  w_o_p: ModoCalibradorSunkist;
} {
  const sunkistList = calibradores.filter((c) => c.marca === "Sunkist");
  if (sunkistList.length === 0) {
    return { hasSunkist: false, D: null, w_o_p: "W" };
  }
  const sharedD = sunkistList.find((c) => c.D != null)?.D ?? null;
  const sharedWoP = sunkistList.find((c) => c.w_o_p != null)?.w_o_p ?? "W";
  return { hasSunkist: true, D: sharedD, w_o_p: sharedWoP };
}

export const SistemasCalibradoresSection: React.FC<
  SistemasCalibradoresSectionProps
> = ({ sistemas, onChange }) => {
  const updateSistema = (
    sisIdx: number,
    updater: (prev: SistemaCalibradorInput) => SistemaCalibradorInput,
  ) => {
    onChange(sistemas.map((sis, idx) => (idx === sisIdx ? updater(sis) : sis)));
  };

  const handleAddSistema = () => {
    onChange([
      ...sistemas,
      {
        ubicacion: `Sistema ${sistemas.length + 1}`,
        calibradores: [createDefaultCalibrador()],
      },
    ]);
  };

  const handleRemoveSistema = (sisIdx: number) => {
    onChange(sistemas.filter((_, idx) => idx !== sisIdx));
  };

  const handleAddCalibrador = (sisIdx: number) => {
    updateSistema(sisIdx, (sis) => {
      const shared = getSharedSunkistConfig(sis.calibradores);
      return {
        ...sis,
        calibradores: [
          ...sis.calibradores,
          createDefaultCalibrador(shared.D, shared.w_o_p),
        ],
      };
    });
  };

  const handleRemoveCalibrador = (sisIdx: number, calIdx: number) => {
    updateSistema(sisIdx, (sis) => ({
      ...sis,
      calibradores: sis.calibradores.filter((_, idx) => idx !== calIdx),
    }));
  };

  const handleCalibradorChange = (
    sisIdx: number,
    calIdx: number,
    field: keyof CalibradorInput,
    val: string | number | null,
  ) => {
    updateSistema(sisIdx, (sis) => {
      const shared = getSharedSunkistConfig(sis.calibradores);
      const nextCals = sis.calibradores.map((cal, idx) => {
        if (idx !== calIdx) return cal;
        const updated: CalibradorInput = { ...cal, [field]: val };
        if (field === "marca") {
          if (val !== "Sunkist") {
            updated.tipo_maquina = null;
            updated.D = null;
            updated.w_o_p = null;
          } else {
            updated.D = shared.D;
            updated.w_o_p = shared.w_o_p;
          }
        }
        return updated;
      });
      return { ...sis, calibradores: nextCals };
    });
  };

  const handleSharedSunkistChange = (
    sisIdx: number,
    field: "D" | "w_o_p",
    val: number | null | ModoCalibradorSunkist,
  ) => {
    updateSistema(sisIdx, (sis) => ({
      ...sis,
      calibradores: sis.calibradores.map((cal) =>
        cal.marca === "Sunkist" ? { ...cal, [field]: val } : cal,
      ),
    }));
  };

  return (
    <div className="pt-2 border-t border-slate-100">
      <datalist id="standard-calibrador-lines">
        {STANDARD_CALIBRADOR_LINES.map((n) => (
          <option key={n} value={n} />
        ))}
      </datalist>

      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-1.5 font-bold text-slate-800">
          <Cpu className="w-4 h-4 text-blue-600" />
          Sistemas Calibradores ({sistemas.length})
        </div>
        <button
          type="button"
          id="btn-add-sistema-calibrador"
          onClick={handleAddSistema}
          className="px-2.5 py-1 bg-blue-50 hover:bg-blue-100 text-blue-700 font-bold rounded-lg text-[11px] flex items-center gap-1 transition"
        >
          <Plus className="w-3.5 h-3.5" /> Agregar Sistema
        </button>
      </div>

      {sistemas.length === 0 ? (
        <div className="p-3 text-center text-[11px] text-slate-500 bg-slate-50 rounded-xl border border-dashed border-slate-300">
          Sin sistemas calibradores registrados en este empaque.
        </div>
      ) : (
        <div className="space-y-3 max-h-72 overflow-y-auto p-1.5 bg-slate-50 rounded-xl border border-slate-200">
          {sistemas.map((sis, sisIdx) => {
            const totalLineas = sis.calibradores.reduce(
              (sum, cal) => sum + (Number(cal.lineas) || 0),
              0,
            );
            const shared = getSharedSunkistConfig(sis.calibradores);

            return (
              <div
                key={sis.id || `sis-${sisIdx}`}
                className="p-3 bg-white rounded-xl border border-slate-200 space-y-2.5"
              >
                <div className="flex flex-col sm:flex-row sm:items-end gap-2">
                  <div className="flex-1">
                    <label className="block text-[10px] font-semibold text-slate-500 mb-0.5">
                      Ubicación del Sistema *
                    </label>
                    <input
                      type="text"
                      value={sis.ubicacion}
                      onChange={(e) =>
                        updateSistema(sisIdx, (prev) => ({
                          ...prev,
                          ubicacion: e.target.value,
                        }))
                      }
                      placeholder="Ej. Nave Limón - Preselección"
                      className="w-full p-1.5 bg-white border border-slate-300 rounded-lg text-slate-900 font-medium text-xs"
                      required
                    />
                  </div>
                  <div className="flex items-center gap-2 justify-between sm:justify-end">
                    <span
                      className="px-2.5 py-1.5 rounded-lg bg-blue-50 text-blue-800 border border-blue-200 font-mono text-[11px] font-bold flex items-center gap-1"
                      title="Líneas totales calculadas sumando las máquinas del sistema"
                    >
                      <Layers className="w-3 h-3" /> {totalLineas} líneas (
                      {sis.calibradores.length} máq.)
                    </span>
                    <button
                      type="button"
                      onClick={() => handleAddCalibrador(sisIdx)}
                      className="px-2 py-1.5 bg-blue-600 hover:bg-blue-700 text-white font-bold rounded-lg text-[11px] flex items-center gap-1"
                      title="Agregar otra máquina calibradora a este sistema"
                    >
                      <Plus className="w-3 h-3" /> Máquina
                    </button>
                    <button
                      type="button"
                      onClick={() => handleRemoveSistema(sisIdx)}
                      className="p-1.5 text-rose-500 hover:bg-rose-50 rounded-lg"
                      title="Eliminar sistema completo"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                <div className="space-y-1.5 pl-2 border-l-2 border-blue-200">
                  {sis.calibradores.map((cal, calIdx) => (
                    <div
                      key={cal.id || `cal-${sisIdx}-${calIdx}`}
                      className="grid grid-cols-2 sm:grid-cols-12 gap-2 items-end p-2 bg-slate-50/80 rounded-lg border border-slate-200"
                    >
                      <div className="sm:col-span-3">
                        <label className="block text-[10px] font-semibold text-slate-500 mb-0.5">
                          Marca
                        </label>
                        <select
                          value={cal.marca}
                          onChange={(e) =>
                            handleCalibradorChange(
                              sisIdx,
                              calIdx,
                              "marca",
                              e.target.value as MarcaCalibrador,
                            )
                          }
                          className="w-full p-1.5 bg-white border border-slate-300 rounded-lg text-slate-900 text-xs font-bold"
                        >
                          <option value="Reemoon">Reemoon</option>
                          <option value="Sunkist">Sunkist</option>
                          <option value="Tomra">Tomra</option>
                        </select>
                      </div>
                      <div className="sm:col-span-2">
                        <label className="block text-[10px] font-semibold text-slate-500 mb-0.5">
                          Líneas
                        </label>
                        <input
                          type="number"
                          min="1"
                          step="1"
                          value={cal.lineas}
                          onChange={(e) =>
                            handleCalibradorChange(
                              sisIdx,
                              calIdx,
                              "lineas",
                              Number(e.target.value),
                            )
                          }
                          title="Tamaño estándar habitual: 1, 2, 4 o 6 líneas"
                          className="w-full p-1.5 bg-white border border-slate-300 rounded-lg text-slate-900 font-mono text-xs text-center"
                          required
                        />
                      </div>
                      {cal.marca === "Sunkist" && (
                        <div className="col-span-2 sm:col-span-3">
                          <label className="block text-[10px] font-semibold text-slate-500 mb-0.5">
                            Tipo de máquina
                          </label>
                          <input
                            type="text"
                            value={cal.tipo_maquina || ""}
                            onChange={(e) =>
                              handleCalibradorChange(
                                sisIdx,
                                calIdx,
                                "tipo_maquina",
                                e.target.value,
                              )
                            }
                            placeholder="Ej. Sunkist S3 / S4"
                            className="w-full p-1.5 bg-white border border-slate-300 rounded-lg text-slate-900 text-xs"
                          />
                        </div>
                      )}
                      <div
                        className={
                          cal.marca === "Sunkist"
                            ? "sm:col-span-3"
                            : "sm:col-span-6"
                        }
                      >
                        <label className="block text-[10px] font-semibold text-slate-500 mb-0.5">
                          Fecha inst. (opc.)
                        </label>
                        <input
                          type="date"
                          value={cal.fecha_instalacion || ""}
                          onChange={(e) =>
                            handleCalibradorChange(
                              sisIdx,
                              calIdx,
                              "fecha_instalacion",
                              e.target.value || null,
                            )
                          }
                          className="w-full p-1.5 bg-white border border-slate-300 rounded-lg text-slate-900 font-mono text-[11px]"
                        />
                      </div>
                      <button
                        type="button"
                        onClick={() => handleRemoveCalibrador(sisIdx, calIdx)}
                        disabled={sis.calibradores.length <= 1}
                        className="sm:col-span-1 p-1.5 text-rose-500 hover:bg-rose-50 rounded-lg justify-self-end disabled:opacity-30 disabled:cursor-not-allowed"
                        title={
                          sis.calibradores.length <= 1
                            ? "Un sistema debe tener al menos 1 máquina"
                            : "Quitar máquina"
                        }
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
                {shared.hasSunkist && (
                  <div className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-end p-2 bg-blue-50/50 border border-blue-100 rounded-lg">
                    <div className="sm:col-span-4">
                      <label className="block text-[10px] font-semibold text-blue-900 mb-0.5">
                        D (Salidas)
                      </label>
                      <input
                        type="number"
                        step="any"
                        min="0"
                        value={shared.D ?? ""}
                        onChange={(e) =>
                          handleSharedSunkistChange(
                            sisIdx,
                            "D",
                            e.target.value === ""
                              ? null
                              : Number(e.target.value),
                          )
                        }
                        placeholder="Cant. drops"
                        title="D = Drops (salidas compartidas entre las Sunkist de este sistema)"
                        className="w-full p-1.5 bg-white border border-blue-200 rounded-lg text-slate-900 font-mono text-xs"
                      />
                    </div>
                    <div className="sm:col-span-8">
                      <label className="block text-[10px] font-semibold text-blue-900 mb-0.5">
                        Modo
                      </label>
                      <div className="grid grid-cols-2 gap-1.5">
                        {(
                          [
                            { code: "W", label: "W · Preselección" },
                            { code: "P", label: "P · Empaque" },
                          ] as const
                        ).map((opt) => {
                          const selected = shared.w_o_p === opt.code;
                          return (
                            <button
                              key={opt.code}
                              type="button"
                              onClick={() =>
                                handleSharedSunkistChange(
                                  sisIdx,
                                  "w_o_p",
                                  opt.code,
                                )
                              }
                              className={`py-1.5 px-2 rounded-lg text-[11px] font-bold border transition ${
                                selected
                                  ? "bg-blue-600 border-blue-600 text-white"
                                  : "bg-white border-slate-300 text-slate-700 hover:bg-slate-100"
                              }`}
                            >
                              {opt.label}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
