from __future__ import annotations

import sys
import tempfile
import unittest
from collections.abc import Generator
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.base import Base  # noqa: E402
from app.db.session import get_db_session  # noqa: E402
from app.main import app  # noqa: E402
from app.models import (  # noqa: E402, F401
    audit,
    calibrador,
    consumable,
    location,
    machine,
    operation,
    sunkist_report,
    technician,
    visit,
)
from app.models.location import BancoModel, EmpaqueModel  # noqa: E402
from app.models.sunkist_report import ItemsClienteModel, ReporteSunkistModel  # noqa: E402
from app.models.technician import TecnicoModel  # noqa: E402


def _enable_sqlite_fks(dbapi_conn: object, _conn_record: object) -> None:
    cursor = dbapi_conn.cursor()  # type: ignore[attr-defined]
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


class CalibradoresYSunkistTests(unittest.TestCase):
    engine: Engine
    SessionLocal: sessionmaker[Session]
    temp_dir: tempfile.TemporaryDirectory[str]
    client: TestClient

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        event.listen(self.engine, "connect", _enable_sqlite_fks)
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(
            bind=self.engine, autoflush=False, expire_on_commit=False
        )

        def override_get_db() -> Generator[Session, None, None]:
            with self.SessionLocal() as session:
                try:
                    yield session
                    session.commit()
                except Exception:
                    session.rollback()
                    raise

        app.dependency_overrides[get_db_session] = override_get_db
        self.pdf_patcher = patch(
            "app.services.visit_service.PDF_STORAGE_DIR", Path(self.temp_dir.name)
        )
        self.pdf_patcher.start()
        self.client = TestClient(app)
        self._seed_base_data()

    def tearDown(self) -> None:
        self.pdf_patcher.stop()
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()
        self.temp_dir.cleanup()

    def _seed_base_data(self) -> None:
        with self.SessionLocal() as db:
            from datetime import date, datetime

            emp1 = EmpaqueModel(
                id="emp-1",
                nombre="Empaque Norte",
                ubicacion="Tucuman",
                latitud=-26.8,
                longitud=-65.2,
                servicio=True,
                distancia=12.0,
            )
            emp1.bancos = [
                BancoModel(
                    id="banco-1",
                    fecha_instalacion=date(2024, 5, 1),
                    lineas=6,
                )
            ]
            emp2 = EmpaqueModel(
                id="emp-2",
                nombre="Empaque Sur",
                ubicacion="Famailla",
                latitud=-27.0,
                longitud=-65.4,
                servicio=True,
                distancia=35.0,
            )
            tec1 = TecnicoModel(
                id="tec-1",
                nombre="Luciano Carlino",
                ultima_conexion=datetime(2026, 12, 1, 9, 0, 0),
                estado="Disponible",
                cumpleanos=date(1990, 1, 1),
                rol="tecnico",
                email="luciano@cyc.test",
                password_hash="hashed",
            )
            tec2 = TecnicoModel(
                id="tec-2",
                nombre="Marcos Gomez",
                ultima_conexion=datetime(2026, 12, 1, 9, 0, 0),
                estado="Disponible",
                cumpleanos=date(1992, 5, 10),
                rol="tecnico",
                email="marcos@cyc.test",
                password_hash="hashed",
            )
            db.add_all([emp1, emp2, tec1, tec2])
            db.commit()

    def _create_sunkist_sistema(
        self,
        empaque_id: str = "emp-1",
        ubicacion: str = "Nave Limon A",
        *,
        lineas_list: list[int] | None = None,
        extra_tomra_lineas: int | None = None,
        w_o_p: str = "W",
        drops: float = 14.0,
    ) -> dict[str, object]:
        cals: list[dict[str, object]] = [
            {
                "marca": "Sunkist",
                "fecha_instalacion": "2024-04-10",
                "lineas": lin,
                "tipo_maquina": f"Sunkist {lin}L",
                "D": drops,
                "w_o_p": w_o_p,
            }
            for lin in (lineas_list or [6])
        ]
        if extra_tomra_lineas is not None:
            cals.append(
                {
                    "marca": "Tomra",
                    "fecha_instalacion": "2025-01-15",
                    "lineas": extra_tomra_lineas,
                }
            )
        payload = {
            "empaque_id": empaque_id,
            "ubicacion": ubicacion,
            "calibradores": cals,
        }
        res = self.client.post("/core/sistemas-calibradores", json=payload)
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def test_sistema_y_calibrador_crud_y_validaciones(self) -> None:
        # Sistema mixto: 2 Sunkist de 4 lineas + 1 Tomra de 6 lineas => sistema.lineas == 14
        sis = self._create_sunkist_sistema(
            ubicacion="Linea Preseleccion",
            lineas_list=[4, 4],
            extra_tomra_lineas=6,
            w_o_p="W",
            drops=16.0,
        )
        sis_id = str(sis["id"])
        self.assertEqual(sis["lineas"], 14)
        self.assertEqual(len(sis["calibradores"]), 3)  # type: ignore[arg-type]

        # Sistema Reemoon con fecha_instalacion vacia -> None
        reemoon_sis = self.client.post(
            "/core/sistemas-calibradores",
            json={
                "empaque_id": "emp-2",
                "ubicacion": "Nave Reemoon",
                "calibradores": [
                    {
                        "marca": "Reemoon",
                        "fecha_instalacion": "",
                        "lineas": 4,
                    }
                ],
            },
        )
        self.assertEqual(reemoon_sis.status_code, 200, reemoon_sis.text)
        self.assertIsNone(reemoon_sis.json()["calibradores"][0]["fecha_instalacion"])
        self.assertEqual(reemoon_sis.json()["lineas"], 4)

        # Rechaza campos Sunkist en Tomra
        bad_tomra = self.client.post(
            "/core/calibradores",
            json={
                "sistema_calibrador_id": sis_id,
                "marca": "Tomra",
                "lineas": 4,
                "w_o_p": "P",
            },
        )
        self.assertEqual(bad_tomra.status_code, 422)

        # Rechaza agregar Sunkist al mismo sistema con D distinto -> 400
        bad_d = self.client.post(
            "/core/calibradores",
            json={
                "sistema_calibrador_id": sis_id,
                "marca": "Sunkist",
                "lineas": 2,
                "tipo_maquina": "Sunkist 2L",
                "D": 20.0,
                "w_o_p": "W",
            },
        )
        self.assertEqual(bad_d.status_code, 400)

        # Rechaza crear sistema con dos Sunkist de distinto w_o_p -> 422
        bad_wop_mix = self.client.post(
            "/core/sistemas-calibradores",
            json={
                "empaque_id": "emp-1",
                "ubicacion": "Sistema Inconsistente",
                "calibradores": [
                    {"marca": "Sunkist", "lineas": 4, "D": 12, "w_o_p": "W"},
                    {"marca": "Sunkist", "lineas": 4, "D": 12, "w_o_p": "P"},
                ],
            },
        )
        self.assertEqual(bad_wop_mix.status_code, 422)

        # Filtrar calibradores individuales por sistema
        cals_in_sis = self.client.get(f"/core/calibradores?sistema_calibrador_id={sis_id}&marca=Sunkist")
        self.assertEqual(cals_in_sis.status_code, 200)
        self.assertEqual(len(cals_in_sis.json()), 2)

        # Actualizar ubicacion del sistema
        upd_sis = self.client.put(
            f"/core/sistemas-calibradores/{sis_id}",
            json={"ubicacion": "Linea Preseleccion Norte"},
        )
        self.assertEqual(upd_sis.status_code, 200, upd_sis.text)
        self.assertEqual(upd_sis.json()["ubicacion"], "Linea Preseleccion Norte")

        # Eliminar sistema
        del_res = self.client.delete(f"/core/sistemas-calibradores/{sis_id}")
        self.assertEqual(del_res.status_code, 200)
        self.assertEqual(self.client.get(f"/core/sistemas-calibradores/{sis_id}").status_code, 404)

    def test_report_options_for_empaque(self) -> None:
        self._create_sunkist_sistema(
            empaque_id="emp-1",
            ubicacion="Sistema Principal",
            lineas_list=[4, 4],
            extra_tomra_lineas=4,
            w_o_p="P",
            drops=12.0,
        )

        res = self.client.get("/core/empaques/emp-1/report-options")
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertTrue(body["tiene_sinclair"])
        self.assertEqual(body["tipos_reporte_disponibles"], ["sinclair", "sunkist"])
        self.assertEqual(body["marcas_calibradores_disponibles"], ["Sunkist", "Tomra"])
        self.assertEqual(len(body["sistemas_calibradores"]), 1)
        sis = body["sistemas_por_marca"]["Sunkist"][0]
        self.assertEqual(sis["ubicacion"], "Sistema Principal")
        self.assertEqual(sis["lineas"], 12)
        self.assertEqual(len(sis["calibradores"]), 3)

        # Empaque 2 sin bancos ni sistemas
        res2 = self.client.get("/core/empaques/emp-2/report-options")
        self.assertEqual(res2.status_code, 200)
        self.assertFalse(res2.json()["tiene_sinclair"])
        self.assertEqual(res2.json()["tipos_reporte_disponibles"], [])

    def test_sunkist_template_endpoint(self) -> None:
        res = self.client.get("/visits/sunkist/template")
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertEqual(body["psr_default"], "TUC")
        self.assertEqual(len(body["empresa"]), 11)
        self.assertEqual(len(body["sunkist"]), 5)

    def _sinclair_payload(
        self,
        visit_id: str | None = None,
        include_tipo: bool = False,
        *,
        numero: str = "LC2612SINC01",
        hora_inicio: str = "08:00",
        hora_fin: str = "10:00",
        tecnico_ids: list[str] | None = None,
        fecha: str | None = None,
        asistencia_remota: bool = False,
        comentarios: str = "Todo OK",
    ) -> dict[str, object]:
        payload: dict[str, object] = {
            "vehiculo": "Amarok",
            "empaque_id": "emp-1",
            "tecnico_ids": tecnico_ids or ["tec-1"],
            "codigo_motivo": ["Rutina"],
            "codigo_origen": ["Cliente/Operador"],
            "codigo_tipo_servicio": "En emplazamiento",
            "solicitado_por": "Juan Perez",
            "motivo": "Mantenimiento preventivo",
            "hora_inicio": hora_inicio,
            "hora_fin": hora_fin,
            "fuera_de_hora": False,
            "asistencia_remota": asistencia_remota,
            "comentarios": comentarios,
            "estructura": [
                {
                    "numero_de_serie": "banco-1",
                    "codigo_motivo": ["Rutina"],
                    "codigo_origen": "Cliente/Operador",
                    "codigo_res": "100",
                    "numero_partes": "",
                    "cantidad": "0",
                    "otras_acciones": "Limpieza",
                    "pct_etiquetado_esperado": 95.0,
                    "pct_etiquetado_real": 96.0,
                    "tiempo_servicio": 120.0,
                }
            ],
            "hora_llamada": "07:30",
            "nombre_cliente": "Juan Perez",
            "numero": numero,
        }
        if fecha is not None:
            payload["fecha"] = fecha
        if visit_id is not None:
            payload["id"] = visit_id
        if include_tipo:
            payload["tipo_reporte"] = "sinclair"
        return payload

    def _sunkist_payload(
        self,
        sistema_calibrador_id: str,
        *,
        visit_id: str | None = None,
        numero: str = "LC2612SUNK01",
        hora_inicio: str = "10:00",
        hora_fin: str = "11:30",
        tecnico_ids: list[str] | None = None,
        fecha: str | None = None,
        asistencia_remota: bool = False,
        trabajo_realizado: str = "Calibracion de camaras",
    ) -> dict[str, object]:
        payload: dict[str, object] = {
            "tipo_reporte": "sunkist",
            "vehiculo": "Chino",
            "empaque_id": "emp-1",
            "tecnico_ids": tecnico_ids or ["tec-1"],
            "solicitado_por": "Carlos Encargado",
            "motivo": "Control optico",
            "sistema_calibrador_id": sistema_calibrador_id,
            "numero": numero,
            "psr": "TUC",
            "hora_llamada": "07:45",
            "hora_inicio": hora_inicio,
            "hora_fin": hora_fin,
            "fuera_de_hora": True,
            "asistencia_remota": asistencia_remota,
            "tiempo_servicio": 1.5,
            "tiempo_viaje": 0.75,
            "operador": "Mario",
            "trabajo_realizado": trabajo_realizado,
            "repuestos_provistos": "2 eyectores",
            "items_cliente": {
                "eyectores_ok": False,
                "eyectores": "Cambiar 2 eyectores linea 3",
                "solenoides_ok": True,
                "solenoides": "",
                "orientadores_camaras_ok": True,
                "orientadores_camaras": "",
                "orientadores_primarios_ok": True,
                "orientadores_primarios": "",
                "polines_ok": True,
                "polines": "",
                "cadena_conveyor_ok": True,
                "cadena_conveyor": "",
                "cadena_conductora_ok": True,
                "cadena_conductora": "",
                "sensor_cadena_ok": True,
                "sensor_cadena": "",
                "limpiador_polines_ok": True,
                "limpiador_polines": "",
                "limpieza_ok": True,
                "limpieza": "",
                "disponibilidad_repuestos_ok": True,
                "disponibilidad_repuestos": "Stock completo",
            },
            "items_sunkist": {
                "balance_lineas_ok": True,
                "balance_lineas": "",
                "limpieza_opticas_ok": True,
                "limpieza_opticas": "",
                "limpieza_computadoras_ok": True,
                "limpieza_computadoras": "",
                "paneles_led_ok": True,
                "paneles_led": "",
                "backup_ok": True,
                "backup": "OK en disco externo",
            },
            "muestreos": [
                {"tipo": "Limon", "cantidad": 100, "bien": 96, "mal": 4},
                {"tipo": "Mandarina", "cantidad": 50, "bien": 49, "mal": 1},
            ],
            "firma_cliente": "data:image/png;base64,iVBORw0KGgo=",
            "nombre_cliente": "Carlos Encargado",
        }
        if fecha is not None:
            payload["fecha"] = fecha
        if visit_id is not None:
            payload["id"] = visit_id
        return payload

    def test_create_sinclair_and_sunkist_sistema_aggregation(self) -> None:
        # 1) Sinclair retrocompatible + asistencia_remota persistida
        sin_res = self.client.post(
            "/visits",
            json=self._sinclair_payload(visit_id="vis-sin-1", asistencia_remota=True),
        )
        self.assertEqual(sin_res.status_code, 200, sin_res.text)
        sin_body = sin_res.json()
        self.assertEqual(sin_body["visita"]["tipo_reporte"], "sinclair")
        self.assertTrue(sin_body["visita"]["asistencia_remota"])
        self.assertTrue(sin_body["reporte"]["comentarios"].endswith("Asistencia remota."))

        # 2) Sistema con 2 calibradores Sunkist de 4 lineas + 1 Tomra de 6 lineas
        # El reporte Sunkist debe calcular L = 8.0 (solo Sunkist) y D = 14.0 (compartido, sin sumar)
        sis = self._create_sunkist_sistema(
            ubicacion="Nave Limon Dual",
            lineas_list=[4, 4],
            extra_tomra_lineas=6,
            w_o_p="W",
            drops=14.0,
        )
        sun_res = self.client.post(
            "/visits",
            json=self._sunkist_payload(str(sis["id"]), visit_id="vis-sun-1"),
        )
        self.assertEqual(sun_res.status_code, 200, sun_res.text)
        sun_body = sun_res.json()
        self.assertFalse(sun_body["visita"]["asistencia_remota"])
        rep = sun_body["reporte_sunkist"]
        self.assertIsNotNone(rep)
        self.assertEqual(rep["sistema_calibrador_id"], sis["id"])
        self.assertEqual(rep["ubicacion_maquina"], "Nave Limon Dual")
        self.assertEqual(rep["tipo_maquina"], "Sunkist 4L")
        self.assertEqual(rep["L"], 8.0)
        self.assertEqual(rep["D"], 14.0)
        self.assertEqual(rep["w_o_p"], "W")

        sunkist_pdfs = list(Path(self.temp_dir.name).glob("Reporte_Sunkist_*.pdf"))
        self.assertEqual(len(sunkist_pdfs), 1)
        self.assertTrue(sunkist_pdfs[0].read_bytes().startswith(b"%PDF"))

        # 3) Idempotencia por id
        idem = self.client.post(
            "/visits",
            json=self._sunkist_payload(str(sis["id"]), visit_id="vis-sun-1"),
        )
        self.assertEqual(idem.status_code, 200)
        self.assertEqual(idem.json()["reporte_sunkist"]["id"], rep["id"])

    def test_sunkist_business_validations_and_sync_batch(self) -> None:
        sis_emp2 = self._create_sunkist_sistema(empaque_id="emp-2", ubicacion="Sur 1")
        tomra_only = self.client.post(
            "/core/sistemas-calibradores",
            json={
                "empaque_id": "emp-1",
                "ubicacion": "Solo Tomra 1",
                "calibradores": [{"marca": "Tomra", "lineas": 4}],
            },
        ).json()

        # Sistema de otro empaque -> 400
        wrong_emp = self.client.post(
            "/visits/sunkist",
            json=self._sunkist_payload(str(sis_emp2["id"]), numero="LC2612ERR1"),
        )
        self.assertEqual(wrong_emp.status_code, 400)

        # Sistema sin calibradores Sunkist -> 400
        wrong_brand = self.client.post(
            "/visits/sunkist",
            json=self._sunkist_payload(str(tomra_only["id"]), numero="LC2612ERR2"),
        )
        self.assertEqual(wrong_brand.status_code, 400)

        sis_emp1 = self._create_sunkist_sistema(empaque_id="emp-1", ubicacion="Norte 1")

        # Validaciones obligatorias -> 422
        missing_sig = self._sunkist_payload(str(sis_emp1["id"]), numero="LC2612MISS1")
        missing_sig["firma_cliente"] = "   "
        self.assertEqual(self.client.post("/visits/sunkist", json=missing_sig).status_code, 422)

        missing_item = self._sunkist_payload(str(sis_emp1["id"]), numero="LC2612MISS3")
        sunkist_items = dict(missing_item["items_sunkist"])  # type: ignore[arg-type]
        sunkist_items["backup_ok"] = False
        sunkist_items["backup"] = "   "
        missing_item["items_sunkist"] = sunkist_items
        self.assertEqual(self.client.post("/visits/sunkist", json=missing_item).status_code, 422)

        # Muestreos y repuestos vacios permitidos + consulta 1:1 directa
        empty_muestreo_payload = self._sunkist_payload(str(sis_emp1["id"]), numero="LC2612DUP1")
        empty_muestreo_payload["muestreos"] = []
        empty_muestreo_payload["repuestos_provistos"] = ""
        ok_res = self.client.post("/visits/sunkist", json=empty_muestreo_payload)
        self.assertEqual(ok_res.status_code, 200, ok_res.text)
        with self.SessionLocal() as db:
            matched = (
                db.query(ReporteSunkistModel)
                .join(ItemsClienteModel)
                .filter(ItemsClienteModel.eyectores_ok.is_(False))
                .all()
            )
            self.assertEqual(len(matched), 1)
            self.assertEqual(matched[0].numero, "LC2612DUP1")

        # Numero duplicado -> 409
        dup_num = self.client.post(
            "/visits/sunkist",
            json=self._sunkist_payload(str(sis_emp1["id"]), numero="LC2612DUP1"),
        )
        self.assertEqual(dup_num.status_code, 409)

        # sync_batch mixto Sinclair + Sunkist + error
        batch_payload = {
            "visits": [
                self._sinclair_payload(visit_id="batch-sin-1", include_tipo=True, numero="LC2612BATCH0"),
                self._sunkist_payload(str(sis_emp1["id"]), visit_id="batch-sun-1", numero="LC2612BATCH1"),
                self._sunkist_payload(str(sis_emp2["id"]), visit_id="batch-sun-err", numero="LC2612BATCH2"),
            ]
        }
        batch_res = self.client.post("/visits/sync-batch", json=batch_payload)
        self.assertEqual(batch_res.status_code, 200, batch_res.text)
        self.assertEqual(len(batch_res.json()["synced"]), 2)
        self.assertEqual(len(batch_res.json()["errors"]), 1)

    def test_filter_today_visits_and_persisted_remote_assistance(self) -> None:
        sis = self._create_sunkist_sistema(ubicacion="Nave P", lineas_list=[4, 4], w_o_p="P")
        sis_id = str(sis["id"])

        v1 = self.client.post(
            "/visits",
            json=self._sinclair_payload(
                visit_id="vis-rem-1",
                numero="LC2612REM1",
                fecha="2026-12-15T10:00:00",
                asistencia_remota=True,
                comentarios="Acceso remoto",
            ),
        )
        self.assertEqual(v1.status_code, 200, v1.text)
        self.assertTrue(v1.json()["visita"]["asistencia_remota"])

        v2 = self.client.post(
            "/visits",
            json=self._sunkist_payload(
                sis_id,
                visit_id="vis-rem-2",
                numero="LC2612REM2",
                fecha="2026-12-16T10:30:00",
                asistencia_remota=True,
                trabajo_realizado="Revision de parametros.",
            ),
        )
        self.assertEqual(v2.status_code, 200, v2.text)
        self.assertTrue(v2.json()["visita"]["asistencia_remota"])
        self.assertTrue(v2.json()["reporte_sunkist"]["trabajo_realizado"].endswith("Asistencia remota."))

        today_only = self.client.get("/visits/filter/date-range?start=2026-12-15&end=2026-12-15")
        self.assertEqual(today_only.status_code, 200, today_only.text)
        self.assertEqual([v["id"] for v in today_only.json()], ["vis-rem-1"])
        self.assertTrue(today_only.json()[0]["asistencia_remota"])


if __name__ == "__main__":
    unittest.main()
