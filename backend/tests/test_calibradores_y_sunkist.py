from __future__ import annotations

import os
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

    def _create_sunkist_calibrador(
        self,
        empaque_id: str = "emp-1",
        ubicacion: str = "Linea Limones Nave A",
    ) -> dict[str, object]:
        payload = {
            "empaque_id": empaque_id,
            "marca": "Sunkist",
            "fecha_instalacion": "2024-04-10",
            "lineas": 8,
            "ubicacion": ubicacion,
            "tipo_maquina": "Sunkist Compac 8L",
            "L": 8.0,
            "D": 14.0,
            "w_o_p": "W",
        }
        res = self.client.post("/core/calibradores", json=payload)
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def test_calibrador_crud_and_brand_validation(self) -> None:
        created = self._create_sunkist_calibrador()
        cal_id = str(created["id"])
        self.assertEqual(created["marca"], "Sunkist")
        self.assertEqual(created["w_o_p"], "W")

        tomra_res = self.client.post(
            "/core/calibradores",
            json={
                "empaque_id": "emp-1",
                "marca": "Tomra",
                "fecha_instalacion": "2025-01-15",
                "lineas": 6,
                "ubicacion": "Nave B",
            },
        )
        self.assertEqual(tomra_res.status_code, 200, tomra_res.text)

        reemoon_res = self.client.post(
            "/core/calibradores",
            json={
                "empaque_id": "emp-2",
                "marca": "Reemoon",
                "fecha_instalacion": "",
                "lineas": 4,
                "ubicacion": "Nave C",
            },
        )
        self.assertEqual(reemoon_res.status_code, 200, reemoon_res.text)
        self.assertIsNone(reemoon_res.json()["fecha_instalacion"])

        # Invalid: Sunkist fields on Tomra
        bad_tomra = self.client.post(
            "/core/calibradores",
            json={
                "empaque_id": "emp-1",
                "marca": "Tomra",
                "fecha_instalacion": "2025-01-15",
                "lineas": 6,
                "ubicacion": "Nave X",
                "w_o_p": "P",
            },
        )
        self.assertEqual(bad_tomra.status_code, 422)

        # Invalid: w_o_p value outside W | P
        bad_wop = self.client.post(
            "/core/calibradores",
            json={
                "empaque_id": "emp-1",
                "marca": "Sunkist",
                "fecha_instalacion": "2025-01-15",
                "lineas": 6,
                "ubicacion": "Nave Y",
                "w_o_p": "WP",
            },
        )
        self.assertEqual(bad_wop.status_code, 422)

        # List with filter
        list_sunkist = self.client.get("/core/calibradores?empaque_id=emp-1&marca=Sunkist")
        self.assertEqual(list_sunkist.status_code, 200)
        self.assertEqual(len(list_sunkist.json()), 1)

        # Update Sunkist w_o_p W -> P
        upd = self.client.put(
            f"/core/calibradores/{cal_id}",
            json={"w_o_p": "P", "ubicacion": "Linea Limones Nave A2"},
        )
        self.assertEqual(upd.status_code, 200, upd.text)
        self.assertEqual(upd.json()["w_o_p"], "P")
        self.assertEqual(upd.json()["ubicacion"], "Linea Limones Nave A2")

        # Delete
        del_res = self.client.delete(f"/core/calibradores/{cal_id}")
        self.assertEqual(del_res.status_code, 200)
        self.assertTrue(del_res.json()["success"])
        self.assertEqual(self.client.get(f"/core/calibradores/{cal_id}").status_code, 404)

    def test_report_options_for_empaque(self) -> None:
        self._create_sunkist_calibrador(empaque_id="emp-1", ubicacion="Calibrador Principal")
        self.client.post(
            "/core/calibradores",
            json={
                "empaque_id": "emp-1",
                "marca": "Tomra",
                "fecha_instalacion": "2025-01-15",
                "lineas": 4,
                "ubicacion": "Calibrador Tomra 1",
            },
        )

        res = self.client.get("/core/empaques/emp-1/report-options")
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertTrue(body["tiene_sinclair"])
        self.assertEqual(body["tipos_reporte_disponibles"], ["sinclair", "sunkist"])
        self.assertEqual(body["marcas_calibradores_disponibles"], ["Sunkist", "Tomra"])
        sunkist_list = body["calibradores_por_marca"]["Sunkist"]
        self.assertEqual(len(sunkist_list), 1)
        self.assertEqual(sunkist_list[0]["ubicacion"], "Calibrador Principal")
        self.assertEqual(sunkist_list[0]["tipo_maquina"], "Sunkist Compac 8L")
        self.assertEqual(sunkist_list[0]["L"], 8.0)
        self.assertEqual(sunkist_list[0]["D"], 14.0)
        self.assertEqual(sunkist_list[0]["w_o_p"], "W")

        # Empaque 2 has neither bancos nor calibradores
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
        self.assertEqual(body["empresa"][-1]["campo"], "disponibilidad_repuestos")
        self.assertEqual(body["empresa"][-1]["campo_ok"], "disponibilidad_repuestos_ok")
        self.assertEqual(body["sunkist"][-1]["campo"], "backup")
        self.assertEqual(body["sunkist"][-1]["campo_ok"], "backup_ok")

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
        calibrador_id: str | None,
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
            "calibrador_id": calibrador_id,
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

    def test_create_sinclair_backwards_compat_and_sunkist_visit(self) -> None:
        # 1) Sinclair sin tipo_reporte (retrocompatible)
        sin_res = self.client.post("/visits", json=self._sinclair_payload(visit_id="vis-sin-1"))
        self.assertEqual(sin_res.status_code, 200, sin_res.text)
        sin_body = sin_res.json()
        self.assertIsNotNone(sin_body["reporte"])
        self.assertIsNone(sin_body["reporte_sunkist"])
        self.assertEqual(sin_body["visita"]["tipo_reporte"], "sinclair")

        # 2) Sunkist contiguo (10:00 a 11:30) con calibrador_id (autocompleta datos)
        cal = self._create_sunkist_calibrador(ubicacion="Nave Limon 1")
        sun_res = self.client.post(
            "/visits",
            json=self._sunkist_payload(
                str(cal["id"]),
                visit_id="vis-sun-1",
                hora_inicio="10:00",
                hora_fin="11:30",
            ),
        )
        self.assertEqual(sun_res.status_code, 200, sun_res.text)
        sun_body = sun_res.json()
        self.assertIsNone(sun_body["reporte"])
        rep = sun_body["reporte_sunkist"]
        self.assertIsNotNone(rep)
        self.assertEqual(rep["ubicacion_maquina"], "Nave Limon 1")
        self.assertEqual(rep["tipo_maquina"], "Sunkist Compac 8L")
        self.assertEqual(rep["L"], 8.0)
        self.assertEqual(rep["D"], 14.0)
        self.assertEqual(rep["w_o_p"], "W")
        self.assertTrue(rep["fuera_de_hora"])
        self.assertEqual(rep["tiempo_servicio"], 1.5)
        self.assertEqual(rep["tiempo_viaje"], 0.75)
        self.assertFalse(rep["items_cliente"]["eyectores_ok"])
        self.assertEqual(rep["items_cliente"]["eyectores"], "Cambiar 2 eyectores linea 3")
        self.assertTrue(rep["items_cliente"]["disponibilidad_repuestos_ok"])
        self.assertTrue(rep["items_cliente"]["solenoides_ok"])
        self.assertTrue(rep["items_sunkist"]["balance_lineas_ok"])
        self.assertTrue(rep["items_sunkist"]["backup_ok"])
        self.assertEqual(rep["items_sunkist"]["backup"], "OK en disco externo")
        self.assertEqual(len(rep["muestreos"]), 2)
        self.assertEqual(rep["muestreos"][0]["tipo"], "Limon")

        # 3) Idempotencia por id
        idem = self.client.post(
            "/visits",
            json=self._sunkist_payload(str(cal["id"]), visit_id="vis-sun-1"),
        )
        self.assertEqual(idem.status_code, 200)
        self.assertEqual(idem.json()["reporte_sunkist"]["id"], rep["id"])

        # 4) Filtro por tipo_reporte
        only_sun = self.client.get("/visits?tipo_reporte=sunkist")
        self.assertEqual(only_sun.status_code, 200)
        self.assertEqual(len(only_sun.json()), 1)
        self.assertEqual(only_sun.json()[0]["id"], "vis-sun-1")

        only_sin = self.client.get("/visits?tipo_reporte=sinclair")
        self.assertEqual(only_sin.status_code, 200)
        self.assertEqual(len(only_sin.json()), 1)
        self.assertEqual(only_sin.json()[0]["id"], "vis-sin-1")

    def test_sunkist_business_validations_and_sync_batch(self) -> None:
        cal_emp2 = self._create_sunkist_calibrador(empaque_id="emp-2", ubicacion="Sur 1")
        tomra_emp1 = self.client.post(
            "/core/calibradores",
            json={
                "empaque_id": "emp-1",
                "marca": "Tomra",
                "fecha_instalacion": "2025-01-15",
                "lineas": 4,
                "ubicacion": "Tomra 1",
            },
        ).json()

        # Calibrador de otro empaque -> 400
        wrong_emp = self.client.post(
            "/visits/sunkist",
            json=self._sunkist_payload(str(cal_emp2["id"]), numero="LC2612ERR1"),
        )
        self.assertEqual(wrong_emp.status_code, 400)

        # Calibrador Tomra para reporte Sunkist -> 400
        wrong_brand = self.client.post(
            "/visits/sunkist",
            json=self._sunkist_payload(str(tomra_emp1["id"]), numero="LC2612ERR2"),
        )
        self.assertEqual(wrong_brand.status_code, 400)

        # Consulta directa 1:1 por columna especifica + muestreos y repuestos opcionales
        cal_emp1 = self._create_sunkist_calibrador(empaque_id="emp-1", ubicacion="Norte 1")

        # Validaciones obligatorias -> 422 si falta firma, operador o item sin OK/texto
        missing_sig = self._sunkist_payload(str(cal_emp1["id"]), numero="LC2612MISS1")
        missing_sig["firma_cliente"] = "   "
        self.assertEqual(self.client.post("/visits/sunkist", json=missing_sig).status_code, 422)

        missing_op = self._sunkist_payload(str(cal_emp1["id"]), numero="LC2612MISS2")
        missing_op["operador"] = ""
        self.assertEqual(self.client.post("/visits/sunkist", json=missing_op).status_code, 422)

        missing_item = self._sunkist_payload(str(cal_emp1["id"]), numero="LC2612MISS3")
        sunkist_items = dict(missing_item["items_sunkist"])  # type: ignore[arg-type]
        sunkist_items["backup_ok"] = False
        sunkist_items["backup"] = "   "
        missing_item["items_sunkist"] = sunkist_items
        self.assertEqual(self.client.post("/visits/sunkist", json=missing_item).status_code, 422)

        empty_muestreo_payload = self._sunkist_payload(
            str(cal_emp1["id"]),
            numero="LC2612DUP1",
            hora_inicio="08:00",
            hora_fin="09:30",
        )
        empty_muestreo_payload["muestreos"] = []
        empty_muestreo_payload["repuestos_provistos"] = ""
        ok_res = self.client.post(
            "/visits/sunkist",
            json=empty_muestreo_payload,
        )
        self.assertEqual(ok_res.status_code, 200, ok_res.text)
        self.assertEqual(ok_res.json()["reporte_sunkist"]["muestreos"], [])
        self.assertEqual(ok_res.json()["reporte_sunkist"]["repuestos_provistos"], "")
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
            json=self._sunkist_payload(
                str(cal_emp1["id"]),
                numero="LC2612DUP1",
                hora_inicio="10:00",
                hora_fin="11:00",
            ),
        )
        self.assertEqual(dup_num.status_code, 409)

        # sync_batch mixto Sinclair + Sunkist + error capturado en franjas sin superposicion
        batch_payload = {
            "visits": [
                self._sinclair_payload(
                    visit_id="batch-sin-1",
                    include_tipo=True,
                    numero="LC2612BATCH0",
                    hora_inicio="13:00",
                    hora_fin="14:30",
                ),
                self._sunkist_payload(
                    str(cal_emp1["id"]),
                    visit_id="batch-sun-1",
                    numero="LC2612BATCH1",
                    hora_inicio="15:00",
                    hora_fin="16:30",
                ),
                self._sunkist_payload(
                    str(cal_emp2["id"]),
                    visit_id="batch-sun-err",
                    numero="LC2612BATCH2",
                    hora_inicio="17:00",
                    hora_fin="18:30",
                ),
            ]
        }
        batch_res = self.client.post("/visits/sync-batch", json=batch_payload)
        self.assertEqual(batch_res.status_code, 200, batch_res.text)
        batch_body = batch_res.json()
        self.assertEqual(len(batch_body["synced"]), 2)
        self.assertEqual(len(batch_body["errors"]), 1)

    def test_filter_today_visits_remote_assistance_and_sunkist_l_lines_sync(self) -> None:
        # 1) Calibrador Sunkist creado solo con L (sin enviar 'lineas') sincroniza lineas = int(L)
        cal_res = self.client.post(
            "/core/calibradores",
            json={
                "empaque_id": "emp-1",
                "marca": "Sunkist",
                "ubicacion": "Nave L Sync",
                "tipo_maquina": "Compac 10L",
                "L": 10.0,
                "D": 16.0,
                "w_o_p": "P",
            },
        )
        self.assertEqual(cal_res.status_code, 200, cal_res.text)
        cal_data = cal_res.json()
        self.assertEqual(cal_data["lineas"], 10)
        self.assertEqual(cal_data["L"], 10.0)
        cal_id = str(cal_data["id"])

        # 2) Sinclair con asistencia_remota=True en fecha 2026-12-15 agrega nota sin duplicar
        first_sin = self._sinclair_payload(
            visit_id="vis-rem-sin",
            numero="LC2612REM1",
            hora_inicio="08:00",
            hora_fin="10:00",
            fecha="2026-12-15T10:00:00",
            asistencia_remota=True,
            comentarios="Ajuste por acceso remoto",
        )
        first_res = self.client.post("/visits", json=first_sin)
        self.assertEqual(first_res.status_code, 200, first_res.text)
        first_comments = first_res.json()["reporte"]["comentarios"]
        self.assertTrue(first_comments.endswith("Asistencia remota."))
        self.assertEqual(first_comments.lower().count("asistencia remota"), 1)

        # 3) Segunda visita mismo dia (2026-12-15) + Sunkist con asistencia_remota en 2026-12-16
        second_sin = self._sinclair_payload(
            visit_id="vis-day15-2",
            numero="LC2612D152",
            hora_inicio="08:30",
            hora_fin="09:30",
            tecnico_ids=["tec-2"],
            fecha="2026-12-15T18:00:00",
        )
        self.assertEqual(self.client.post("/visits", json=second_sin).status_code, 200)

        next_day_sun = self._sunkist_payload(
            cal_id,
            visit_id="vis-rem-sun",
            numero="LC2612REM2",
            hora_inicio="08:30",
            hora_fin="10:30",
            fecha="2026-12-16T10:30:00",
            asistencia_remota=True,
            trabajo_realizado="Revision de parametros.",
        )
        sun_ok = self.client.post("/visits", json=next_day_sun)
        self.assertEqual(sun_ok.status_code, 200, sun_ok.text)
        trabajo = sun_ok.json()["reporte_sunkist"]["trabajo_realizado"]
        self.assertTrue(trabajo.endswith("Asistencia remota."))
        self.assertIn("Revision de parametros.", trabajo)

        # 4) Filtro por fecha YYYY-MM-DD trae unicamente las visitas del dia 2026-12-15
        today_only = self.client.get("/visits/filter/date-range?start=2026-12-15&end=2026-12-15")
        self.assertEqual(today_only.status_code, 200, today_only.text)
        today_ids = {v["id"] for v in today_only.json()}
        self.assertEqual(today_ids, {"vis-rem-sin", "vis-day15-2"})
        self.assertNotIn("vis-rem-sun", today_ids)


if __name__ == "__main__":
    unittest.main()
