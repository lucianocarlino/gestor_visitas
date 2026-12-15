from __future__ import annotations

from datetime import date
from enum import Enum

from pydantic import BaseModel, Field, model_validator


class TipoReporte(str, Enum):
    SINCLAIR = "sinclair"
    SUNKIST = "sunkist"


class MarcaCalibrador(str, Enum):
    SUNKIST = "Sunkist"
    TOMRA = "Tomra"
    REEMOON = "Reemoon"


class ModoCalibradorSunkist(str, Enum):
    W = "W"
    P = "P"


class SunkistChecklistTemplateItem(BaseModel):
    campo: str
    campo_ok: str
    orden: int
    nombre: str
    descripcion: str


class SunkistChecklistTemplateResponse(BaseModel):
    psr_default: str = "TUC"
    empresa: list[SunkistChecklistTemplateItem]
    sunkist: list[SunkistChecklistTemplateItem]


SUNKIST_EMPRESA_TEMPLATE: tuple[SunkistChecklistTemplateItem, ...] = (
    SunkistChecklistTemplateItem(
        campo="eyectores",
        campo_ok="eyectores_ok",
        orden=1,
        nombre="EYECTORES",
        descripcion="Faltantes, rotos",
    ),
    SunkistChecklistTemplateItem(
        campo="solenoides",
        campo_ok="solenoides_ok",
        orden=2,
        nombre="SOLENOIDES",
        descripcion="Ubicación, prueba, eyección suave, estado.",
    ),
    SunkistChecklistTemplateItem(
        campo="orientadores_camaras",
        campo_ok="orientadores_camaras_ok",
        orden=3,
        nombre="ORIENTADORES BAJO CÁMARA",
        descripcion="Correas, tensas, faltantes, resbalan",
    ),
    SunkistChecklistTemplateItem(
        campo="orientadores_primarios",
        campo_ok="orientadores_primarios_ok",
        orden=4,
        nombre="ORIENTADORES PRIMARIOS",
        descripcion="Funcionan, inicio y final correctos",
    ),
    SunkistChecklistTemplateItem(
        campo="polines",
        campo_ok="polines_ok",
        orden=5,
        nombre="POLINES",
        descripcion="Giran correctamente, limpios, rotos, secos.",
    ),
    SunkistChecklistTemplateItem(
        campo="cadena_conveyor",
        campo_ok="cadena_conveyor_ok",
        orden=6,
        nombre="CADENA CONVEYOR",
        descripcion="Lubricación, tensión, condición, alineada",
    ),
    SunkistChecklistTemplateItem(
        campo="cadena_conductora",
        campo_ok="cadena_conductora_ok",
        orden=7,
        nombre="CADENA CONDUCTORA",
        descripcion="Lubricación, tensión, alineada, dientes",
    ),
    SunkistChecklistTemplateItem(
        campo="sensor_cadena",
        campo_ok="sensor_cadena_ok",
        orden=8,
        nombre="SENSOR DE CADENA",
        descripcion="Limpio, LED destella, ejes faltantes, torcidos",
    ),
    SunkistChecklistTemplateItem(
        campo="limpiador_polines",
        campo_ok="limpiador_polines_ok",
        orden=9,
        nombre="LIMPIADOR DE POLINES",
        descripcion="Zapatas gastadas, partes flojas",
    ),
    SunkistChecklistTemplateItem(
        campo="limpieza",
        campo_ok="limpieza_ok",
        orden=10,
        nombre="LIMPIEZA",
        descripcion="Tableros, óptica inferior, polarizadores, guardas bajo óptica",
    ),
    SunkistChecklistTemplateItem(
        campo="disponibilidad_repuestos",
        campo_ok="disponibilidad_repuestos_ok",
        orden=11,
        nombre="DISPONIBILIDAD DE PARTES DE REPUESTOS",
        descripcion="",
    ),
)

SUNKIST_PROPIA_TEMPLATE: tuple[SunkistChecklistTemplateItem, ...] = (
    SunkistChecklistTemplateItem(
        campo="balance_lineas",
        campo_ok="balance_lineas_ok",
        orden=1,
        nombre="BALANCE DE LÍNEAS",
        descripcion="+/- 10%",
    ),
    SunkistChecklistTemplateItem(
        campo="limpieza_opticas",
        campo_ok="limpieza_opticas_ok",
        orden=2,
        nombre="LIMPIEZA",
        descripcion="Interna de ópticas y lentes",
    ),
    SunkistChecklistTemplateItem(
        campo="limpieza_computadoras",
        campo_ok="limpieza_computadoras_ok",
        orden=3,
        nombre="LIMPIEZA",
        descripcion="Computadoras, monitor, impresora.",
    ),
    SunkistChecklistTemplateItem(
        campo="paneles_led",
        campo_ok="paneles_led_ok",
        orden=4,
        nombre="PANELES DE LED",
        descripcion="Iluminación, coloración de polarizadores, limpieza",
    ),
    SunkistChecklistTemplateItem(
        campo="backup",
        campo_ok="backup_ok",
        orden=5,
        nombre="ARCHIVO Y BACKUP BASE DE DATOS",
        descripcion="",
    ),
)


def build_sunkist_checklist_template() -> SunkistChecklistTemplateResponse:
    return SunkistChecklistTemplateResponse(
        empresa=list(SUNKIST_EMPRESA_TEMPLATE),
        sunkist=list(SUNKIST_PROPIA_TEMPLATE),
    )


