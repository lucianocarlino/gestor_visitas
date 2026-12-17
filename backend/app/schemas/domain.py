from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, JsonValue, field_validator, model_validator

from app.schemas.sunkist import (
    ReporteSunkist,
    SistemaCalibrador,
    SistemaCalibradorInput,
    TipoReporte,
)


class Status(str, Enum):
    PENDING = "Pendiente"
    READY = "Listo"
    USING = "En uso"


class CodigoMotivo(str, Enum):
    SRT = "Rutina"
    SPR = "Pretemporada"
    SPO = "Postemporada"
    SOH = "Revision"
    UEM = "Emergencia"
    UIN = "Instalacion"
    URM = "Retirada"
    UUP = "Actualizacion"


class CodigoOrden(str, Enum):
    CTR = "Cliente/Operador"
    SZR = "Calibrador"
    FC = "Condición de fruta"
    EWS = "Equipo dentro de especificaciones"
    CF = "Fallo de los componentes"
    ADJ = "Ajuste necesario"
    LF = "Problema con las etiquetas"
    LDM = "Recepcion/Alamcenaje de etiquetas"
    PD = "Daño fisico"


class CodigoResolucion(str, Enum):
    _100 = "Frame"
    _103 = "Interface"
    _105 = "Sizer Speed"
    _110 = "Guards / Covers"
    _120 = "Electrical Cabling"
    _121 = "Ground Straps"
    _122 = "Electrical Supply - labeller"
    _123 = "Contactor / Overlaod Trip/ Failure"
    _130 = "Pressure / Vaccum Tube"
    _131 = "Rotary Head (Hexagono)"
    _140 = "Scanners / Sensors (SP)"
    _150 = "Timing Sys [Sync & Interface]"
    _151 = "Encoder Tyre"
    _152 = "Speed Sync Board (Placa)"
    _153 = "Interface Board (Placa)"
    _154 = "Main Control Board (Placa)"
    _155 = "Arm Control Board"
    _157 = "Inverter (Variador)"
    _160 = "Traverse Arm"
    _161 = "Zero Block / Magnet"
    _162 = "Blue Track"
    _170 = "Drive Gear Box (Motor - eje)"
    _180 = "E-Stops (Golpe puño)"
    _190 = "Jacks - head adjustement (Altura banco)"
    _200 = "BVC"
    _201 = "Bearings Pump"
    _202 = "Bearings Motor"
    _210 = "Impellor"
    _220 = "Motor"
    _230 = "Vacuum (Reg vacío)"
    _240 = "Pressure (Reg presión)"
    _250 = "Hoses (Mangueras)"
    _260 = "Belt (Correa)"
    _270 = "Cover (Tapa)"
    _280 = "Mounting Hardware"
    _290 = "Dust Filter"
    _300 = "TTA / Chop and Blow"
    _301 = "Impellor (Cuchilla)"
    _302 = "Blockage"
    _310 = "Hand Guard"
    _320 = "Motor"
    _340 = "Cloth / Ploy Bags"
    _341 = "Skirts"
    _342 = "Retaining Straps"
    _350 = "Hoses"
    _360 = "Take Away Tubes"
    _400 = "Applicators"
    _410 = "Main body [Housing]"
    _420 = "Twin Carn (Leva)"
    _421 = "Latch (Gatillo)"
    _423 = "Spring (Resortes)"
    _430 = "CB4 Clutch (Clutch)"
    _431 = "Input Hub"
    _432 = "Drive Spring (Delante)"
    _433 = "Brake Spring (Atrás)"
    _434 = "Two Stop Collar"
    _435 = "Solenoid"
    _436 = "Spring"
    _440 = "PSI4 / Stop Clutch"
    _441 = "Spring (Resorte)"
    _442 = "Index (Indice)"
    _443 = "Stop Shaft Gear Assy"
    _450 = "Final Drive Gear"
    _451 = "Lay Shaft Gear (Negro)"
    _452 = "Idler Gear Assy"
    _453 = "Input Gear Assy (32 dientes)"
    _460 = "Bellows (Fuelles)"
    _461 = "Check Valves"
    _462 = "Diffusers"
    _470 = "Timing Beit (Correa)"
    _480 = "Micro Switches"
    _490 = "Electrical Socket (Toma corriente)"
    _640 = "Slide Tubes / O-Rings"
    _500 = "Carriages"
    _510 = "Frame / Plate"
    _520 = "Stepper Drive Module"
    _530 = "Stepper Motor"
    _540 = "Carriage Board"
    _560 = "Ribbon Cables"
    _600 = "Cassettes"
    _610 = "Body"
    _611 = "Stipper Plate (Brazo)"
    _612 = "Spring and Stop Screw"
    _613 = "Cam Follower (Rodillo p/ leva)"
    _614 = "Scollop Plates & Wheel Assy"
    _620 = "On / Off Push Button"
    _630 = "Sprocket Wheel (Pinches)"
    _650 = "Tension Arm (Freno)"
    _660 = "Control Rollers (Rodillo pinches)"
    _690 = "Flanges (Discos)"
    _695 = "Body Damage"
    _700 = "Tray Labelers"
    _710 = "Drive Belts"
    _720 = "Drive Motor"
    _730 = "Conveyor Belts"
    _735 = "CR4 Belt Calibration"
    _740 = "Pressure / Vaccum Tubes"
    _750 = "Programming"
    _770 = "Pattern Adjustments"
    _780 = "Pattern Creation"
    _790 = "Global Adjustments"
    _800 = "VRS"
    _810 = "Computer Screen"
    _830 = "Panels"
    _900 = "iQ"
    _910 = "Bellows and Sensor"
    _920 = "Spring and Solenoid"
    _950 = "Total Solution Carrier"

