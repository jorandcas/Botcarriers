# IFT Multi-Tenant Consultation System

Sistema multi-tenant para consultas de numeración del IFT con gestión de suscripciones, reprocesamiento automático y estadísticas detalladas.

## 🏗️ Arquitectura

```
ift_multi_tenant/
├── docker-compose.yml           # Orquestación de servicios
├── backend/                     # FastAPI + Python
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py             # Entry point FastAPI
│   │   ├── config.py           # Configuración
│   │   ├── database.py         # Conexión PostgreSQL multi-tenant
│   │   ├── models/             # Modelos de datos
│   │   │   ├── __init__.py
│   │   │   ├── tenant.py       # Modelo Tenant
│   │   │   ├── user.py         # Modelo Usuario
│   │   │   ├── consultation.py # Modelo Consultas
│   │   │   ├── consultation_result.py # Modelo Resultados
│   │   │   └── result.py       # Modelo Resultados (legacy)
│   │   ├── schemas/            # Pydantic schemas
│   │   │   ├── __init__.py
│   │   │   ├── tenant.py
│   │   │   ├── auth.py
│   │   │   └── consultation.py
│   │   ├── api/                # Endpoints API
│   │   │   ├── __init__.py
│   │   │   ├── auth.py         # Login, registro
│   │   │   ├── admin.py        # Super admin endpoints
│   │   │   ├── tenant.py       # Tenant endpoints
│   │   │   └── consultations.py # Consultas, archivos, reproceso
│   │   ├── core/               # Lógica core
│   │   │   ├── __init__.py
│   │   │   ├── auth.py         # JWT, hashing
│   │   │   ├── security.py     # Middleware seguridad
│   │   │   └── multi_tenant.py # Gestión multi-tenant
│   │   ├── tasks/              # Celery tasks
│   │   │   ├── __init__.py
│   │   │   ├── celery_app.py   # Configuración Celery
│   │   │   ├── process_consultations.py # Procesamiento y reproceso
│   │   │   └── cleanup.py      # Limpieza automática
│   │   └── utils/              # Utilidades
│   │       ├── __init__.py
│   │       ├── selenium_worker_v3.py # Selenium ultra optimizado
│   │       └── limits.py       # Control límites
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env
├── frontend/                    # HTML + Tailwind CSS + Alpine.js
│   ├── dist/
│   │   ├── index.html
│   │   ├── admin.html
│   │   ├── dashboard.html
│   │   ├── alpine.min.js      # Alpine.js local (evita bloqueos)
│   │   └── assets/
│   └── src/                    # Source para desarrollo
├── nginx/
│   └── nginx.conf
└── README.md
```

## 📋 Características

### Multi-Tenancy
- ✅ Base de datos PostgreSQL con schemas separados por tenant
- ✅ Aislamiento total de datos
- ✅ Cada tenant tiene su propia configuración

### Autenticación
- ✅ JWT tokens
- ✅ Login con email/contraseña
- ✅ Super admin + Tenant admin

### Gestión de Suscripciones
- ✅ Control de límites: 4000 consultas/mes
- ✅ Fechas de creación/pago
- ✅ Estados: activa, suspendida, vencida
- ✅ Período de gracia de 5 días al inicio del mes

### Procesamiento
- ✅ Cola Celery + Redis
- ✅ Procesamiento asíncrono
- ✅ Selenium ultra optimizado (v3)
- ✅ Tiempos consistentes: ~7 segundos por consulta
- ✅ Timeouts robustos: 90s page load, 60s WebDriverWait
- ✅ Reintentos automáticos: hasta 3 intentos para cargar página
- ✅ Recarga entre consultas para máxima estabilidad

### Resultados Detallados
- ✅ **Campo "duracion"**: Tiempo de cada consulta (ej: "7.3s")
- ✅ **Proveedores**: AT&T, Movistar, etc.
- ✅ **Estados**: EXITOSO, NO_ENCONTRADO, ERROR
- ✅ **Datos geográficos**: Ciudad, estado, zona, NIR
- ✅ **CSV regenerado desde BD**: Siempre actualizado

### Lógica de Conteo
- ✅ **Exitosos**: Solo números CON proveedor
- ✅ **Fallidos**: Todos los demás estados (NO_ENCONTRADO, ERROR, sin proveedor)
- ✅ Estadísticas precisas: X/Y números procesados

