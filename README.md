# Sistema de Consulta de Operadores Telefónicos IFT

Sistema completo para automatizar consultas de numeración telefónica en el Sistema de Numeración y Señalización (SNS) del Instituto Federal de Telecomunicaciones (IFT).

**Uso legítimo para distribuidores de telecomunicaciones que necesitan validar líneas.**

---

## 📦 Contenido del Proyecto

Este proyecto incluye dos componentes principales:

### 1. Scripts de Consulta Independientes (Python + Selenium)
Scripts individuales para consultas puntuales o procesamiento por lotes desde archivos CSV.

### 2. Sistema Multi-Tenant (FastAPI + PostgreSQL + Redis)
Aplicación web completa con gestión de usuarios, suscripciones, procesamiento asíncrono y panel de administración.

---

## 🚀 Componentes Principales

### 1. Scripts de Consulta Independientes

| Script | Descripción |
|--------|-------------|
| `consulta_ift_auto_v2.py` | **Script principal optimizado** - Procesa archivos CSV con listas de números telefónicos |
| `consulta_ift.py` | Versión básica para consultas individuales |
| `consulta_ift_optimizado.py` | Versión optimizada para procesamiento rápido |
| `consulta_proveedor.py` | Consulta específica de proveedor que atiende el número |
| `consultar_uno.py` | Consulta de un número individual |
| `consultar_uno_v2.py` | Versión mejorada de consulta individual |
| `consultar_uno_optimizado.py` | Consulta individual optimizada |
| `consultar_3_numeros.py` | Consulta de 3 números simultáneos |
| `consultar_debug.py` | Versión con debug visual del proceso |

**Características de los Scripts:**
- ✅ Extracción de proveedor que atiende el número
- ✅ Información geográfica (ciudad, estado, NIR, clave INEGI)
- ✅ Múltiples compañías con numeración asignada
- ✅ Procesamiento por lotes desde CSV
- ✅ Manejo automático de errores y reintentos
- ✅ Logs detallados de cada consulta

### 2. Sistema Multi-Tenant (`ift_multi_tenant/`)

Sistema web completo con arquitectura de microservicios:

**Backend (FastAPI):**
- REST API con FastAPI
- PostgreSQL multi-tenant con schemas separados
- Autenticación JWT con tokens
- Gestión de suscripciones y límites (4000 consultas/mes)
- Panel de administración para super-admin
- Dashboard para tenants

**Procesamiento (Celery + Redis):**
- Cola de tareas asíncronas
- Worker Celery para procesamiento Selenium
- Programación de tareas (Celery Beat)
- Limpieza automática de archivos antiguos
- 5 días de gracia al inicio del mes

**Frontend:**
- HTML + Tailwind CSS
- Panel Super Admin
- Dashboard Tenant
- Subida de archivos (CSV/Excel)
- Descarga de resultados

**Infraestructura (Docker):**
- Docker Compose para orquestación
- Nginx como servidor web
- Volúmenes para persistencia
- Health checks para todos los servicios

## ⚠️ IMPORTANTE - ¿Por qué Selenium y no API?

**NO existe una API pública** para el sistema SNS del IFT. El HTML que analizaste es:

- ❌ **NO una API REST** - No tienes endpoints para consumir
- ❌ **NO servicios web documentados** - No hay WSDL ni OpenAPI
- ✅ **Formulario web PrimeFaces/JSF** - Usa JavaScript para enviar consultas

### Opción A: Selenium (RECOMENDADA)
Este script usa Selenium para:
- Simular un navegador Chrome real
- Llenar el formulario automáticamente
- Hacer clic en "Buscar"
- Extraer los resultados

**Ventajas:**
- ✓ Más robusto y confiable
- ✓ Menos propenso a romperse con cambios
- ✓ Maneja JavaScript/AJAX correctamente

**Desventajas:**
- ✗ Más lento (3 segundos por consulta)
- ✗ Requiere Chrome instalado

