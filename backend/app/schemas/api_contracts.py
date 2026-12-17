from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.domain import (
    AuditAction,
    AuditCategory,
    AuditEntry,
    Banco,
    Cabezal,
    Casetera,
    CreateEmpaqueDTO,
    CreateVisitDTO,
    Freno,
    InitialCabezalInput,
    InitialCaseteraInput,
    MachineType,
    Reemplazo,
    ReporteSinclair,
    RolType,
    Status,
    StatusTecnico,
    UserSession,
    Vehiculo,
    Visita,
    _normalize_vehiculo,
    append_remote_assistance_note,
)
from app.schemas.sunkist import (
    SUNKIST_EMPRESA_TEMPLATE,
    SUNKIST_PROPIA_TEMPLATE,
    ItemsClienteSunkist,
    ItemsSunkist,
    MarcaCalibrador,
    ModoCalibradorSunkist,
    MuestreoFrutaSunkistInput,
    ReporteSunkist,
    SistemaCalibrador,
    SistemaCalibradorInput,
    SunkistChecklistTemplateItem,
    TipoReporte,
)


class DeleteResponse(BaseModel):
    success: bool


def _find_incomplete_checklist_items(
    template: tuple[SunkistChecklistTemplateItem, ...],
    model: BaseModel,
) -> list[str]:
    missing: list[str] = []
    for tpl in template:
        is_ok = bool(getattr(model, tpl.campo_ok, False))
        obs = str(getattr(model, tpl.campo, "") or "").strip()
        if not is_ok and not obs:
            missing.append(tpl.nombre)
    return missing


class CreateSunkistVisitDTO(BaseModel):
    tipo_reporte: Literal[TipoReporte.SUNKIST]
    id: str | None = None
    fecha: str | None = None
    vehiculo: Vehiculo
    empaque_id: str = Field(min_length=1)
    tecnico_ids: list[str] = Field(min_length=1)
    solicitado_por: str = Field(min_length=1)
    motivo: str = Field(min_length=1)
    sistema_calibrador_id: str = Field(min_length=1)
    numero: str | None = None
    psr: str = "TUC"
    hora_llamada: str = Field(min_length=1)
    hora_inicio: str = Field(min_length=1)
    hora_fin: str = Field(min_length=1)
    fuera_de_hora: bool = False
    asistencia_remota: bool = False
    tiempo_servicio: float = Field(ge=0)
    tiempo_viaje: float = Field(ge=0)
    ubicacion_maquina: str | None = None
    tipo_maquina: str | None = None
    L: float | None = Field(default=None, ge=0)
    D: float | None = Field(default=None, ge=0)
    w_o_p: ModoCalibradorSunkist | None = None
    llamo: str | None = None
    operador: str = Field(min_length=1)
    motivo_visita: str | None = None
    trabajo_realizado: str = Field(min_length=1)
    repuestos_provistos: str = ""
    items_cliente: ItemsClienteSunkist
    items_sunkist: ItemsSunkist
    muestreos: list[MuestreoFrutaSunkistInput] = Field(default_factory=list)
    firma_cliente: str = Field(min_length=1)
    nombre_cliente: str = Field(min_length=1)

    @field_validator("vehiculo", mode="before")
    @classmethod
    def normalize_vehiculo_field(cls, value: object) -> object:
        return _normalize_vehiculo(value)

    @model_validator(mode="after")
    def validate_required_sunkist_fields(self) -> "CreateSunkistVisitDTO":
        required_texts = {
            "solicitado_por": self.solicitado_por,
            "motivo": self.motivo,
            "operador": self.operador,
            "trabajo_realizado": self.trabajo_realizado,
            "nombre_cliente": self.nombre_cliente,
            "firma_cliente": self.firma_cliente,
        }
        blank_fields = [k for k, v in required_texts.items() if not v.strip()]
        if blank_fields:
            raise ValueError(
                f"Campos obligatorios vacios en reporte Sunkist: {', '.join(blank_fields)}"
            )

        incomplete = [
            *_find_incomplete_checklist_items(SUNKIST_EMPRESA_TEMPLATE, self.items_cliente),
            *_find_incomplete_checklist_items(SUNKIST_PROPIA_TEMPLATE, self.items_sunkist),
        ]
        if incomplete:
            raise ValueError(
                f"Items de inspeccion sin marcar OK ni texto pendiente: {', '.join(incomplete)}"
            )
        self.trabajo_realizado = append_remote_assistance_note(
            self.trabajo_realizado, self.asistencia_remota
        )
        return self


CreateVisitPayload = CreateSunkistVisitDTO | CreateVisitDTO


class SyncBatchRequest(BaseModel):
    visits: list[CreateVisitPayload]


class SyncBatchResponse(BaseModel):
    synced: list[Visita]
    errors: list[str]


class CreateVisitResponse(BaseModel):
    visita: Visita | None = None
    reporte: ReporteSinclair | None = None
    reporte_sunkist: ReporteSunkist | None = None

    @classmethod
    def empty(cls) -> "CreateVisitResponse":
        return cls(visita=None, reporte=None, reporte_sunkist=None)


class ExportZipRequest(BaseModel):
    startDate: str | None = None
    endDate: str | None = None


class RestockConsumibleRequest(BaseModel):
    amount: float


class AuthLoginRequest(BaseModel):
    email: str | None = None
    id: str | None = None
    password: str | None = None


class AuthLoginResponse(UserSession):
    pass


class AuditLogFilters(BaseModel):
    category: str | None = None
    userId: str | None = None
    search: str | None = None
    startDate: str | None = None
    endDate: str | None = None
    limit: int | None = None