class CodigoTipoServicio(str, Enum):
    Y = "En emplazamiento"
    X = "Taller"
    T = "Formacion"


class Vehiculo(str, Enum):
    AMAROK = "Amarok - AE 950 BZ"
    CHINO = "Chino - AE 593 EC"
    PARTICULAR = "Particular"
    SIN_VEHICULO = "Sin vehículo"


def _normalize_vehiculo(value: object) -> object:
    if isinstance(value, Vehiculo):
        return value
    raw = str(value or "").strip()
    legacy_map = {
        "Amarok": Vehiculo.AMAROK,
        "Chino": Vehiculo.CHINO,
        "Particular": Vehiculo.PARTICULAR,
        "Sin vehiculo": Vehiculo.SIN_VEHICULO,
        "Sin vehículo": Vehiculo.SIN_VEHICULO,
    }
    return legacy_map.get(raw, value)


class StatusTecnico(str, Enum):
    DISPONIBLE = "Disponible"
    VACACIONES = "Vacaciones"


MachineType = Literal["Cabezal", "Casetera", "Freno"]
RolType = Literal["tecnico", "admin"]
RetiradoInstaladoType = Literal["Cabezal", "Casetera"]
SyncStatus = Literal["synced", "pending"]
AuditCategory = Literal["machine", "consumable", "visit", "empaque", "system"]
AuditAction = Literal[
    "CREATE",
    "UPDATE",
    "DELETE",
    "STATUS_CHANGE",
    "REPLACE",
    "BRAKE_SWAP",
    "SERVICE",
    "RELOCATION",
    "RESTOCK",
    "THRESHOLD_CHANGE",
    "CRITICAL_TOGGLE",
    "BATCH_SYNC",
]


def _normalize_codigo_motivo_list(value: object) -> list[CodigoMotivo]:
    if isinstance(value, list):
        raw_items = value
    elif isinstance(value, str):
        raw_items = [part.strip() for part in value.split(",") if part.strip()]
    elif isinstance(value, CodigoMotivo):
        raw_items = [value]
    else:
        raw_items = []

    resolved: list[CodigoMotivo] = []
    for item in raw_items:
        if isinstance(item, CodigoMotivo):
            resolved.append(item)
            continue
        item_str = str(item).strip()
        if not item_str:
            continue
        if item_str in CodigoMotivo.__members__:
            resolved.append(CodigoMotivo[item_str])
            continue
        matched = next(
            (member for member in CodigoMotivo if member.value.lower() == item_str.lower()),
            None,
        )
        if matched is not None:
            resolved.append(matched)
        else:
            resolved.append(CodigoMotivo(item_str))

    return resolved if resolved else [CodigoMotivo.SRT]


class Banco(BaseModel):
    id: str
    fecha_instalacion: str
    lineas: int


class InitialCabezalInput(BaseModel):
    id: str
    estado: Status | None = None
    freno_id: str | None = None
    freno_estado: Status | None = None
    freno_fecha_inicio: str | None = None


class InitialCaseteraInput(BaseModel):
    id: int
    estado: Status | None = None