### Opción B: Peticiones HTTP (NO implementada)
Sería simular los POST del formulario manualmente, pero es muy frágil porque:
- JSF usa ViewState que cambia
- Tokens CSRF que expiran
- Cookies de sesión
- Se rompe con cualquier cambio del formulario

---

## 📋 Requisitos Previos

### Para Scripts Independientes:
- Python 3.8+
- Google Chrome
- webdriver-manager (se instala automáticamente)

### Para Sistema Multi-Tenant:
- Docker & Docker Compose
- Git
- 4GB RAM mínimo
- 10GB espacio en disco

---

## 🚀 Instalación y Uso

### Opción A: Scripts Independientes (Recomendado para consultas rápidas)

#### 1. Instalación
```bash
# Clonar o descargar el proyecto
cd "consulta de operadores"

# Instalar dependencias
pip install -r requirements.txt

# O ejecutar el script de instalación (Windows)
instalar.bat
```

#### 2. Preparar Archivo de Números
Crea un archivo `numeros_a_consultar.csv` con el formato:

```csv
numero
5512345678
5598765432
8112345678
3312345678
```

**Nota:** El script limpia automáticamente espacios, guiones y paréntesis.

#### 3. Ejecutar Consulta
```bash
# Usar el script principal optimizado
python consulta_ift_auto_v2.py

# O ejecutar el batch (Windows)
EJECUTAR.bat
```

#### 4. Resultados
- **Archivo CSV:** `resultados_YYYYMMDD_HHMMSS.csv`
- **Log:** `ift_consultas.log`

### Opción B: Sistema Multi-Tenant (Recomendado para producción)

#### 1. Instalación
```bash
# Entrar al directorio multi-tenant
cd ift_multi_tenant

# Copiar archivo de entorno
cd backend
cp .env.example .env
# Editar .env con tus configuraciones

# Levantar servicios Docker
cd ..
docker-compose up -d
```

#### 2. Configuración Inicial
```bash
# Crear super-admin
docker-compose exec api python scripts/create_super_admin.py

# Verificar servicios
docker-compose ps
```

#### 3. Acceso
- **Frontend:** http://localhost:80
- **API Docs:** http://localhost:8000/docs
- **Super Admin Panel:** http://localhost:80/admin.html

#### 4. Gestión de Tenants
1. Login como Super Admin
2. Crear nuevos tenants
3. Asignar límites de consulta
4. Gestionar suscripciones

---

## ⚙️ Configuración

### Scripts Independientes
Dentro de los scripts Python, puedes modificar:

```python
# Modo headless (sin ventana visible)
HEADLESS = True   # Cambiar a False para ver el navegador trabajar

# Delay entre consultas (SEGUNDOS)
DELAY = 3.0       # NO REDUCIR - Respeto al servidor del IFT
```

### Sistema Multi-Tenant
Variables de entorno en `ift_multi_tenant/backend/.env`:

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

---

## 📊 Resultados

### Scripts Independientes

**Archivo CSV generado:** `resultados_YYYYMMDD_HHMMSS.csv`

| Campo | Descripción |
|-------|-------------|
| `numero_original` | Número tal como estaba en tu archivo |
| `numero_consultado` | Número de 10 dígitos consultado |
| `estado` | EXITOSO, NO_ENCONTRADO o ERROR |
| `companias` | Lista de compañías con numeración asignada |
| `proveedor_que_atiende` | Proveedor que actualmente atiende el número |
| `ciudad` | Ciudad o población del número |
| `estado_geo` | Estado geográfico |
| `nir` | Número Identificador de Región |
| `clave_inegi` | Clave INEGI de la población |
| `fecha_consulta` | Timestamp de la consulta |

**Log detallado:** `ift_consultas.log`

### Sistema Multi-Tenant

**Por cada consulta:**
- Historial completo en base de datos
- Archivos CSV procesados
- Resultados descargables por período
- Estadísticas y métricas de uso
- Límites ySuscripción tracking

---

## 📈 Ejemplos de Uso

### Scripts Independientes