class EmpaqueCreateRequest(CreateEmpaqueDTO):
    """Union-compatible create request."""


class EmpaqueUpdateRequest(BaseModel):
    nombre: str | None = None
    ubicacion: str | None = None
    latitud: float | None = None
    longitud: float | None = None
    servicio: bool | None = None
    distancia: float | None = None
    bancos: list[Banco] | None = None
    sistemas_calibradores: list[SistemaCalibradorInput] | None = None
    ultima_visita: str | None = None


class EmpaqueReportOptionsResponse(BaseModel):
    empaque_id: str
    empaque_nombre: str
    tiene_sinclair: bool
    tipos_reporte_disponibles: list[TipoReporte]
    marcas_calibradores_disponibles: list[MarcaCalibrador]
    bancos: list[Banco]
    sistemas_calibradores: list[SistemaCalibrador]
    sistemas_por_marca: dict[str, list[SistemaCalibrador]]


class CabezalCreateRequest(BaseModel):
    id: str | None = None
    tipo: Literal["Cabezal"] | None = "Cabezal"
    estado: Status | None = None
    ubicacion: str | None = None
    empaque_id: str | None = None
    freno_actual_id: str | None = None
    historial_movimientos: list[Reemplazo] | None = None

    @classmethod
    def from_initial_input(
        cls,
        data: InitialCabezalInput,
        *,
        ubicacion: str | None = None,
    ) -> "CabezalCreateRequest":
        return cls(
            id=data.id,
            tipo="Cabezal",
            estado=data.estado,
            ubicacion=ubicacion,
            freno_actual_id=data.freno_id,
        )


class CabezalUpdateRequest(CabezalCreateRequest):
    pass


class CaseteraCreateRequest(BaseModel):
    id: int | None = None
    numero: int | None = None
    tipo: Literal["Casetera"] | None = "Casetera"
    estado: Status | None = None
    ubicacion: str | None = None
    empaque_id: str | None = None

    @classmethod
    def from_initial_input(
        cls,
        data: InitialCaseteraInput,
        *,
        ubicacion: str | None = None,
    ) -> "CaseteraCreateRequest":
        return cls(
            numero=data.id,
            tipo="Casetera",
            estado=data.estado,
            ubicacion=ubicacion,
        )


class CaseteraUpdateRequest(CaseteraCreateRequest):
    pass


class FrenoCreateRequest(BaseModel):
    id: str | None = None
    tipo: Literal["Freno"] | None = "Freno"
    fecha_inicio: str | None = None
    estado: Status | None = None
    cabezal_id: str | None = None
    ubicacion: str | None = None
    empaque_id: str | None = None

    @classmethod
    def from_initial_input(
        cls,
        data: InitialCabezalInput,
        *,
        ubicacion: str | None = None,
    ) -> "FrenoCreateRequest":
        return cls(
            id=data.freno_id,
            tipo="Freno",
            fecha_inicio=data.freno_fecha_inicio,
            estado=data.freno_estado or data.estado,
            cabezal_id=data.id,
            ubicacion=ubicacion,
        )


class FrenoUpdateRequest(FrenoCreateRequest):
    pass


class ConsumibleCreateRequest(BaseModel):
    id: str | None = None
    nombre: str | None = None
    stock: int | None = None
    es_critico: bool | None = None
    stock_minimo: int | None = None


class ConsumibleUpdateRequest(ConsumibleCreateRequest):
    pass


class TecnicoCreateRequest(BaseModel):
    id: str | None = None
    nombre: str | None = None
    ultima_conexion: str | None = None
    estado: StatusTecnico | None = None
    cumpleanos: str | None = None
    rol: RolType | None = None
    email: str | None = None
    password: str | None = None


class TecnicoUpdateRequest(TecnicoCreateRequest):
    pass


class AuditEntryCreateRequest(BaseModel):
    id: str | None = None
    timestamp: str | None = None
    userId: str | None = None
    userName: str | None = None
    userRole: str | None = None
    category: AuditCategory | None = None
    action: AuditAction | None = None
    targetId: str | None = None
    targetName: str | None = None
    details: str | None = None
    previousValue: str | int | None = None
    newValue: str | int | None = None
    metadata: dict[str, str | int | float | bool | None] | None = None


class EnumsResponse(BaseModel):
    payload: dict[str, dict[str, str]]


class UnvisitedAlert(BaseModel):
    empaque_id: str
    empaque_nombre: str
    ultima_visita: str | None = None
    dias_sin_visita: int


class LowStockAlert(BaseModel):
    consumible_id: str
    nombre: str
    stock: int
    stock_minimo: int


class TecnicoStats(BaseModel):
    tecnico_id: str
    tecnico_nombre: str
    total_horas_visitas: float
    total_reemplazos: int
    total_cambios_freno: int
    total_servicios: int
    estado: StatusTecnico

class EquipmentByLocationResponse(BaseModel):
    empaque_id: str
    cabezales: list[Cabezal]
    caseteras: list[Casetera]
    frenos: list[Freno]
    total: int


class MovimientoCreateRequest(BaseModel):
    machine_id: str | int
    machine_type: MachineType
    fecha: str
    tecnico_nombre: str
    motivo: str
    origen: str
    destino: str


class ServiceCreateResponse(BaseModel):
    success: bool
    service_id: str


class DashboardStats(BaseModel):
    empaques: int
    machines: int
    pending_visits: int
    low_stock_alerts: int


class ProviderTelemetry(BaseModel):
    status: str
    generated_at: str
    machine_count: int