class CreateEmpaqueDTO(BaseModel):
    id: str | None = None
    nombre: str
    ubicacion: str
    latitud: float
    longitud: float
    servicio: bool
    distancia: float
    bancos: list[Banco]
    cabezales: list[InitialCabezalInput] | None = None
    caseteras: list[InitialCaseteraInput] | None = None
    sistemas_calibradores: list[SistemaCalibradorInput] | None = None

class Empaque(BaseModel):
    id: str
    nombre: str
    ubicacion: str
    latitud: float
    longitud: float
    servicio: bool
    distancia: float
    bancos: list[Banco]
    sistemas_calibradores: list[SistemaCalibrador] = Field(default_factory=list)
    ultima_visita: str | None = None


class Tecnico(BaseModel):
    id: str
    nombre: str
    ultima_conexion: str
    estado: StatusTecnico
    cumpleanos: str
    rol: RolType
    email: str
    password: str | None = None

class Reemplazo(BaseModel):
    id: str
    fecha: str
    motivo: str
    retirado_id: str | None = None
    retirado_tipo: RetiradoInstaladoType | None = None
    instalado_id: str
    instalado_tipo: RetiradoInstaladoType
    empaque_id: str
    empaque_nombre: str
    tecnico_id: str | None = None
    tecnico_nombre: str | None = None


class ConsumibleItem(BaseModel):
    consumible_id: str
    nombre: str
    cantidad: int

class Servicio(BaseModel):
    id: str
    machine_id: str
    machine_type: MachineType
    fecha: str
    resumen: str
    trabajo_hecho: str
    consumibles: list[ConsumibleItem]
    tecnico_id: str | None = None
    tecnico_nombre: str | None = None


class Movimiento(BaseModel):
    id: str
    machine_id: str
    machine_type: MachineType
    fecha: str
    tecnico_id: str | None = None
    tecnico_nombre: str
    motivo: str
    origen: str
    destino: str



class Cabezal(BaseModel):
    id: str
    tipo: Literal["Cabezal"]
    estado: Status
    ubicacion: str
    freno_actual_id: str | None = None
    historial_reemplazos: list[Reemplazo] | None
    historial_servicios: list[Servicio] | None
    historial_movimientos: list[Movimiento] | None


class Casetera(BaseModel):
    id: int
    tipo: Literal["Casetera"]
    estado: Status
    ubicacion: str
    historial_reemplazos: list[Reemplazo] | None
    historial_servicios: list[Servicio] | None
    historial_movimientos: list[Movimiento] | None

class Cambio(BaseModel):
    id: str
    fecha: str
    motivo: str
    lugar: str
    retirado_freno_id: str | None = None
    instalado_freno_id: str
    cabezal_id: str
    tecnico_id: str | None = None
    tecnico_nombre: str | None = None


class Freno(BaseModel):
    id: str
    tipo: Literal["Freno"]
    fecha_inicio: str
    estado: Status
    cabezal_id: str | None = None
    ubicacion: str
    historial_cambios: list[Cambio] | None
    historial_servicios: list[Servicio] | None
    historial_movimientos: list[Movimiento] | None

class Consumible(BaseModel):
    id: str
    nombre: str
    stock: int
    es_critico: bool
    stock_minimo: int

class ItemEstructura(BaseModel):
    numero_de_serie: str
    codigo_motivo: list[CodigoMotivo]
    codigo_origen: CodigoOrden
    codigo_res: CodigoResolucion | str = ""
    numero_partes: str
    cantidad: str
    otras_acciones: str
    pct_etiquetado_esperado: float
    pct_etiquetado_real: float
    tiempo_servicio: float

    @field_validator("codigo_motivo", mode="before")
    @classmethod
    def validate_codigo_motivo(cls, value: object) -> list[CodigoMotivo]:
        return _normalize_codigo_motivo_list(value)

    @field_validator("codigo_res", mode="before")
    @classmethod
    def validate_codigo_res(cls, value: object) -> CodigoResolucion | str:
        if isinstance(value, CodigoResolucion):
            return value
        s = str(value or "").strip()
        if not s:
            return ""
        clean_key = s.lstrip("_")
        if s in CodigoResolucion.__members__:
            return CodigoResolucion[s]
        if f"_{clean_key}" in CodigoResolucion.__members__:
            return CodigoResolucion[f"_{clean_key}"]
        for member in CodigoResolucion:
            if member.value.lower() == s.lower():
                return member
        return s