#### Consulta de lote
```bash
# Editar numeros_a_consultar.csv con tus números
python consulta_ift_auto_v2.py

# Resultado:
# - 100 números procesados
# - Tiempo: ~5 minutos (100 × 3s)
# - Archivo: resultados_20260522_174356.csv
```

#### Consulta individual
```bash
python consultar_uno_v2.py
# Ingresa el número cuando se solicite
```

#### Modo Debug (Visual)
```python
# Cambiar en el script:
HEADLESS = False  # Verás Chrome trabajar
```

### Sistema Multi-Tenant

#### Como Super Admin
```bash
1. Login en http://localhost:80/admin.html
2. Crear nuevo tenant
3. Configurar límites (4000 consultas/mes)
4. Monitorear uso de todos los tenants
```

#### Como Tenant
```bash
1. Login en http://localhost:80/dashboard.html
2. Subir archivo CSV/Excel
3. Esperar procesamiento (background)
4. Descargar resultados
5. Ver estadísticas de consumo
```

---

## 🔧 Solución de Problemas

### Scripts Independientes

#### Error: "ChromeDriver not in PATH"
**Solución automática:** El script usa `webdriver-manager` que descarga ChromeDriver automáticamente.

Si persiste el error:
```bash
pip install --upgrade webdriver-manager
```

#### Timeout al cargar la página
**Causas:**
- Sin conexión a internet
- Sitio del IFT caído
- Proxy corporativo

**Solución:**
1. Verificar https://sns.ift.org.mx:8081 manualmente
2. Configurar proxy si es necesario:
```python
chrome_options.add_argument('--proxy-server=http://proxy-ip:port')
```

#### Consultas muy lentas
**No reducir delay** por respeto al servidor. Alternativas:
1. Dividir archivo en lotes más pequeños
2. Ejecutar en horarios de menos tráfico
3. Usar el Sistema Multi-Tenant para mejor rendimiento

### Sistema Multi-Tenant

#### Worker no procesa
```bash
# Ver logs de Celery
docker-compose logs celery_worker

# Reiniciar worker
docker-compose restart celery_worker
```

#### Base de datos no conecta
```bash
# Verificar PostgreSQL
docker-compose logs postgres

# Reiniciar postgres
docker-compose restart postgres
```

#### Frontend no carga
```bash
# Verificar nginx
docker-compose logs nginx

# Rebuild frontend
cd frontend
npm run build
```

---

## 📝 Formatos de Número Soportados

El sistema acepta cualquiera de estos formatos:

```
5512345678          -> 5512345678 ✓
55-1234-5678        -> 5512345678 ✓
(55) 1234-5678      -> 5512345678 ✓
55 1234 5678        -> 5512345678 ✓
+52 55 1234 5678    -> 5512345678 ✓
```

Siempre extrae los **últimos 10 dígitos**.

---

## 🎯 Información Extraída del IFT

### Por cada número telefónico se obtiene:

**Información de Operadoras:**
- Proveedor que atiende el número (portabilidad actual)
- Lista de compañías con numeración asignada
- Tipos de numeración (móvil, fija, etc.)

**Información Geográfica:**
- Ciudad/población
- Estado geográfico
- Número Identificador de Región (NIR)
- Clave INEGI de la población
- Zona de numeración

**Información de Consulta:**
- Timestamp de consulta
- Estado de la consulta
- ID de consulta (sistema multi-tenant)

---

## ⚖️ Consideraciones Éticas y Legales

✅ **Uso PERMITIDO:**
- Validar propia cartera de clientes
- Verificar líneas antes de portabilidad
- Consultas como distribuidor autorizado

❌ **Uso PROHIBIDO:**
- Scraping masivo comercial
- Reventa de la información
- Ataques de fuerza bruta
- Sobrecargar el servidor

**Recomendaciones:**
- Usar delays prudentes (3+ segundos)
- Respetar términos de servicio del IFT
- Implementar límites de consulta
- Mantener logs de todas las operaciones

---

## 🏗️ Arquitectura del Sistema

