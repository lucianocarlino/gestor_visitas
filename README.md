# Visit Manager — Sistema de Gestión de Visitas Técnicas y Equipos Sinclair

Aplicación web y móvil (Android) para la gestión integral de visitas técnicas en empaques, generación de reportes oficiales Sinclair en PDF, trazabilidad de equipos (cabezales, caseteras y frenos), control de consumibles y registro de auditoría.

---

## Funcionalidades principales

- **Visitas y Reportes Sinclair:**
  - Carga de visitas con múltiples técnicos asignados, vehículo, horarios (incluyendo fuera de hora), firma digital del cliente y detalle técnico por máquina/banco (`ItemEstructura`).
  - Generación automática de reportes en PDF con formato oficial Sinclair (`ReportLab`) y exportación masiva en `.zip` por rango de fechas (`POST /visits/export-zip`).
- **Modo Offline y Sincronización Automática:**
  - Caché local de empaques y técnicos en `IndexedDB` (`referenceDataDb`).
  - Cola persistente de visitas en `localStorage` (`OfflineSyncManager`) tanto en web como en Android (`@capacitor/network`), con sincronización automática por lote (`POST /visits/sync-batch`) al recuperar conectividad.
- **Empaques y Bancos:**
  - Gestión de empaques (ubicación, coordenadas, distancia, estado de servicio) y sus bancos instalados (`bancos`).
  - Creación inicial conjunta de cabezales, frenos y caseteras al dar de alta un empaque.
  - Alertas automáticas de empaques con más de **15 días** sin visita (`GET /core/empaques/alerts/unvisited`).
- **Trazabilidad de Equipos y Operaciones:**
  - Inventario y estado (`Listo`, `En uso`, `Pendiente`) de **Cabezales**, **Caseteras** y **Frenos**.
  - **Reemplazos** (`POST /core/operations/reemplazos`): retira un equipo al Taller (`Pendiente`) e instala otro en el Empaque (`En uso`), permitiendo también instalaciones iniciales sin equipo retirado.
  - **Cambios de Freno** (`POST /core/operations/cambios`): cambia el freno asignado a un cabezal (incluso cuando no tenía freno previo).
  - **Servicios de Taller** (`POST /core/operations/servicios`): registra reparaciones, devuelve la máquina a estado `Listo` y descuenta automáticamente el stock de los consumibles utilizados.
  - **Movimientos** (`GET/POST /core/machines/movements`): historial de traslados de máquinas.
- **Consumibles y Alertas de Stock:**
  - Control de stock (con validación `stock >= 0` en DB), umbral mínimo, marcado de insumos críticos y alertas de stock bajo (`GET /core/consumibles/alerts/low-stock`).
- **Técnicos, Autenticación y Auditoría:**
  - Gestión de técnicos (`Disponible` / `Vacaciones`, roles `tecnico` / `admin`), métricas de actividad (`GET /core/tecnicos/activity/stats`), inicio de sesión (`POST /core/auth/login`) y bitácora de auditoría (`GET/POST /core/audit-logs`).

---

## Stack tecnológico

| Capa | Tecnología |
| :--- | :--- |
| **Backend API** | Python 3.12, FastAPI, Uvicorn, Pydantic v2, ReportLab |
| **ORM y Migraciones** | SQLAlchemy 2.0, Alembic (6 migraciones, 17 tablas) |
| **Base de Datos** | PostgreSQL 16 (`psycopg2-binary`) |
| **Frontend Web** | React 19, TypeScript, Vite 6, Tailwind CSS v4, `jsPDF`, `JSZip` |
| **App Móvil Android** | Capacitor 7 (`com.carlino.gestorvisitas`), `@capacitor/network`, `@capacitor/filesystem`, `@capacitor/share` |
| **Proxy y Despliegue** | Nginx (reverse proxy `/api/` → `:8000`), Docker Compose (dev) / Windows NSSM nativo (prod) |

---

## Estructura del repositorio