def validate_sunkist_specific_fields(
    marca: MarcaCalibrador,
    tipo_maquina: str | None,
    L: float | None,
    D: float | None,
    w_o_p: ModoCalibradorSunkist | None,
) -> None:
    if marca == MarcaCalibrador.SUNKIST:
        return
    if any(val is not None for val in (tipo_maquina, L, D, w_o_p)):
        raise ValueError(
            "Los campos tipo_maquina, L, D y w_o_p solo aplican a calibradores marca Sunkist"
        )


class CalibradorBase(BaseModel):
    marca: MarcaCalibrador
    fecha_instalacion: str | None = None
    lineas: int | None = Field(default=None, ge=1)
    ubicacion: str = Field(min_length=1)
    tipo_maquina: str | None = None
    L: float | None = Field(default=None, ge=0)
    D: float | None = Field(default=None, ge=0)
    w_o_p: ModoCalibradorSunkist | None = None

    @model_validator(mode="after")
    def validate_calibrador_fields(self) -> CalibradorBase:
        if self.fecha_instalacion is not None:
            cleaned = self.fecha_instalacion.strip()
            self.fecha_instalacion = cleaned or None
        if self.fecha_instalacion is not None:
            date.fromisoformat(self.fecha_instalacion)
        validate_sunkist_specific_fields(
            self.marca, self.tipo_maquina, self.L, self.D, self.w_o_p
        )
        if self.marca == MarcaCalibrador.SUNKIST:
            if self.L is not None:
                if self.L < 1:
                    raise ValueError("L (Lines) debe ser mayor o igual a 1")
                self.lineas = int(round(self.L))
            elif self.lineas is not None:
                self.L = float(self.lineas)
        if self.lineas is None or self.lineas < 1:
            raise ValueError("Debe indicar la cantidad de lineas (L / Lines >= 1)")
        return self


class Calibrador(CalibradorBase):
    id: str
    empaque_id: str


class CalibradorInput(CalibradorBase):
    id: str | None = None


class CalibradorCreateRequest(CalibradorBase):
    id: str | None = None
    empaque_id: str


class CalibradorUpdateRequest(BaseModel):
    marca: MarcaCalibrador | None = None
    empaque_id: str | None = None
    fecha_instalacion: str | None = None
    lineas: int | None = Field(default=None, ge=1)
    ubicacion: str | None = Field(default=None, min_length=1)
    tipo_maquina: str | None = None
    L: float | None = Field(default=None, ge=0)
    D: float | None = Field(default=None, ge=0)
    w_o_p: ModoCalibradorSunkist | None = None

    @model_validator(mode="after")
    def validate_fecha_if_present(self) -> CalibradorUpdateRequest:
        if self.fecha_instalacion is not None:
            cleaned = self.fecha_instalacion.strip()
            self.fecha_instalacion = cleaned or None
        if self.fecha_instalacion is not None:
            date.fromisoformat(self.fecha_instalacion)
        return self


class ItemsClienteSunkist(BaseModel):
    eyectores_ok: bool = False
    eyectores: str = ""
    solenoides_ok: bool = False
    solenoides: str = ""
    orientadores_camaras_ok: bool = False
    orientadores_camaras: str = ""
    orientadores_primarios_ok: bool = False
    orientadores_primarios: str = ""
    polines_ok: bool = False
    polines: str = ""
    cadena_conveyor_ok: bool = False
    cadena_conveyor: str = ""
    cadena_conductora_ok: bool = False
    cadena_conductora: str = ""
    sensor_cadena_ok: bool = False
    sensor_cadena: str = ""
    limpiador_polines_ok: bool = False
    limpiador_polines: str = ""
    limpieza_ok: bool = False
    limpieza: str = ""
    disponibilidad_repuestos_ok: bool = False
    disponibilidad_repuestos: str = ""


class ItemsSunkist(BaseModel):
    balance_lineas_ok: bool = False
    balance_lineas: str = ""
    limpieza_opticas_ok: bool = False
    limpieza_opticas: str = ""
    limpieza_computadoras_ok: bool = False
    limpieza_computadoras: str = ""
    paneles_led_ok: bool = False
    paneles_led: str = ""
    backup_ok: bool = False
    backup: str = ""


class MuestreoFrutaSunkistInput(BaseModel):
    orden: int | None = Field(default=None, ge=1)
    tipo: str = ""
    cantidad: int = Field(default=0, ge=0)
    bien: int = Field(default=0, ge=0)
    mal: int = Field(default=0, ge=0)


class MuestreoFrutaSunkist(BaseModel):
    orden: int
    tipo: str
    cantidad: int
    bien: int
    mal: int


class ReporteSunkist(BaseModel):
    id: str
    calibrador_id: str | None = None
    numero: str
    psr: str
    hora_llamada: str
    hora_inicio: str
    hora_fin: str
    fuera_de_hora: bool
    tiempo_servicio: float
    tiempo_viaje: float
    ubicacion_maquina: str
    tipo_maquina: str
    L: float | None = None
    D: float | None = None
    w_o_p: ModoCalibradorSunkist | None = None
    llamo: str
    operador: str
    motivo_visita: str
    trabajo_realizado: str
    repuestos_provistos: str
    items_cliente: ItemsClienteSunkist
    items_sunkist: ItemsSunkist
    muestreos: list[MuestreoFrutaSunkist]
    firma_cliente: str | None = None
    nombre_cliente: str
    created_at: str | None = None