### Reprocesamiento Automático
- ✅ **Botón "Procesar X faltantes"**: Solo aparece si hay fallidos
- ✅ **Solo reprocesa fallidos**: No vuelve a procesar exitosos
- ✅ **Proceso manual**: Usuario controla cuándo reprocesar
- ✅ **Actualización automática**: Modal muestra estadísticas actualizadas
- ✅ **Botón "Descargar CSV"**: Solo aparece cuando todos son exitosos (100%)

### Modal de Resultados
- ✅ **Diseño moderno**: Gradientes, bordes, sombras
- ✅ **3 tarjetas de estadísticas**: Exitosos, Por procesar, Total
- ✅ **Porcentaje visual**: "1 / 4 números procesados"
- ✅ **Colores intuitivos**: Verde (éxito), Rojo (fallo), Azul (total)
- ✅ **Control con JavaScript**: Evita problemas de Alpine.js
- ✅ **Responsive**: Se adapta a pantallas grandes (max-w-3xl)

### Frontend
- ✅ Tailwind CSS
- ✅ Alpine.js local (evita bloqueos de tracking prevention)
- ✅ Panel Super Admin
- ✅ Dashboard Tenant con modales interactivos
- ✅ Subida Excel/CSV
- ✅ Descarga de resultados actualizados

### Historial y Limpieza
- ✅ Historial de consultas por mes
- ✅ 5 días de gracia al inicio del mes
- ✅ Limpieza automática de archivos antiguos
- ✅ Notificaciones de estado en tiempo real

## 🚀 Instalación

### Prerrequisitos
- Docker & Docker Compose
- Git

### Pasos

1. **Clonar repositorio**
```bash
git clone <repo-url>
cd ift_multi_tenant
```

2. **Configurar variables de entorno**
```bash
cd backend
cp .env.example .env
# Editar .env con tus valores
```

3. **Levantar servicios**
```bash
docker-compose up -d
```

4. **Ejecutar migraciones**
```bash
docker-compose exec api alembic upgrade head
```

5. **Crear super admin**
```bash
docker-compose exec api python scripts/create_super_admin.py
```

## 📦 Despliegue en Producción

### Variables de Entorno Producción

```env
# Database
DATABASE_URL=postgresql://user:pass@postgres:5432/ift_multi_tenant
POSTGRES_USER=ift_admin
POSTGRES_PASSWORD=secure_password

# Redis
REDIS_URL=redis://redis:6379/0

# Security
SECRET_KEY=tu_clave_secreta_super_larga_y_segura
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# App
ENVIRONMENT=production
MAX_CONSULTATIONS_PER_MONTH=4000
GRACE_PERIOD_DAYS=5

# Selenium
SELENIUM_DELAY=1.5
HEADLESS=true
```

### Configuración Optimizada

- **MAX_FILE_SIZE_MB**: 10 (máximo 10MB por archivo)
- **MAX_NUMBERS_PER_FILE**: 100 (máximo 100 números por lote)
- **Timeouts Selenium**: 90s page load, 60s wait
- **Reintentos**: 3 intentos para cargar página

## 📊 Límites y Cuotas

### Por Tenant
- **4000 consultas/mes**
- ~1000 consultas/semana
- ~133 consultas/día (habiles)
- 1 consulta cada ~7 segundos

### Limpieza Automática
- Archivos del mes anterior se mantienen 5 días
- Después de 5 días se eliminan automáticamente
- Solo se conservan estadísticas agregadas

## 📝 API Endpoints

### Autenticación
- `POST /api/auth/login` - Login
- `POST /api/auth/refresh` - Refrescar token

### Super Admin
- `GET /api/admin/tenants` - Listar tenants
- `POST /api/admin/tenants` - Crear tenant
- `PUT /api/admin/tenants/{id}` - Actualizar tenant
- `DELETE /api/admin/tenants/{id}` - Eliminar tenant