```text
.
├── backend/
│   ├── app/
│   │   ├── api/            # Routers FastAPI (/visits y /core)
│   │   ├── crud/           # Repositorios de acceso a datos
│   │   ├── db/             # Configuración de sesión y Base SQLAlchemy
│   │   ├── dependencies/   # Inyección de dependencias FastAPI
│   │   ├── models/         # Modelos ORM (17 tablas)
│   │   ├── schemas/        # Contratos API y modelos Pydantic de dominio
│   │   └── services/       # Lógica de negocio y generador PDF/ZIP
│   ├── migrations/         # Migraciones Alembic (HEAD: a8c91d4f2b3e)
│   ├── storage/reports/    # PDFs generados en el servidor
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── android/            # Proyecto nativo Android (Capacitor)
│   ├── src/
│   │   ├── components/     # Vistas y modales (visitas, empaques, máquinas, historial, etc.)
│   │   ├── config/         # Resolución de API_BASE_URL (Web vs Android)
│   │   ├── context/        # AuthContext y NotificationContext
│   │   ├── platform/       # Conectividad y exportación nativa Capacitor
│   │   ├── services/       # apiClient, offlineSync y caché IndexedDB
│   │   ├── types/          # Tipos TypeScript de dominio y errores
│   │   └── utils/          # Generación de PDF en cliente
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── capacitor.config.ts
│   └── package.json
├── specs/
│   ├── spec.md             # Especificación funcional y no funcional
│   └── arquitectura.md     # Guía de despliegue en producción Windows + NSSM
├── docker-compose.yaml     # Orquestación local (PostgreSQL + Backend + Nginx)
├── modelo_dominio_db.drawio# Modelo de dominio UML y Esquema Relacional (17 tablas)
├── arquitectura.drawio     # Arquitectura de software y topologías Dev/Prod
├── estados.drawio          # Máquinas de estado UML (Equipos, Frenos, Visita, Técnico)
├── secuencia.drawio        # Diagramas de secuencia de casos de uso principales
└── main.py                 # Utilidad auxiliar de extracción/OCR de PDFs
```

---

## Cómo ejecutar el proyecto

### Opción 1: Docker Compose (recomendado para levantar todo rápido)

1. Desde la raíz del repositorio:
   ```bash
   docker compose up --build
   ```
2. Aplicar migraciones de base de datos (si el esquema aún no fue inicializado):
   ```bash
   docker compose exec backend alembic upgrade head
   ```
3. Accesos:
   - **Aplicación Web (Nginx):** `http://localhost` (puerto `80`)
   - **Backend API + Swagger UI:** `http://localhost:8000/docs`
   - **PostgreSQL:** `localhost:5433` (base `gestor_visitas`, usuario `postgres`, clave `1234`)

---

### Opción 2: Desarrollo local (sin Docker para Backend/Frontend)

#### Backend (FastAPI)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Configurar DATABASE_URL en backend/.env o variable de entorno
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend Web (React + Vite)
```powershell
cd frontend
npm install
npm run dev
```

---

### Opción 3: Compilar App Android (Capacitor)

La configuración de endpoint para Android se define en `frontend/.env.android` (por ejemplo `VITE_API_BASE_URL=http://192.168.1.70/api`).

```powershell
cd frontend
npm run cap:sync
cd android
.\gradlew assembleDebug
```
*(Si el repositorio está dentro de OneDrive y `npx cap sync` arroja `EPERM`, seguir el procedimiento detallado en [specs/arquitectura.md](specs/arquitectura.md)).*

---

## Despliegue en producción

El entorno productivo corre de forma nativa sobre **Windows 10 Enterprise LTSB** utilizando **PostgreSQL 16**, **Nginx** y servicios administrados con **NSSM** (`GestorVisitasBackend` y `GestorVisitasNginx`). El detalle completo de instalación, actualización, logs y backups está documentado en [specs/arquitectura.md](specs/arquitectura.md).

---

## Resumen de API

Documentación interactiva disponible en `/docs` (Swagger) y `/redoc` cuando el backend está activo:

- **API de Visitas (`/visits`)**
  - `POST /visits` — Crear visita, reporte Sinclair y PDF asociado.
  - `POST /visits/sync-batch` — Sincronización por lote de visitas offline.
  - `GET /visits` · `GET /visits/{id}` · `GET /visits/filter/date-range` — Consultas.
  - `POST /visits/export-zip` — Descargar `.zip` con reportes PDF filtrados por fecha.
- **API Core (`/core`)**
  - `POST /core/auth/login` — Autenticación de usuarios.
  - `GET/POST/PUT/DELETE /core/empaques` y `GET /core/empaques/alerts/unvisited`.
  - `GET/POST/PUT/DELETE /core/machines/{cabezales|caseteras|frenos}`, `GET /core/machines/location/{empaque_id}`, `GET/POST /core/machines/movements`.
  - `GET/POST /core/operations/{reemplazos|cambios|servicios}`.
  - `GET/POST/PUT/DELETE /core/consumibles`, `PATCH /core/consumibles/{id}/toggle-critical`, `POST /core/consumibles/{id}/restock`, `GET /core/consumibles/alerts/low-stock`.
  - `GET/POST/PUT/DELETE /core/tecnicos` y `GET /core/tecnicos/activity/stats`.
  - `GET/POST /core/audit-logs`.
