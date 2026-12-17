/**
 * VisitForm Component
 * Form for registering maintenance visits & Sinclair reports with offline queue support
 * Adheres strictly to RF01, RF02, RF21, RF22, RF23 specifications
 */

import React, { useEffect, useRef, useState } from 'react';
import {
  Save,
  PenTool,
  CheckCircle,
  AlertCircle,
  Clock,
  MapPin,
  Users,
  Eraser,
  ChevronDown,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { ApiHttpError, coreApi, visitsApi } from '../../services/apiClient';
import { OfflineSyncManager } from '../../services/offlineSync';
import { getConnectivityStatus } from '../../platform/connectivity';
import {
  CodigoMotivo,
  CodigoOrden,
  CodigoResolucion,
  CodigoTipoServicio,
  CreateSunkistVisitDTO,
  CreateVisitDTO,
  CreateVisitPayload,
  DEFAULT_SUNKIST_TEMPLATE,
  Empaque,
  EmpaqueReportOptionsResponse,
  ItemEstructura,
  ItemsClienteSunkist,
  ItemsSunkist,
  ModoCalibradorSunkist,
  MuestreoFrutaSunkistInput,
  SistemaCalibrador,
  SunkistChecklistTemplateResponse,
  Tecnico,
  TipoReporte,
  Vehiculo,
  Visita,
  createDefaultItemsCliente,
  createDefaultItemsSunkist,
  createDefaultMuestreos,
  isSunkistVisitDTO,
  summarizeSunkistSistema,
} from '../../types/domain';
import { generateSinclairReportNumber } from '../../utils/pdfGenerator';
import {
  appendRemoteAssistanceNote,
  extractLocalDateKey,
  findVisitScheduleError,
} from '../../utils/visitScheduleValidation';
import { SunkistVisitSections } from './SunkistVisitSections';
import { VisitPdfPreviewModal } from './VisitPdfPreviewModal';
import { sortByLabel } from '../../utils/sortOptions';

interface VisitFormProps {
  onSuccess?: () => void;
  onCancel?: () => void;
}

function buildFallbackReportOptions(empaque: Empaque | undefined): EmpaqueReportOptionsResponse | null {
  if (!empaque) return null;
  const sistemas = empaque.sistemas_calibradores ?? [];
  const sistemasPorMarca: Record<string, SistemaCalibrador[]> = {};
  const marcas: EmpaqueReportOptionsResponse['marcas_calibradores_disponibles'] = [];
  sistemas.forEach((sis) => {
    const seen = new Set<string>();
    sis.calibradores.forEach((cal) => {
      if (seen.has(cal.marca)) return;
      seen.add(cal.marca);
      if (!sistemasPorMarca[cal.marca]) {
        sistemasPorMarca[cal.marca] = [];
        marcas.push(cal.marca);
      }
      sistemasPorMarca[cal.marca].push(sis);
    });
  });
  const tieneSinclair = (empaque.bancos ?? []).length > 0;
  const tipos: TipoReporte[] = [];
  if (tieneSinclair) tipos.push('sinclair');
  if ((sistemasPorMarca['Sunkist'] ?? []).length > 0) tipos.push('sunkist');
  return {
    empaque_id: empaque.id,
    empaque_nombre: empaque.nombre,
    tiene_sinclair: tieneSinclair,
    tipos_reporte_disponibles: tipos,
    marcas_calibradores_disponibles: marcas,
    bancos: empaque.bancos ?? [],
    sistemas_calibradores: sistemas,
    sistemas_por_marca: sistemasPorMarca,
  };
}

function calcDecimalHours(inicio: string, fin: string): number {
  const [hi, mi] = inicio.split(':').map(Number);
  const [hf, mf] = fin.split(':').map(Number);
  if ([hi, mi, hf, mf].some((n) => isNaN(n))) return 0;
  const mins = Math.max(0, hf * 60 + mf - (hi * 60 + mi));
  return Number((mins / 60).toFixed(2));
}

function findIncompleteSunkistItems(
  template: SunkistChecklistTemplateResponse,
  itemsCliente: ItemsClienteSunkist,
  itemsSunkist: ItemsSunkist
): string[] {
  const empMap = itemsCliente as unknown as Record<string, boolean | string>;
  const sunMap = itemsSunkist as unknown as Record<string, boolean | string>;
  const missing: string[] = [];
  template.empresa.forEach((tpl) => {
    if (!empMap[tpl.campo_ok] && !String(empMap[tpl.campo] || '').trim()) {
      missing.push(tpl.nombre);
    }
  });
  template.sunkist.forEach((tpl) => {
    if (!sunMap[tpl.campo_ok] && !String(sunMap[tpl.campo] || '').trim()) {
      missing.push(tpl.nombre);
    }
  });
  return missing;
}

export const VisitForm: React.FC<VisitFormProps> = ({ onSuccess, onCancel }) => {
  const { user } = useAuth();
  const formTopRef = useRef<HTMLDivElement | null>(null);
  const [empaques, setEmpaques] = useState<Empaque[]>([]);
  const [tecnicos, setTecnicos] = useState<Tecnico[]>([]);
  const [referenceDataMessage, setReferenceDataMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Form state
  const [tipoReporte, setTipoReporte] = useState<TipoReporte>('sinclair');
  const [reportOptions, setReportOptions] = useState<EmpaqueReportOptionsResponse | null>(null);
  const [sunkistTemplate, setSunkistTemplate] = useState<SunkistChecklistTemplateResponse>(
    DEFAULT_SUNKIST_TEMPLATE
  );
  const [vehiculo, setVehiculo] = useState<Vehiculo>(Vehiculo.Amarok);
  const [empaqueId, setEmpaqueId] = useState<string>('');
  const [selectedTecnicos, setSelectedTecnicos] = useState<string[]>([]);
  const [codigoTipoServicio, setCodigoTipoServicio] = useState<CodigoTipoServicio>(
    CodigoTipoServicio.Y
  );
  const [solicitadoPor, setSolicitadoPor] = useState<string>('');
  const [motivo, setMotivo] = useState<string>('');
  const [horaInicio, setHoraInicio] = useState<string>('08:30');
  const [horaFin, setHoraFin] = useState<string>('12:00');
  const [fueraDeHora, setFueraDeHora] = useState<boolean>(false);
  const [asistenciaRemota, setAsistenciaRemota] = useState<boolean>(false);
  const [todayVisits, setTodayVisits] = useState<Visita[]>([]);
  const [horaLlamada, setHoraLlamada] = useState<string>('08:00');
  const [nombreCliente, setNombreCliente] = useState<string>('');
  const [produccionEtiquetada, setProduccionEtiquetada] = useState<string>('');
  const [condicionFruta, setCondicionFruta] = useState<string>('');
  const [comentarios, setComentarios] = useState<string>('');

  // Sunkist-specific state
  const [selectedSistemaId, setSelectedSistemaId] = useState<string>('');
  const [tiempoViajeHs, setTiempoViajeHs] = useState<string>('');
  const [showSunkistValidation, setShowSunkistValidation] = useState<boolean>(false);
  const [ubicacionMaquina, setUbicacionMaquina] = useState<string>('');
  const [tipoMaquina, setTipoMaquina] = useState<string>('');
  const [valorL, setValorL] = useState<string>('');
  const [valorD, setValorD] = useState<string>('');
  const [modoWoP, setModoWoP] = useState<ModoCalibradorSunkist | null>(null);
  const [operador, setOperador] = useState<string>('');
  const [trabajoRealizado, setTrabajoRealizado] = useState<string>('');
  const [repuestosProvistos, setRepuestosProvistos] = useState<string>('');
  const [itemsCliente, setItemsCliente] = useState<ItemsClienteSunkist>(createDefaultItemsCliente);
  const [itemsSunkist, setItemsSunkist] = useState<ItemsSunkist>(createDefaultItemsSunkist);
  const [muestreos, setMuestreos] = useState<MuestreoFrutaSunkistInput[]>(createDefaultMuestreos);

  const tiempoServicioHs = calcDecimalHours(horaInicio, horaFin);
  const scheduleValidationError = findVisitScheduleError({
    fecha: extractLocalDateKey(),
    horaInicio,
    horaFin,
    tecnicoIds: selectedTecnicos,
    existingVisits: todayVisits,
    pendingOfflineVisits: OfflineSyncManager.getInstance().getPendingVisits(),
    tecnicos,
    empaques,
  });

  // Dynamic Structure Items
  const [estructura, setEstructura] = useState<ItemEstructura[]>([]);
  const [openMotivoDropdownIdx, setOpenMotivoDropdownIdx] = useState<number | null>(null);

  // Signature Canvas
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [isDrawing, setIsDrawing] = useState<boolean>(false);
  const [hasSignature, setHasSignature] = useState<boolean>(false);

  // PDF Preview Modal State
  const [showPdfPreview, setShowPdfPreview] = useState<boolean>(false);
  const [pendingVisitDTO, setPendingVisitDTO] = useState<CreateVisitPayload | null>(null);

  useEffect(() => {
    loadPrerequisites();
    if (formTopRef.current) {
      formTopRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }, []);

  useEffect(() => {
    if (empaques.length > 0 && !empaqueId) {
      handleEmpaqueChange(empaques[0].id);
    }
  }, [empaques]);

  const loadPrerequisites = async () => {
    const todayKey = extractLocalDateKey();
    const [empaquesResult, tecnicosResult, templateResult, visitsResult] = await Promise.allSettled([
      coreApi.getEmpaques(),
      coreApi.getTecnicos(),
      visitsApi.getSunkistTemplate(),
      visitsApi.filterByDateRange(todayKey, todayKey),
    ]);
    const missing: string[] = [];

    if (templateResult.status === 'fulfilled') {
      setSunkistTemplate(templateResult.value);
    }

    if (visitsResult.status === 'fulfilled') {
      setTodayVisits(visitsResult.value);
    }

    if (empaquesResult.status === 'fulfilled') {
      setEmpaques(empaquesResult.value);
    } else {
      missing.push('empaques y bancos');
    }

    if (tecnicosResult.status === 'fulfilled') {
      setTecnicos(tecnicosResult.value);
      if (user) {
        setSelectedTecnicos([user.id]);
      } else if (tecnicosResult.value.length > 0) {
        setSelectedTecnicos([tecnicosResult.value[0].id]);
      }
    } else {
      missing.push('técnicos');
    }

    if (missing.length > 0) {
      setReferenceDataMessage(
        `No hay una copia local de ${missing.join(' y ')}. Conecte la aplicación al servidor para descargarlos.`,
      );
    } else if (typeof navigator !== 'undefined' && !navigator.onLine) {
      setReferenceDataMessage('Sin conexión: se están usando los últimos datos guardados en este dispositivo.');
    }
  };

  const applySelectedSunkistSistema = (sis: SistemaCalibrador | undefined) => {
    if (!sis) {
      setSelectedSistemaId('');
      setUbicacionMaquina('');
      setTipoMaquina('');
      setValorL('');
      setValorD('');
      setModoWoP(null);
      return;
    }
    const summary = summarizeSunkistSistema(sis);
    setSelectedSistemaId(sis.id);
    setUbicacionMaquina(sis.ubicacion);
    setTipoMaquina(summary.tipo_maquina);
    setValorL(summary.L > 0 ? String(summary.L) : '');
    setValorD(summary.D != null ? String(summary.D) : '');
    setModoWoP(summary.w_o_p);
  };

  const syncReportOptions = (opts: EmpaqueReportOptionsResponse | null) => {
    setReportOptions(opts);
    if (!opts) return;
    const sunkistSistemas = opts.sistemas_por_marca['Sunkist'] ?? [];
    applySelectedSunkistSistema(sunkistSistemas[0]);
    const available = opts.tipos_reporte_disponibles;
    if (available.length > 0 && !available.includes(tipoReporte)) {
      setTipoReporte(available[0]);
    }
  };

  const handleEmpaqueChange = async (empaqueid: string) => {
    setEmpaqueId(empaqueid);
    const empaque = empaques.find((e) => e.id === empaqueid);
    const bancos = empaque?.bancos ?? [];
    const tabla: ItemEstructura[] = bancos.map((banco) => ({
      numero_de_serie: banco.id,
      codigo_motivo: [CodigoMotivo.SRT],
      codigo_origen: CodigoOrden.SZR,
      codigo_res: (Object.values(CodigoResolucion)[0] as CodigoResolucion) ?? '',
      numero_partes: '',
      cantidad: '',
      otras_acciones: '',
      pct_etiquetado_esperado: 100,
      pct_etiquetado_real: 100,
      tiempo_servicio: 15,
    }));
    setEstructura(tabla);
    syncReportOptions(buildFallbackReportOptions(empaque));
    try {
      const freshOptions = await coreApi.getEmpaqueReportOptions(empaqueid);
      syncReportOptions(freshOptions);
    } catch {
      // Offline fallback already applied
    }
  };

  const handleTiempoServicio = (inicio: string, fin: string) => {
    if (!inicio || !fin) return;

    const [hInicio, mInicio] = inicio.split(':').map(Number);
    const [hFin, mFin] = fin.split(':').map(Number);

    if (isNaN(hInicio) || isNaN(mInicio) || isNaN(hFin) || isNaN(mFin)) return;

    const inicioEnMinutos = hInicio * 60 + mInicio;
    const finEnMinutos = hFin * 60 + mFin;
    const duracionMinutos = Math.max(0, finEnMinutos - inicioEnMinutos);

    setEstructura((prev) => {
      if (prev.length === 0) return prev;
      const tiempoPorBanco = Number((duracionMinutos / prev.length).toFixed(2));
      return prev.map((item) => ({
        ...item,
        tiempo_servicio: tiempoPorBanco,
      }));
    });
  };

  const handleEstructuraChange = (
    index: number,
    field: keyof ItemEstructura,
    value: string | number
  ) => {
    setEstructura((prev) => {
      const copy = [...prev];
      copy[index] = { ...copy[index], [field]: value };
      return copy;
    });
  };

  const toggleItemMotivo = (index: number, motivoValue: CodigoMotivo) => {
    setEstructura((prev) => {
      const copy = [...prev];
      const current = copy[index].codigo_motivo;
      const currentList: CodigoMotivo[] = Array.isArray(current)
        ? current
        : current
        ? [current]
        : [];
      const exists = currentList.includes(motivoValue);
      if (exists && currentList.length <= 1) {
        return prev;
      }
      const nextList = exists
        ? currentList.filter((m) => m !== motivoValue)
        : [...currentList, motivoValue];
      copy[index] = { ...copy[index], codigo_motivo: nextList };
      return copy;
    });
  };

  // Canvas drawing handlers (scaled + pointer-captured so cursor never drifts or cuts on edge exit)
  const getCanvasPoint = (
    canvas: HTMLCanvasElement,
    e: React.PointerEvent<HTMLCanvasElement>
  ): { x: number; y: number } => {
    const rect = canvas.getBoundingClientRect();
    const scaleX = rect.width > 0 ? canvas.width / rect.width : 1;
    const scaleY = rect.height > 0 ? canvas.height / rect.height : 1;
    const rawX = (e.clientX - rect.left) * scaleX;
    const rawY = (e.clientY - rect.top) * scaleY;
    return {
      x: Math.max(0, Math.min(canvas.width, rawX)),
      y: Math.max(0, Math.min(canvas.height, rawY)),
    };
  };

  const startDrawing = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    e.preventDefault();
    if (e.currentTarget.setPointerCapture) {
      try {
        e.currentTarget.setPointerCapture(e.pointerId);
      } catch {
        // Ignore if pointer capture is unsupported
      }
    }
    const { x, y } = getCanvasPoint(canvas, e);
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineWidth = 3.5;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.strokeStyle = '#0f172a';
    setIsDrawing(true);
    setHasSignature(true);
  };

  const draw = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!isDrawing) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    e.preventDefault();
    const { x, y } = getCanvasPoint(canvas, e);
    ctx.lineTo(x, y);
    ctx.stroke();
  };

  const stopDrawing = (e?: React.PointerEvent<HTMLCanvasElement>) => {
    if (e && e.currentTarget.hasPointerCapture?.(e.pointerId)) {
      try {
        e.currentTarget.releasePointerCapture(e.pointerId);
      } catch {
        // Ignore if already released
      }
    }
    setIsDrawing(false);
  };

  const clearCanvas = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (ctx) ctx.clearRect(0, 0, canvas.width, canvas.height);
    setHasSignature(false);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setSuccessMessage(null);

    if (!empaqueId) {
      setErrorMessage('Por favor seleccione un empaque.');
      return;
    }
    if (selectedTecnicos.length === 0) {
      setErrorMessage('Seleccione al menos un técnico asignado.');
      return;
    }
    if (scheduleValidationError) {
      setErrorMessage(scheduleValidationError);
      return;
    }
    if (!nombreCliente.trim()) {
      setErrorMessage('Ingrese el nombre del cliente o encargado que firma.');
      return;
    }

    const firmaDataUrl = hasSignature && canvasRef.current ? canvasRef.current.toDataURL() : undefined;
    const assignedTecObjs = tecnicos.filter((t) => selectedTecnicos.includes(t.id));
    const assignedNames = assignedTecObjs.map((t) => t.nombre);
    const reportNumber = generateSinclairReportNumber(
      assignedNames.length > 0 ? assignedNames : (user?.nombre || 'REP')
    );

    if (tipoReporte === 'sunkist') {
      setShowSunkistValidation(true);
      if (!selectedSistemaId) {
        setErrorMessage('Seleccione un sistema calibrador Sunkist del empaque.');
        return;
      }
      if (!horaLlamada || !horaInicio || !horaFin) {
        setErrorMessage('Complete hora de llamada, hora de inicio y hora de fin.');
        return;
      }
      if (tiempoViajeHs.trim() === '' || isNaN(Number(tiempoViajeHs)) || Number(tiempoViajeHs) < 0) {
        setErrorMessage('Ingrese el tiempo de viaje en horas (ej. 0.5 o 0).');
        return;
      }
      if (!solicitadoPor.trim() || !operador.trim() || !motivo.trim() || !trabajoRealizado.trim()) {
        setErrorMessage('Complete Llamó, Operador, Motivo visita y Trabajo realizado.');
        return;
      }
      const missingItems = findIncompleteSunkistItems(sunkistTemplate, itemsCliente, itemsSunkist);
      if (missingItems.length > 0) {
        setErrorMessage(
          `Complete todos los ítems (marque OK o detalle trabajos pendientes): ${missingItems.slice(0, 3).join(', ')}${missingItems.length > 3 ? ` y ${missingItems.length - 3} más` : ''}.`
        );
        return;
      }
      if (!firmaDataUrl) {
        setErrorMessage('La firma digital del encargado es obligatoria para el reporte Sunkist.');
        return;
      }
      const dto: CreateSunkistVisitDTO = {
        tipo_reporte: 'sunkist',
        vehiculo,
        empaque_id: empaqueId,
        tecnico_ids: selectedTecnicos,
        solicitado_por: solicitadoPor.trim(),
        motivo: motivo.trim(),
        sistema_calibrador_id: selectedSistemaId,
        numero: reportNumber,
        psr: sunkistTemplate.psr_default || 'TUC',
        hora_llamada: horaLlamada,
        hora_inicio: horaInicio,
        hora_fin: horaFin,
        fuera_de_hora: fueraDeHora,
        asistencia_remota: asistenciaRemota,
        tiempo_servicio: Number(tiempoServicioHs) || 0,
        tiempo_viaje: Number(tiempoViajeHs),
        ubicacion_maquina: ubicacionMaquina,
        tipo_maquina: tipoMaquina,
        L: valorL !== '' ? Number(valorL) : null,
        D: valorD !== '' ? Number(valorD) : null,
        w_o_p: modoWoP,
        llamo: solicitadoPor.trim(),
        operador: operador.trim(),
        motivo_visita: motivo.trim(),
        trabajo_realizado: appendRemoteAssistanceNote(trabajoRealizado, asistenciaRemota),
        repuestos_provistos: repuestosProvistos,
        items_cliente: itemsCliente,
        items_sunkist: itemsSunkist,
        muestreos: muestreos
          .filter((m) => m.tipo.trim() !== '' || m.cantidad > 0 || m.bien > 0 || m.mal > 0)
          .map((m, idx) => ({ ...m, orden: idx + 1 })),
        firma_cliente: firmaDataUrl,
        nombre_cliente: nombreCliente.trim(),
      };
      setShowSunkistValidation(false);
      setPendingVisitDTO(dto);
      setShowPdfPreview(true);
      return;
    }

    const motivosList = estructura
      .flatMap((item) =>
        Array.isArray(item.codigo_motivo) ? item.codigo_motivo : [item.codigo_motivo]
      )
      .filter((m): m is CodigoMotivo => Boolean(m));
    const origenesList = estructura
      .map((item) => item.codigo_origen)
      .filter((o): o is CodigoOrden => Boolean(o));

    const codigoMotivo = motivosList.length > 0 ? motivosList : [CodigoMotivo.SRT];
    const codigoOrigen = origenesList.length > 0 ? origenesList : [CodigoOrden.EWS];

    const dto: CreateVisitDTO = {
      tipo_reporte: 'sinclair',
      vehiculo,
      empaque_id: empaqueId,
      tecnico_ids: selectedTecnicos,
      codigo_motivo: codigoMotivo,
      codigo_origen: codigoOrigen,
      codigo_tipo_servicio: codigoTipoServicio,
      solicitado_por: solicitadoPor || 'Encargado de Empaque',
      motivo: motivo || 'Mantenimiento preventivo',
      hora_inicio: horaInicio,
      hora_fin: horaFin,
      fuera_de_hora: fueraDeHora,
      asistencia_remota: asistenciaRemota,
      comentarios: appendRemoteAssistanceNote(comentarios, asistenciaRemota),
      estructura,
      hora_llamada: horaLlamada,
      nombre_cliente: nombreCliente,
      firma_cliente: firmaDataUrl,
      produccion_etiquetada: produccionEtiquetada,
      condicion_fruta: condicionFruta,
      numero: reportNumber,
    };

    setPendingVisitDTO(dto);
    setShowPdfPreview(true);
  };

  const handleConfirmSubmit = async () => {
    if (!pendingVisitDTO) return;

    setIsSubmitting(true);
    const isOnline = await getConnectivityStatus();
    const labelTipo = isSunkistVisitDTO(pendingVisitDTO) ? 'Sunkist' : 'Sinclair';

    try {
      if (!isOnline) {
        OfflineSyncManager.getInstance().saveOfflineVisit(pendingVisitDTO);
        setSuccessMessage('Visita guardada localmente (Modo Offline). Se sincronizará automáticamente cuando haya conexión.');
        setShowPdfPreview(false);
        setPendingVisitDTO(null);
        resetForm();
        if (onSuccess) onSuccess();
      } else {
        const created = await visitsApi.createVisit(pendingVisitDTO);
        if (created.visita) {
          setTodayVisits((prev) => [...prev, created.visita!]);
        }
        setSuccessMessage(`¡Visita y Reporte ${labelTipo} guardados con éxito en el servidor!`);
        setShowPdfPreview(false);
        setPendingVisitDTO(null);
        resetForm();
        if (onSuccess) onSuccess();
      }
    } catch (err: unknown) {
      if (err instanceof ApiHttpError && err.status >= 400 && err.status < 500) {
        setErrorMessage(err.message);
        setShowPdfPreview(false);
        return;
      }
      OfflineSyncManager.getInstance().saveOfflineVisit(pendingVisitDTO);
      setSuccessMessage('No se pudo conectar con el servidor. Visita guardada de forma segura en cola local offline.');
      setShowPdfPreview(false);
      setPendingVisitDTO(null);
      resetForm();
      if (onSuccess) onSuccess();
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleClosePreview = () => {
    if (!isSubmitting) {
      setShowPdfPreview(false);
    }
  };

  const toggleTecnico = (id: string) => {
    setSelectedTecnicos((prev) => {
      if (prev.includes(id)) {
        if (prev.length <= 1) return prev;
        return prev.filter((t) => t !== id);
      } else {
        return [...prev, id];
      }
    });
  };

  const resetForm = () => {
    setSolicitadoPor('');
    setMotivo('');
    setComentarios('');
    setFueraDeHora(false);
    setAsistenciaRemota(false);
    setVehiculo((prev) => (prev === Vehiculo.SinVehiculo ? Vehiculo.Amarok : prev));
    setProduccionEtiquetada('');
    setCondicionFruta('');
    setNombreCliente('');
    setOperador('');
    setTrabajoRealizado('');
    setRepuestosProvistos('');
    setTiempoViajeHs('');
    setShowSunkistValidation(false);
    setItemsCliente(createDefaultItemsCliente());
    setItemsSunkist(createDefaultItemsSunkist());
    setMuestreos(createDefaultMuestreos());
    clearCanvas();
  };

  const sunkistSistemas = reportOptions?.sistemas_por_marca['Sunkist'] ?? [];
  const hasSinclairAvailable = reportOptions ? reportOptions.tiene_sinclair : true;
  const hasSunkistAvailable = sunkistSistemas.length > 0;
  const upcomingBrands = (reportOptions?.marcas_calibradores_disponibles ?? []).filter(
    (m) => m !== 'Sunkist'
  );

  const selectedEmpaqueObj = empaques.find(
    (e) => e.id === (pendingVisitDTO?.empaque_id || empaqueId)
  );
  const selectedTecnicosObjs = tecnicos.filter((t) =>
    (pendingVisitDTO?.tecnico_ids || selectedTecnicos).includes(t.id)
  );

  return (
    <form id="form-create-visit" onSubmit={handleSubmit} className="space-y-6">
      <div ref={formTopRef} className="flex items-center justify-between pb-3 border-b border-slate-200">
        <div>
          <h2 className="text-base font-bold text-slate-900">Nueva Visita</h2>
          <p className="text-xs text-slate-500">
            Registro de visita y emisión de reporte
          </p>
        </div>
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold rounded-xl transition"
          >
            Cancelar Operación
          </button>
        )}
      </div>

      {referenceDataMessage && (
        <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-xs">
          {referenceDataMessage}
        </div>
      )}

      {/* Section 1: Ubicación & Desplazamiento */}
      <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs">
        <h3 className="text-sm font-bold text-slate-900 mb-4 flex items-center gap-2">
          <MapPin className="w-4 h-4 text-blue-600" />
          1. Datos de Empaque
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs mb-4">
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Empaque *</label>
            <select
              id="select-visit-empaque"
              value={empaqueId}
              onChange={(e) => handleEmpaqueChange(e.target.value)}
              className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900 focus:ring-2 focus:ring-blue-500 focus:outline-none"
              required
            >
              {sortByLabel(empaques, (e) => e.nombre).map((e) => (
                <option key={e.id} value={e.id}>
                  {e.nombre} ({e.distancia} km)
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">Vehículo Utilizado *</label>
            <select
              id="select-visit-vehiculo"
              value={vehiculo}
              onChange={(e) => setVehiculo(e.target.value as Vehiculo)}
              className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900 focus:ring-2 focus:ring-blue-500 focus:outline-none"
            >
              {sortByLabel(Object.values(Vehiculo), (v) => v).map((v) => (
                <option key={v} value={v}>
                  {v}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Selector de Tipo de Reporte según máquinas del empaque */}
        <div className="pt-3 mb-4 border-t border-slate-100 text-xs space-y-2">
          <div className="flex items-center justify-between flex-wrap gap-2">
            <label className="font-semibold text-slate-700">Tipo de Reporte *</label>
            {upcomingBrands.length > 0 && (
              <div className="flex items-center gap-1.5 flex-wrap">
                {upcomingBrands.map((brand) => (
                  <span
                    key={brand}
                    className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-500 border border-slate-200 text-[10px] font-medium"
                  >
                    {brand} (próximamente)
                  </span>
                ))}
              </div>
            )}
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <button
              type="button"
              id="btn-select-report-sinclair"
              disabled={!hasSinclairAvailable}
              onClick={() => setTipoReporte('sinclair')}
              className={`p-3 rounded-xl border text-left transition ${
                tipoReporte === 'sinclair'
                  ? 'bg-blue-50 border-blue-500 text-blue-950 shadow-2xs'
                  : 'bg-slate-50 border-slate-200 text-slate-700 hover:bg-slate-100'
              } disabled:opacity-45 disabled:cursor-not-allowed`}
            >
              <div className="flex items-center justify-between">
                <span className="font-bold text-xs">Reporte Sinclair</span>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-white border border-slate-200">
                  {reportOptions?.bancos.length ?? selectedEmpaqueObj?.bancos.length ?? 0} bancos
                </span>
              </div>
              <p className="text-[11px] text-slate-500 mt-1">
                {hasSinclairAvailable
                  ? 'Control de bancos etiquetadores, cabezales y caseteras'
                  : 'Sin bancos Sinclair cargados en este empaque'}
              </p>
            </button>

            <button
              type="button"
              id="btn-select-report-sunkist"
              disabled={!hasSunkistAvailable}
              onClick={() => setTipoReporte('sunkist')}
              className={`p-3 rounded-xl border text-left transition ${
                tipoReporte === 'sunkist'
                  ? 'bg-blue-50 border-blue-500 text-blue-950 shadow-2xs'
                  : 'bg-slate-50 border-slate-200 text-slate-700 hover:bg-slate-100'
              } disabled:opacity-45 disabled:cursor-not-allowed`}
            >
              <div className="flex items-center justify-between">
                <span className="font-bold text-xs">Reporte Calibrador Sunkist</span>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-white border border-slate-200">
                  {sunkistSistemas.length} sistemas
                </span>
              </div>
              <p className="text-[11px] text-slate-500 mt-1">
                {hasSunkistAvailable
                  ? 'Control mecánico, óptico, checklist empresa/Sunkist y muestreo'
                  : 'Sin calibradores Sunkist cargados en este empaque'}
              </p>
            </button>
          </div>
        </div>

        {/* Multi-Technician Selector */}
        <div className="pt-3 border-t border-slate-100 text-xs">
          <div className="flex items-center justify-between mb-2">
            <label className="font-semibold text-slate-700 flex items-center gap-1.5">
              <Users className="w-3.5 h-3.5 text-blue-600" />
              Técnicos Asignados a la Visita ({selectedTecnicos.length} seleccionados) *
            </label>
            <span className="text-[11px] text-slate-500">
              Seleccione todos los técnicos de la visita
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2">
            {tecnicos.map((t) => {
              const isSelected = selectedTecnicos.includes(t.id);
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => toggleTecnico(t.id)}
                  className={`p-2.5 rounded-xl border flex items-center justify-between text-left transition ${
                    isSelected
                      ? 'bg-blue-50 border-blue-500 text-blue-900 shadow-2xs font-semibold'
                      : 'bg-slate-50 border-slate-200 hover:bg-slate-100 text-slate-700'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <div
                      className={`w-6 h-6 rounded-lg flex items-center justify-center text-[10px] font-bold ${
                        isSelected ? 'bg-blue-600 text-white' : 'bg-slate-300 text-slate-700'
                      }`}
                    >
                      {t.nombre.charAt(0)}
                    </div>
                    <div>
                      <div className="text-xs">{t.nombre}</div>
                      <div className="text-[10px] text-slate-400 font-mono">{t.rol}</div>
                    </div>
                  </div>
                  {isSelected && (
                    <span className="text-[10px] bg-blue-600 text-white px-1.5 py-0.5 rounded-md font-bold">
                      ✓
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Section 2: Horarios y Tipo de Servicio */}
      <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs">
        <h3 className="text-sm font-bold text-slate-900 mb-4 flex items-center gap-2">
          <Clock className="w-4 h-4 text-blue-600" />
          2. Horarios y Tipo de Servicio
        </h3>
        <div className={`grid grid-cols-1 ${tipoReporte === 'sinclair' ? 'sm:grid-cols-4' : 'sm:grid-cols-3'} gap-4 text-xs`}>
          {tipoReporte === 'sinclair' && (
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Tipo de Servicio *</label>
              <select
                id="select-visit-tipo-servicio"
                value={codigoTipoServicio}
                onChange={(e) => setCodigoTipoServicio(e.target.value as CodigoTipoServicio)}
                className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900"
              >
                {sortByLabel(Object.entries(CodigoTipoServicio), ([k, v]) => `${k} - ${v}`).map(([k, v]) => (
                  <option key={k} value={v}>
                    {k} - {v}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div>
            <label className="block font-semibold text-slate-700 mb-1">
              Hora Llamada {tipoReporte === 'sunkist' ? '*' : ''}
            </label>
            <input
              type="time"
              value={horaLlamada}
              onChange={(e) => setHoraLlamada(e.target.value)}
              className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900"
              required={tipoReporte === 'sunkist'}
            />
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">Hora Inicio *</label>
            <input
              type="time"
              id="input-visit-hora-inicio"
              value={horaInicio}
              onChange={(e) => {
                setHoraInicio(e.target.value);
                handleTiempoServicio(e.target.value, horaFin);
              }}
              className={`w-full p-2.5 rounded-lg text-slate-900 border ${
                scheduleValidationError
                  ? 'bg-rose-50/50 border-rose-400 focus:ring-2 focus:ring-rose-500 focus:outline-none'
                  : 'bg-slate-50 border-slate-300'
              }`}
              required
            />
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">Hora Fin *</label>
            <input
              type="time"
              id="input-visit-hora-fin"
              value={horaFin}
              onChange={(e) => {
                setHoraFin(e.target.value);
                handleTiempoServicio(horaInicio, e.target.value);
              }}
              className={`w-full p-2.5 rounded-lg text-slate-900 border ${
                scheduleValidationError
                  ? 'bg-rose-50/50 border-rose-400 focus:ring-2 focus:ring-rose-500 focus:outline-none'
                  : 'bg-slate-50 border-slate-300'
              }`}
              required
            />
          </div>
        </div>

        {scheduleValidationError && (
          <div
            role="alert"
            className="mt-3 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center gap-2 font-medium"
          >
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{scheduleValidationError}</span>
          </div>
        )}

        {tipoReporte === 'sunkist' && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs mt-3">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">T. Servicio (calculado en hs)</label>
              <input
                type="text"
                value={`${tiempoServicioHs} hs`}
                readOnly
                className="w-full p-2.5 bg-slate-100 border border-slate-200 rounded-lg text-slate-700 font-mono cursor-not-allowed"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">T. Viaje (horas) *</label>
              <input
                type="number"
                step="0.05"
                min="0"
                value={tiempoViajeHs}
                onChange={(e) => setTiempoViajeHs(e.target.value)}
                placeholder="Ej. 0.5"
                className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900 font-mono"
                required
              />
            </div>
          </div>
        )}

        <div className="mt-3 flex flex-wrap items-center gap-x-6 gap-y-2">
          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              id="checkbox-fuera-de-hora"
              checked={fueraDeHora}
              onChange={(e) => setFueraDeHora(e.target.checked)}
              className="w-4 h-4 text-blue-600 rounded"
            />
            <label htmlFor="checkbox-fuera-de-hora" className="text-xs text-slate-700 font-medium">
              Servicio realizado fuera de horario laboral habitual
            </label>
          </div>
          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              id="checkbox-asistencia-remota"
              checked={asistenciaRemota}
              onChange={(e) => {
                const checked = e.target.checked;
                setAsistenciaRemota(checked);
                if (checked) {
                  setVehiculo(Vehiculo.SinVehiculo);
                } else {
                  setVehiculo((prev) =>
                    prev === Vehiculo.SinVehiculo ? Vehiculo.Amarok : prev
                  );
                }
              }}
              className="w-4 h-4 text-blue-600 rounded"
            />
            <label htmlFor="checkbox-asistencia-remota" className="text-xs text-slate-700 font-medium">
              Asistencia remota
            </label>
          </div>
        </div>
      </div>

      {tipoReporte === 'sunkist' ? (
        <SunkistVisitSections
          sistemas={sunkistSistemas}
          selectedSistemaId={selectedSistemaId}
          onSelectSistema={(id) =>
            applySelectedSunkistSistema(sunkistSistemas.find((s) => s.id === id))
          }
          tipoMaquina={tipoMaquina}
          valorL={valorL}
          valorD={valorD}
          modoWoP={modoWoP}
          solicitadoPor={solicitadoPor}
          onSolicitadoPorChange={setSolicitadoPor}
          operador={operador}
          onOperadorChange={setOperador}
          motivo={motivo}
          onMotivoChange={setMotivo}
          trabajoRealizado={trabajoRealizado}
          onTrabajoRealizadoChange={setTrabajoRealizado}
          repuestosProvistos={repuestosProvistos}
          onRepuestosProvistosChange={setRepuestosProvistos}
          itemsCliente={itemsCliente}
          onChangeItemCliente={(field, value) =>
            setItemsCliente((prev) => ({ ...prev, [field]: value }))
          }
          itemsSunkist={itemsSunkist}
          onChangeItemSunkist={(field, value) =>
            setItemsSunkist((prev) => ({ ...prev, [field]: value }))
          }
          muestreos={muestreos}
          onChangeMuestreo={(index, field, value) =>
            setMuestreos((prev) =>
              prev.map((row, idx) => (idx === index ? { ...row, [field]: value } : row))
            )
          }
          onAddMuestreo={() =>
            setMuestreos((prev) => [
              ...prev,
              { orden: prev.length + 1, tipo: '', cantidad: 0, bien: 0, mal: 0 },
            ])
          }
          onRemoveMuestreo={(index) =>
            setMuestreos((prev) => prev.filter((_, idx) => idx !== index))
          }
          template={sunkistTemplate}
          showValidationErrors={showSunkistValidation}
        />
      ) : (
        <>
          {/* Section 3: Requerimiento Técnico y Contexto */}
      <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs">
        <h3 className="text-sm font-bold text-slate-900 mb-4 flex items-center gap-2">
          <PenTool className="w-4 h-4 text-blue-600" />
          3. Contexto
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Solicitado por *</label>
            <input
              type="text"
              value={solicitadoPor}
              onChange={(e) => setSolicitadoPor(e.target.value)}
              placeholder="Ej. Juan Pérez (Jefe de Producción)"
              className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900"
              required
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Motivo Técnico General *</label>
            <input
              type="text"
              value={motivo}
              onChange={(e) => setMotivo(e.target.value)}
              placeholder="Ej. Calibración y sustitución de cuchillas de corte"
              className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900"
              required
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Producción Etiquetada</label>
            <input
              type="text"
              value={produccionEtiquetada}
              onChange={(e) => setProduccionEtiquetada(e.target.value)}
              placeholder="Ej. 98.8% de etiquetado efectivo"
              className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900"
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Condición de la Fruta</label>
            <input
              type="text"
              value={condicionFruta}
              onChange={(e) => setCondicionFruta(e.target.value)}
              placeholder="Ej. Manzana Red Delicious - Grado 1"
              className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900"
            />
          </div>
        </div>
      </div>

      {/* Section 4: Estructura de Máquinas (ItemEstructura) */}
      <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs">
        <div className="flex items-center justify-between mb-3">
          <div>
            <h3 className="text-sm font-bold text-slate-900">
              4. Estructura de Máquinas
            </h3>
            <p className="text-[11px] text-slate-400">
              Desglose de equipos intervenidos, rendimiento esperado vs. real y horas de servicio
            </p>
          </div>
        </div>

        {estructura.length === 0 ? (
          <div className="p-6 text-center border-2 border-dashed border-slate-200 rounded-xl bg-slate-50/50">
            <p className="text-xs text-slate-500 font-medium mb-2">
              Empaque sin bancos cargados.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {estructura.map((item, idx) => (
              <div
                key={idx}
                className="p-3 bg-slate-50 border border-slate-200 rounded-xl grid grid-cols-1 sm:grid-cols-12 gap-2 text-xs items-end"
              >
                <div className="sm:col-span-2">
                  <label className="block text-[10px] font-semibold text-slate-600">Nº Serie</label>
                  <input
                    type="text"
                    value={item.numero_de_serie}
                    onChange={(e) => handleEstructuraChange(idx, 'numero_de_serie', e.target.value)}
                    className="w-full p-1.5 bg-slate-100 border border-slate-300 rounded text-slate-900 font-mono"
                    readOnly
                  />
                </div>
                <div className="sm:col-span-2 relative">
                  <label className="block text-[10px] font-semibold text-slate-600">Cód. Motivo</label>
                  {(() => {
                    const currentList = Array.isArray(item.codigo_motivo)
                      ? item.codigo_motivo
                      : [item.codigo_motivo];
                    const selectedEntries = Object.entries(CodigoMotivo).filter(([k, v]) =>
                      currentList.some((m) => m === v || String(m) === k)
                    );
                    const displayLabel =
                      selectedEntries.length === 1
                        ? `${selectedEntries[0][0]} - ${selectedEntries[0][1]}`
                        : selectedEntries.map(([k]) => k).join(', ') || 'Seleccionar...';

                    return (
                      <>
                        <button
                          type="button"
                          onClick={() =>
                            setOpenMotivoDropdownIdx(openMotivoDropdownIdx === idx ? null : idx)
                          }
                          className="w-full p-1.5 bg-white border border-slate-300 rounded-lg text-slate-900 flex items-center justify-between text-left"
                        >
                          <span className="truncate">{displayLabel}</span>
                          <ChevronDown className="w-3.5 h-3.5 text-slate-500 shrink-0 ml-1" />
                        </button>
                        {openMotivoDropdownIdx === idx && (
                          <div className="absolute z-20 mt-1 w-56 bg-white border border-slate-300 rounded-lg shadow-lg py-1 max-h-60 overflow-auto">
                            {sortByLabel(Object.entries(CodigoMotivo), ([k, v]) => `${k} - ${v}`).map(([k, v]) => {
                              const isSelected = currentList.some(
                                (m) => m === v || String(m) === k
                              );
                              return (
                                <label
                                  key={k}
                                  className="flex items-center gap-2 px-2.5 py-1.5 hover:bg-slate-100 cursor-pointer text-xs text-slate-800"
                                >
                                  <input
                                    type="checkbox"
                                    checked={isSelected}
                                    onChange={() => toggleItemMotivo(idx, v)}
                                    className="rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                                  />
                                  <span>
                                    {k} - {v}
                                  </span>
                                </label>
                              );
                            })}
                          </div>
                        )}
                      </>
                    );
                  })()}
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-[10px] font-semibold text-slate-600">Cód. Origen</label>
                  <select
                    value={item.codigo_origen}
                    onChange={(e) => handleEstructuraChange(idx, 'codigo_origen', e.target.value as CodigoOrden)}
                    className="w-full p-1.5 bg-white border border-slate-300 rounded-lg text-slate-900"
                  >
                    {sortByLabel(Object.entries(CodigoOrden), ([k, v]) => `${k} - ${v}`).map(([k, v]) => (
                      <option key={k} value={k}>
                        {k} - {v}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-[10px] font-semibold text-slate-600">Cód. Res.</label>
                  <select
                    value={item.codigo_res}
                    onChange={(e) =>
                      handleEstructuraChange(idx, 'codigo_res', e.target.value as CodigoResolucion)
                    }
                    className="w-full p-1.5 bg-white border border-slate-300 rounded-lg text-slate-900"
                  >
                    {sortByLabel(Object.entries(CodigoResolucion), ([k, v]) => `${k.replace(/^_/, '')} - ${v}`).map(([k, v]) => {
                      const cleanCode = k.replace(/^_/, '');
                      return (
                        <option key={k} value={v}>
                          {cleanCode} - {v}
                        </option>
                      );
                    })}
                  </select>
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-[10px] font-semibold text-slate-600">Nº Partes</label>
                  <input
                    type="text"
                    placeholder="Identificador de piezas..."
                    value={item.numero_partes}
                    onChange={(e) => handleEstructuraChange(idx, 'numero_partes', e.target.value)}
                    className="w-full p-1.5 bg-white border border-slate-300 rounded text-slate-900"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-[10px] font-semibold text-slate-600">Cant.</label>
                  <input
                    type="text"
                    value={item.cantidad}
                    onChange={(e) => handleEstructuraChange(idx, 'cantidad', e.target.value)}
                    className="w-full p-1.5 bg-white border border-slate-300 rounded text-slate-900"
                    placeholder="Cantidad de piezas usadas"
                  />
                </div>
                <div className="sm:col-span-6">
                  <label className="block text-[10px] font-semibold text-slate-600">Acción Realizada</label>
                  <input
                    type="text"
                    placeholder="Descripción del servicio..."
                    value={item.otras_acciones}
                    onChange={(e) => handleEstructuraChange(idx, 'otras_acciones', e.target.value)}
                    className="w-full p-1.5 bg-white border border-slate-300 rounded text-slate-900"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-[10px] font-semibold text-slate-600">% Esperado</label>
                  <input
                    type="number"
                    step="0.1"
                    value={item.pct_etiquetado_esperado}
                    onChange={(e) =>
                      handleEstructuraChange(idx, 'pct_etiquetado_esperado', Number(e.target.value))
                    }
                    className="w-full p-1.5 bg-white border border-slate-300 rounded text-slate-900 font-mono"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-[10px] font-semibold text-slate-600">% Real</label>
                  <input
                    type="number"
                    step="0.1"
                    value={item.pct_etiquetado_real}
                    onChange={(e) =>
                      handleEstructuraChange(idx, 'pct_etiquetado_real', Number(e.target.value))
                    }
                    className="w-full p-1.5 bg-white border border-slate-300 rounded text-slate-900 font-mono"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-[10px] font-semibold text-slate-600">Tiempo de servicio (minutos)</label>
                  <input
                    type="number"
                    step="any"
                    value={item.tiempo_servicio}
                    onChange={(e) =>
                      handleEstructuraChange(idx, 'tiempo_servicio', Number(e.target.value))
                    }
                    className="w-full p-1.5 bg-white border border-slate-300 rounded text-slate-900 font-mono"
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
        </>
      )}

      {/* Section 5: Firma Cliente & Cierre */}
      <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs">
        <h3 className="text-sm font-bold text-slate-900 mb-4 flex items-center gap-2">
          <PenTool className="w-4 h-4 text-blue-600" />
          5. Firmas y Observaciones
        </h3>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 text-xs">
          <div className="lg:col-span-5">
            <label className="block font-semibold text-slate-700 mb-1">
              Nombre del encargado *
            </label>
            <input
              type="text"
              id="input-client-name"
              value={nombreCliente}
              onChange={(e) => setNombreCliente(e.target.value)}
              placeholder="Ej. Roberto Sánchez"
              className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900 mb-3"
              required
            />

            {tipoReporte === 'sinclair' && (
              <>
                <label className="block font-semibold text-slate-700 mb-1">
                  Comentarios u observaciones adicionales
                </label>
                <textarea
                  value={comentarios}
                  onChange={(e) => setComentarios(e.target.value)}
                  rows={4}
                  placeholder="Detalles sobre el estado de la línea, recomendaciones al operador..."
                  className="w-full p-2.5 bg-slate-50 border border-slate-300 rounded-lg text-slate-900"
                />
              </>
            )}
          </div>

          <div className="lg:col-span-7">
            <div className="flex items-center justify-between mb-1">
              <label className="font-semibold text-slate-700">
                Firma digital del encargado {tipoReporte === 'sunkist' ? '*' : ''}
              </label>
              <button
                type="button"
                onClick={clearCanvas}
                className="text-[11px] text-slate-500 hover:text-slate-700 flex items-center gap-1"
              >
                <Eraser className="w-3 h-3" /> Limpiar firma
              </button>
            </div>
            <div className="border-2 border-dashed border-slate-300 rounded-xl p-1 bg-slate-50">
              <canvas
                ref={canvasRef}
                width={720}
                height={260}
                onPointerDown={startDrawing}
                onPointerMove={draw}
                onPointerUp={stopDrawing}
                onPointerCancel={stopDrawing}
                className="w-full h-[210px] sm:h-[230px] bg-white rounded-lg cursor-crosshair touch-none select-none"
              />
            </div>
            <p className="text-[10px] text-slate-400 mt-1 text-center">
              Dibuje la firma con el cursor o pantalla táctil
            </p>
          </div>
        </div>
      </div>

      {/* Action Buttons */}
      <div className="flex flex-col sm:flex-row justify-between items-center gap-3 pt-2">
        <div>
          {onCancel && (
            <button
              type="button"
              onClick={onCancel}
              className="w-full sm:w-auto px-5 py-2.5 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold rounded-xl transition"
            >
              Cancelar Operación
            </button>
          )}
        </div>
        <div className="flex flex-col sm:flex-row items-center gap-3 w-full sm:w-auto">
          <button
            type="button"
            onClick={resetForm}
            className="w-full sm:w-auto px-5 py-2.5 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold rounded-xl transition"
          >
            Limpiar Formulario
          </button>
          <button
            type="submit"
            id="btn-submit-visit"
            disabled={isSubmitting}
            className="w-full sm:w-auto px-6 py-2.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold rounded-xl shadow-md shadow-blue-500/20 flex items-center justify-center gap-2 transition disabled:opacity-50"
          >
            <Save className="w-4 h-4" />
            Registrar visita y previsualizar reporte
          </button>
        </div>
      </div>

      {/* Alert Banners */}
      {errorMessage && (
        <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}
      {successMessage && (
        <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center gap-2">
          <CheckCircle className="w-4 h-4 flex-shrink-0" />
          <span>{successMessage}</span>
        </div>
      )}

      {/* Modal for PDF Preview and Accept / Reject confirmation */}
      <VisitPdfPreviewModal
        isOpen={showPdfPreview}
        onClose={handleClosePreview}
        onConfirm={handleConfirmSubmit}
        visitData={pendingVisitDTO}
        empaqueName={selectedEmpaqueObj?.nombre}
        empaqueUbicacion={selectedEmpaqueObj?.ubicacion}
        tecnicosNames={selectedTecnicosObjs.map((t) => t.nombre)}
        isSubmitting={isSubmitting}
      />
    </form>
  );
};
