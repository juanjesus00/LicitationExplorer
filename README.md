# LicitaRadar

Portal de búsqueda, análisis y preparación de licitaciones públicas en España.
Backend en Django y DRF. Frontend en React, Vite y TypeScript.
El detalle funcional está en `Especificación del portal de licitaciones.md`.

## Requisitos

- Python 3.12 o superior
- Node.js 20 o superior
- Docker (para PostgreSQL y Redis), o SQLite para una prueba rápida

## Arranque en desarrollo

### 1. Servicios auxiliares (opcional con SQLite)

```bash
docker compose up -d
```

Levanta PostgreSQL 16 en el puerto 5432 y Redis 7 en el 6379.

### 2. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # ajuste los valores si hace falta
python manage.py migrate
python manage.py seed_demo    # carga datos demo (solo con DJANGO_DEBUG=true)
python manage.py runserver    # http://localhost:8000
```

Sin PostgreSQL, añada `USE_SQLITE=true` en `backend/.env`.

### 2.b. Celery (worker y beat) en local

Celery ejecuta las tareas en segundo plano. Un proceso **worker** ejecuta las tareas y un
proceso **beat** lanza cada día la importación de licitaciones nuevas de PLACSP (a las 06:00,
hora de Madrid). **Arranque Celery siempre** antes de usar la importación o las tareas diarias.
Si no está arrancado, las tareas quedan en cola.

```bash
# Linux / macOS: worker + beat en un proceso
backend/scripts/celery-local.sh

# Windows: abre dos ventanas (worker y beat)
backend\scripts\celery-local.cmd
```

En local no hace falta Redis: sin `REDIS_URL`, la cola usa la carpeta `backend/var/celery`.
En Windows, la cola local necesita `pywin32` (ya está en `requirements.txt`).
Si arranca Redis (por ejemplo con `docker compose up -d`), ponga `REDIS_URL=redis://localhost:6379/0`
en `backend/.env` y arranque así:

```bash
cd backend
celery -A config worker -l info        # Linux / macOS / Windows (con --pool=solo en Windows)
celery -A config beat -l info --schedule var/celery/celerybeat-schedule
```

Cada ejecución diaria queda registrada en el historial de importaciones del panel
(`/app/admin/importar`), con su estado, licitaciones nuevas y actualizadas.
La hora y el número de páginas se ajustan con `PLACSP_DAILY_HOUR`, `PLACSP_DAILY_MINUTE` y
`PLACSP_DAILY_PAGES`. Para probar la tarea a mano:

```bash
cd backend
python manage.py shell -c "from apps.ingestion.tasks import import_placsp; print(import_placsp.delay())"
```

### 3. Frontend

```bash
cd frontend
npm ci
cp .env.example .env
npm run dev                   # http://localhost:5173
```

Vite envía las llamadas `/api` al backend en `127.0.0.1:8000`.

## Usuarios demo

Empresa demo: **VerdeTech Canarias S.L.** (datos ficticios).

Contraseña para todos: el valor de `DEMO_PASSWORD` (por defecto `DemoLicita2026!`).

| Rol | Correo |
|-----|--------|
| Administrador de empresa | admin@verdetech.example |
| Técnico | tecnico@verdetech.example |
| Comercial | comercial@verdetech.example |
| Superadministrador | superadmin@licitaradar.example |

## Variables de entorno

Los nombres completos están en `backend/.env.example` y `frontend/.env.example`.
Nunca suba secretos reales al repositorio.

Backend (principales): `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL`, `USE_SQLITE`, `REDIS_URL`, `CORS_ALLOWED_ORIGINS`, `FRONTEND_URL`, `EMAIL_BACKEND`, `AI_PROVIDER`, `DEMO_PASSWORD`, `CELERY_TASK_ALWAYS_EAGER`, `PLACSP_DAILY_HOUR`, `PLACSP_DAILY_MINUTE`, `PLACSP_DAILY_PAGES`.

Frontend: `VITE_API_BASE_URL`, `VITE_APP_NAME`.

Las variables `STORAGE_BACKEND` y `AWS_*` de la especificación todavía no se usan. El almacenamiento es local.

## Tests

```bash
cd backend
source .venv/bin/activate
pytest                        # 29 tests del backend
```

Comprobación del frontend:

```bash
cd frontend
npm run build
```

## Documentación de la API

Con el backend en marcha: `http://localhost:8000/api/docs/`.
Todas las rutas empiezan por `/api/v1/`.

## Producción en Dokploy

El archivo `backend/docker-compose.prod.yml` tiene cuatro servicios:

- `web`: API con Gunicorn. Aplica migraciones al arrancar.
- `worker`: ejecuta las tareas de Celery (importación de licitaciones). Sin este servicio, las importaciones se quedan en cola.
- `beat`: lanza cada día la tarea `ingestion.import_placsp` (licitaciones nuevas y actualizadas de PLACSP, 06:00 hora de Madrid). Debe haber una sola réplica.
- `db`: PostgreSQL 16.
- `redis`: cola de tareas para Celery.

Pasos en Dokploy:

1. Cree una aplicación tipo *Docker Compose* y apunte al archivo `backend/docker-compose.prod.yml`.
2. Defina estas variables: `DJANGO_SECRET_KEY` (clave larga y aleatoria), `DJANGO_ALLOWED_HOSTS` (su dominio), `POSTGRES_PASSWORD`. Opcional: `AI_PROVIDER`, `AI_API_KEY`, `PLACSP_DAILY_HOUR`, `PLACSP_DAILY_MINUTE`, `PLACSP_DAILY_PAGES`.
3. Asigne el dominio y el HTTPS al servicio `web`, puerto `8000`.
4. Despliegue. No se cargan datos demo en producción.

Los servicios `web`, `worker` y `beat` deben usar la misma `REDIS_URL` y `DATABASE_URL`.
Las importaciones diarias se ven en el panel de administración (`/app/admin/importar`).

## Estructura

```
backend/   API Django (apps: accounts, companies, territories, tenders,
           matching, alerts, analysis, technical_memories, ingestion,
           billing, audit)
frontend/  Aplicación React (features por área, cliente en src/lib/api.ts)
```

## Pendiente

- Ingestión desde plataformas autonómicas (PLACSP ya está conectado por su feed Atom; las autonómicas siguen pendientes).
- Proveedor de IA real (hoy `mock`).
- Integración de Stripe y almacenamiento S3.
