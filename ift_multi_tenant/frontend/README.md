# Frontend - IFT Multi-Tenant

Frontend del sistema multi-tenant para consultas de numeración IFT.

## 📋 Estructura

```
frontend/
├── index.html          # Página de Login (Super Admin y Tenants)
├── admin.html          # Panel de Super Admin
├── dashboard.html      # Dashboard de Tenants
└── README.md           # Este archivo
```

## 🚀 Tecnologías

- **Tailwind CSS** (v3.x) - Framework de CSS utility-first
- **Alpine.js** (v3.x) - Framework JavaScript ligero para interactividad
- **Google Fonts (Inter)** - Tipografía moderna

## 🔐 Autenticación

El sistema usa JWT tokens almacenados en localStorage:

- `access_token` - Token de acceso (24 horas)
- `refresh_token` - Token de refresco (30 días)
- `user_id` - ID del usuario
- `is_super_admin` - Booleano que indica si es Super Admin
- `tenant_id` - ID del tenant (solo para tenants)

## 📄 Páginas

### 1. Login (index.html)

Página de autenticación para Super Admin y Tenants.

**Características:**
- Formulario de email/contraseña
- Checkbox "Recordarme"
- Mostrar/ocultar contraseña
- Manejo de errores
- Estados de carga
- Redirección automática según rol:
  - Super Admin → `admin.html`
  - Tenant → `dashboard.html`

**API:**
- `POST /api/auth/login`

**Componente Alpine.js:**
```javascript
loginPage() {
    email: '',
    password: '',
    remember: false,
    showPassword: false,
    loading: false,
    error: '',
    login()  // Función de autenticación
}
```

### 2. Panel Super Admin (admin.html)

Panel para administración de tenants.

**Características:**
- Sidebar con navegación
- Tarjetas de estadísticas (Total, Activos, Suspendidos)
- Tabla de tenants con paginación
- Modal para crear nuevos tenants
- Acciones: Suspender/Activar
- Búsqueda en tiempo real

**APIs:**
- `GET /api/admin/tenants` - Listar tenants
- `POST /api/admin/tenants` - Crear tenant
- `PUT /api/admin/tenants/{id}` - Actualizar tenant
- `DELETE /api/admin/tenants/{id}` - Eliminar tenant
- `POST /api/admin/tenants/{id}/suspend` - Suspender tenant
- `POST /api/admin/tenants/{id}/activate` - Activar tenant

**Componente Alpine.js:**
```javascript
adminPanel() {
    tenants: [],
    stats: { total: 0, active: 0, suspended: 0 },
    loading: false,
    currentPage: 1,
    totalPages: 1,
    searchQuery: '',
    showCreateModal: false,
    // ... funciones CRUD
}
```

**Campos para crear tenant:**
- Nombre de empresa
- Email del admin
- Contraseña
- Confirmar contraseña
- Plan de suscripción
- Días de prueba

### 3. Dashboard Tenant (dashboard.html)

Panel para que los usuarios gestionen sus consultas.

**Características:**
- Información de suscripción
- Barra de progreso de uso mensual
- Subida de archivos (Drag & Drop)
- Historial de consultas
- Descarga de resultados en CSV
- Actualización automática cada 30s
- Paginación del historial

**APIs:**
- `GET /api/tenant/dashboard` - Información del tenant
- `GET /api/tenant/subscription` - Detalles de suscripción
- `GET /api/tenant/limits` - Límites de uso
- `POST /api/consultations/upload` - Subir archivo
- `GET /api/consultations` - Listar consultas
- `GET /api/consultations/{id}` - Detalles de consulta
- `GET /api/consultations/{id}/download` - Descargar CSV

**Componente Alpine.js:**
```javascript
dashboardPage() {
    tenantName: '',
    subscription: { ... },
    usagePercentage: 0,
    selectedFile: null,
    consultations: [],
    currentPage: 1,
    // ... funciones
}
```

**Estados de consulta:**
- `PENDING` - Pendiente (amarillo)
- `PROCESSING` - Procesando (azul)
- `COMPLETED` - Completado (verde)
- `FAILED` - Fallido (rojo)

## 🎨 Diseño