class ReporteSinclair(BaseModel):
    numero: str
    codigo_motivo: list[CodigoMotivo]
    codigo_origen: CodigoOrden
    codigo_tipo_servicio: CodigoTipoServicio
    estructura: list[ItemEstructura]
    hora_inicio: str
    hora_fin: str
    fuera_de_hora: bool
    comentarios: str
    firma_cliente: str | None = None
    nombre_cliente: str
    hora_llamada: str
    produccion_etiquetada: str | None = None
    condicion_fruta: str | None = None
    created_at: str

    @field_validator("codigo_motivo", mode="before")
    @classmethod
    def validate_codigo_motivo(cls, value: object) -> list[CodigoMotivo]:
        return _normalize_codigo_motivo_list(value)


class Visita(BaseModel):
    id: str
    fecha: str
    motivo: str
    solicitado_por: str
    vehiculo: Vehiculo
    tecnicos: list[Tecnico]
    empaque: Empaque
    tipo_reporte: TipoReporte = TipoReporte.SINCLAIR
    asistencia_remota: bool = False
    reporte: ReporteSinclair | None = None
    reporte_sunkist: ReporteSunkist | None = None
    estado_sincronizacion: SyncStatus

    @field_validator("vehiculo", mode="before")
    @classmethod
    def normalize_vehiculo_field(cls, value: object) -> object:
        return _normalize_vehiculo(value)


def append_remote_assistance_note(text: str, is_remote: bool) -> str:
    """Append 'Asistencia remota.' once at the end of comments/work details."""
    if not is_remote:
        return text
    cleaned = text.strip()
    if "asistencia remota" in cleaned.lower():
        return cleaned
    return f"{cleaned}\nAsistencia remota." if cleaned else "Asistencia remota."


class CreateVisitDTO(BaseModel):
    tipo_reporte: Literal[TipoReporte.SINCLAIR] = TipoReporte.SINCLAIR
    fecha: str | None = None
    vehiculo: Vehiculo
    empaque_id: str
    tecnico_ids: list[str]
    codigo_motivo: list[CodigoMotivo]
    codigo_origen: list[CodigoOrden]
    codigo_tipo_servicio: CodigoTipoServicio
    solicitado_por: str
    motivo: str
    hora_inicio: str
    hora_fin: str
    fuera_de_hora: bool
    asistencia_remota: bool = False
    comentarios: str
    estructura: list[ItemEstructura]
    hora_llamada: str
    nombre_cliente: str
    firma_cliente: str | None = None
    produccion_etiquetada: str | None = None
    condicion_fruta: str | None = None
    id: str | None = None
    numero: str | None = None

    @field_validator("vehiculo", mode="before")
    @classmethod
    def normalize_vehiculo_field(cls, value: object) -> object:
        return _normalize_vehiculo(value)

    @field_validator("codigo_motivo", mode="before")
    @classmethod
    def validate_codigo_motivo(cls, value: object) -> list[CodigoMotivo]:
        return _normalize_codigo_motivo_list(value)

    @model_validator(mode="after")
    def apply_remote_assistance_comment(self) -> "CreateVisitDTO":
        self.comentarios = append_remote_assistance_note(
            self.comentarios, self.asistencia_remota
        )
        return self


class CreateReeplaceDTO(BaseModel):
    retirado_id: str | None = None
    retirado_tipo: RetiradoInstaladoType | None = None
    instalado_id: str
    instalado_tipo: RetiradoInstaladoType
    empaque_id: str
    motivo: str
    tecnico_id: str | None = None

    @model_validator(mode="after")
    def validate_retired_equipment_pair(self) -> "CreateReeplaceDTO":
        if (self.retirado_id is None) != (self.retirado_tipo is None):
            raise ValueError("retirado_id y retirado_tipo deben informarse juntos")
        return self


class CreateCambioDTO(BaseModel):
    cabezal_id: str
    freno_retirado_id: str | None = None
    freno_instalado_id: str
    motivo: str
    fecha: str
    lugar: str
    empaque_id: str | None = None
    tecnico_id: str | None = None


class CreateServiceDTO(BaseModel):
    machine_id: str
    machine_type: MachineType
    fecha: str | None = None
    resumen: str
    trabajo_hecho: str
    consumibles: list[ConsumibleItem]
    tecnico_id: str | None = None


class AuditEntry(BaseModel):
    id: str
    timestamp: str
    userId: str
    userName: str
    userRole: str | None = None
    category: AuditCategory
    action: AuditAction
    targetId: str
    targetName: str
    details: str
    previousValue: str | int | None = None
    newValue: str | int | None = None
    metadata: dict[str, JsonValue] | None = None


class UserSession(BaseModel):
    user: Tecnico
    token: str