### Tenant
- `GET /api/tenant/dashboard` - Dashboard
- `GET /api/tenant/subscription` - Info suscripción
- `POST /api/consultations/upload` - Subir archivo
- `GET /api/consultations` - Listar consultas
- `GET /api/consultations/{id}` - Ver consulta
- `GET /api/consultations/{id}/stats` - Estadísticas detalladas
- `GET /api/consultations/{id}/download` - Descargar CSV (regenerado desde BD)
- `POST /api/consultations/{id}/reprocess` - Reprocesar fallidos
- `GET /api/consultations/{id}/results` - Obtener resultados individuales

## 🔍 Monitoreo

### Logs
```bash
# Ver logs de todos los servicios
docker-compose logs -f

# Logs específicos
docker-compose logs -f api
docker-compose logs -f celery_worker
docker-compose logs -f nginx
```

### Base de datos
```bash
# Conectar a PostgreSQL
docker-compose exec postgres psql -U ift_admin -d ift_multi_tenant

# Ver schemas
\dn

# Conectar a schema específico
SET search_path TO tenant_abc123;

# Ver consultas de un tenant
SELECT id, original_filename, total_numbers, successful_count, failed_count, status
FROM tenant_<uuid>.consultations
ORDER BY created_at DESC;

# Ver resultados individuales
SELECT numero_original, proveedor_que_atiende, estado, duracion
FROM tenant_<uuid>.results
WHERE consultation_id = '<consulta_id>';
```

## 🆘 Troubleshooting

### Worker no procesa
```bash
# Ver logs de Celery
docker-compose logs celery_worker

# Verificar worker está listo
docker-compose logs celery_worker | grep "ready"

# Reiniciar worker
docker-compose restart celery_worker
```

### Página IFT lenta/caída
```bash
# Los logs mostrarán reintentos automáticos
docker-compose logs celery_worker | grep "Reintentando"

# Aumentar timeout si es necesario (en selenium_worker_v3.py)
# self.driver.set_page_load_timeout(120)  # 120 segundos
```

### Modal no aparece
```bash
# Reconstruir frontend
cd frontend/dist
# Recargar página con Ctrl+Shift+R (limpiar caché)

# Verificar Alpine.js cargó
# Abrir consola navegador (F12) y buscar:
# "Script de modal cargado correctamente"
```

### Base de datos no conecta
```bash
# Verificar PostgreSQL
docker-compose logs postgres

# Reiniciar postgres
docker-compose restart postgres
```

### Frontend no carga
```bash
# Verificar nginx
docker-compose logs nginx

# Rebuild frontend si es necesario
cd frontend
npm run build
```

## 🔄 Flujo de Trabajo Completo

### 1. Subir Archivo
```
Usuario → Sube CSV/Excel → Backend valida → Crea consulta → Celery procesa
```

### 2. Procesamiento (Si fallidos)
```
Modal muestra: "1 / 4 números procesados"
→ Botón: "Procesar 3 faltantes"
→ Usuario clic → Reproceso inicia
→ Solo reprocesa los 3 fallidos
```

### 3. Resultados (Todos exitosos)
```
Modal muestra: "4 / 4 números procesados"
→ Botón: "Descargar CSV"
→ CSV incluye: número, proveedor, duración, etc.
```

## 📚 Documentación API

Una vez corriendo, visitar:
- `http://localhost:8000/docs` - Swagger UI
- `http://localhost:8000/redoc` - ReDoc

## 🔧 Desarrollo

### Backend (FastAPI)
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend (Tailwind)
```bash
cd frontend/src
npx tailwindcss -i ./input.css -o ../dist/assets/css/style.css --watch
```

### Ejecutar Worker
```bash
cd backend
celery -A tasks.celery_app worker --loglevel=info
```

## 📄 Licencia

Uso interno para distribuidores de telecomunicaciones.

## 👥 Soporte

Para issues o preguntas, contactar al administrador del sistema.

---

## 📋 Notas de Versión

### v2.0 - Actualización Reciente
- ✅ Campo "duracion" agregado a resultados
- ✅ Modal de resultados con estadísticas visuales
- ✅ Reprocesamiento de fallidos
- ✅ Conteo preciso: exitosos = solo con proveedor
- ✅ Timeouts aumentados: 90s page load
- ✅ Reintentos automáticos: 3 intentos
- ✅ Alpine.js local (evita bloqueos)
- ✅ CSV regenerado desde BD siempre actualizado