### Colores
- **Primary:** Blue-600 (#2563eb)
- **Success:** Green-500/100
- **Warning:** Yellow-500/100
- **Error:** Red-500/100
- **Background:** Gray-50 to Gray-100 gradient

### Tipografía
- **Font Family:** Inter
- **Headers:** Semibold/Bold (600/700)
- **Body:** Regular (400)
- **Small:** Medium (500)

### Componentes
- **Cards:** bg-white, rounded-2xl, shadow-sm
- **Buttons:** bg-blue-600, rounded-lg, hover:bg-blue-700
- **Inputs:** border-gray-300, focus:ring-blue-500
- **Tables:** border-gray-200, hover:bg-gray-50

## 📦 Instalación

### Opción 1: Servir archivos estáticos

Los archivos HTML pueden servirse directamente con cualquier servidor web:

```bash
# Con Python
python -m http.server 8000

# Con Node.js (http-server)
npx http-server -p 8000

# Con Nginx
# Copiar archivos a /var/www/html/
```

### Opción 2: Integrar con FastAPI

Agregar al `main.py` del backend:

```python
from fastapi.staticfiles import StaticFiles

app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
```

## 🔧 Configuración

### CORS

Asegúrate de configurar CORS en el backend:

```python
# backend/app/core/config.py
CORS_ORIGINS = [
    "http://localhost:8000",
    "http://localhost:3000",
    "https://tu-dominio.com"
]
```

### Variables de entorno

No se requieren variables de entorno para el frontend. Todas las configuraciones se manejan en el backend.

## 📱 Responsive Design

Todas las páginas son responsive y se adaptan a:

- **Desktop:** >= 1024px (sidebar fijo, contenido completo)
- **Tablet:** 768px - 1023px (sidebar colapsable)
- **Mobile:** < 768px (diseño apilado)

## 🔒 Seguridad

- Tokens almacenados en localStorage
- Todas las requests usan Bearer token
- Redirección automática si token expira (401)
- Validación de archivos antes de subir
- Sanitización de inputs

## 🧪 Testing

### Testing local

1. Iniciar el backend:
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

2. Abrir en navegador:
```
http://localhost:8000/index.html
```

3. Credenciales de prueba:
```javascript
// Super Admin (crear con script)
Email: admin@tudominio.com
Contraseña: tu_password

// Tenant (crear desde panel Super Admin)
Email: admin@tenant.com
Contraseña: tenant_password
```

## 🚀 Deployment

### Coolify

1. Compilar Tailwind CSS (opcional, usando CDN):
```bash
# No requiere compilación, usando CDN
```

2. Configurar Nginx:
```nginx
location / {
    root /var/www/frontend;
    index index.html;
    try_files $uri $uri/ /index.html;
}

location /api {
    proxy_pass http://api:8000;
}
```

3. Desplegar:
- Subir archivos a servidor
- Configurar dominio en Coolify
- Coolify configura SSL automáticamente

### Dominio personalizado

Actualizar CORS en el backend:
```python
CORS_ORIGINS = ["https://tu-dominio.com"]
```

## 📊 Funcionalidades por Rol

### Super Admin
- ✅ Ver dashboard con estadísticas
- ✅ Crear tenants
- ✅ Ver lista de tenants
- ✅ Suspender/Activar tenants
- ✅ Editar tenants
- ✅ Eliminar tenants

### Tenant
- ✅ Ver suscripción
- ✅ Ver uso mensual
- ✅ Subir archivos (Excel/CSV)
- ✅ Ver historial de consultas
- ✅ Descargar resultados CSV
- ✅ Ver progreso de procesamiento

## 🐛 Troubleshooting

### Error: "Cannot GET /api/..."

**Problema:** Backend no está corriendo.

**Solución:**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

### Error: 401 Unauthorized

**Problema:** Token expirado o inválido.

**Solución:**
1. Limpiar localStorage:
```javascript
localStorage.clear()
```

2. Hacer login nuevamente

### Archivo no se sube

**Problema:** Archivo muy grande o formato incorrecto.

**Requisitos:**
- Tamaño máximo: 50MB
- Formatos: .xlsx, .xls, .csv
- Máximo números: 10,000

### Consultas no se procesan

**Problema:** Celery worker no está corriendo.

**Solución:**
```bash
cd backend
celery -A app.tasks.celery_app worker --loglevel=info --concurrency=2
```

## 📞 Soporte

Para problemas o preguntas:
1. Revisar logs del navegador (F12 → Console)
2. Revisar logs del backend
3. Verificar que todos los servicios estén corriendo
4. Consultar documentación de deployment

## ✅ Checklist de Deployment

### Frontend
- [ ] archivos HTML creados
- [ ] Tailwind CSS (CDN) funcionando
- [ ] Alpine.js (CDN) funcionando
- [ ] Login funcional
- [ ] Panel Super Admin funcional
- [ ] Dashboard Tenant funcional
- [ ] CORS configurado
- [ ] Servidor web configurado
- [ ] SSL/TLS configurado
- [ ] Dominio configurado

### Backend
- [ ] API corriendo en puerto 8000
- [ ] PostgreSQL conectado
- [ ] Redis conectado
- [ ] Celery worker corriendo
- [ ] Selenium configurado
- [ ] Super Admin creado
- [ ] Environment variables configuradas

## 📚 Referencias

- [Tailwind CSS Documentation](https://tailwindcss.com/docs)
- [Alpine.js Documentation](https://alpinejs.dev/start-here)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Coolify Documentation](https://coolify.io/docs)

---

**Sistema completo con frontend moderno y responsive** 🎉