```
┌─────────────────────────────────────────────────────────┐
│                    SISTEMA IFT                          │
└─────────────────────────────────────────────────────────┘
                          │
            ┌─────────────┴─────────────┐
            │                           │
    ┌───────▼────────┐          ┌──────▼──────────┐
    │ SCRIPTS       │          │ MULTI-TENANT    │
    │ INDIVIDUALES  │          │ SYSTEM          │
    └───────┬────────┘          └──────┬──────────┘
            │                           │
    ┌───────▼────────┐          ┌──────▼──────────┐
    │ Python +       │          │ FastAPI +        │
    │ Selenium       │          │ PostgreSQL       │
    │                │          │ Redis + Celery   │
    └────────────────┘          └──────────────────┘
            │                           │
    ┌───────▼────────┐          ┌──────▼──────────┐
    │ CSV Files      │          │ Docker Compose  │
    │ Log Files      │          │ Nginx + Frontend│
    └────────────────┘          └──────────────────┘
```

### Scripts Independientes
```
consulta_ift_auto_v2.py
├── IFTConsultaNumeration (class)
│   ├── inicializar_driver()
│   ├── cargar_pagina()
│   ├── consultar_numero()
│   ├── extraer_resultados()
│   └── procesar_archivo()
├── Input: numeros_a_consultar.csv
└── Output: resultados_YYYYMMDD_HHMMSS.csv
```

### Sistema Multi-Tenant
```
ift_multi_tenant/
├── docker-compose.yml
├── backend/
│   ├── app/
│   │   ├── main.py (FastAPI)
│   │   ├── models/ (SQLAlchemy)
│   │   ├── api/ (Endpoints)
│   │   ├── tasks/ (Celery)
│   │   └── utils/selenium_worker.py
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── admin.html
│   └── dashboard.html
└── nginx/
    └── nginx.conf
```

---

## 📚 Documentación Adicional

- **Sistema Multi-Tenant:** Ver `ift_multi_tenant/README.md`
- **Despliegue en Producción:** Ver `ift_multi_tenant/HETZNER_COOLIFY_DEPLOY.md`
- **Testing Local:** Ver `ift_multi_tenant/LOCAL_TESTING.md`
- **API Documentation:** http://localhost:8000/docs (Swagger)

---

## 🔐 Seguridad

### Scripts Independientes
- Los datos se procesan localmente
- No se almacenan credenciales
- Logs con información sensible protegida

### Sistema Multi-Tenant
- Autenticación JWT con tokens
- Schemas PostgreSQL separados por tenant
- Encriptación de contraseñas (bcrypt)
- HTTPS recomendado para producción
- CORS configurado
- Rate limiting en endpoints
- Logs de auditoría

---

## 📞 Soporte

Si encuentras problemas:

**Scripts Independientes:**
1. Revisa `ift_consultas.log`
2. Ejecuta con `HEADLESS = False`
3. Verifica el sitio del IFT manualmente

**Sistema Multi-Tenant:**
1. Revisa logs Docker: `docker-compose logs -f`
2. Verifica estado de servicios: `docker-compose ps`
3. Revisa documentación en `ift_multi_tenant/README.md`

---

## 📄 Licencia

Este sistema es para uso legítimo de distribuidores de telecomunicaciones.

**El autor no es responsable del mal uso de este software.**

---

## 🔄 Actualizaciones y Mantenimiento

### Scripts Independientes
Cuando el IFT cambie su formulario:

1. Ejecutar con `HEADLESS = False`
2. Inspeccionar el nuevo HTML
3. Actualizar IDs/Selectores en `extraer_resultados()`
4. Probar con pocos números

### Sistema Multi-Tenant
```bash
# Actualizar contenedores
docker-compose pull
docker-compose up -d --build

# Backup de base de datos
docker-compose exec postgres pg_dump -U ift_admin ift_multi_tenant > backup.sql

# Actualizar Selenium worker
docker-compose exec celery_worker pip install --upgrade selenium
```

---

**¡Éxito con tus validaciones! 🎉**
