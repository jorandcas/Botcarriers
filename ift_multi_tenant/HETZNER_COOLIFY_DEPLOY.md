# 🚀 Guía de Despliegue en Coolify + Hetzner

Guía completa para desplegar el sistema multi-tenant de consultas IFT en Coolify con servidores Hetzner.

---

## 📋 REQUISITOS

### 1. Cuenta en Hetzner
- Registrarte en [Hetzner](https://www.hetzner.com/)
- Verificar métodos de pago
- Tener una tarjeta de crédito registrada

### 2. Cuenta en Coolify
- Registrarte en [Coolify](https://coollabs.io/coolify)
- Tener acceso a un servidor VPS

### 3. Software local
- Git instalado
- Docker Desktop (opcional, para pruebas)

---

## 🖥️ PASO 1: Crear Servidor en Hetzner

### 1.1 Acceder a Cloud Console
```
https://console.hetzner.cloud/
```

### 1.2 Crear nuevo servidor
1. Clic en "Servers" → "New Server"

### 1.3 Configurar servidor
```
Location: Vultr (Nürnberg, Alemania) - Fortaleza - Falkenstein (FL1)
  O The Hague (Holanda) - Fortaleza - AMS1
Image: Ubuntu 22.04 LTS
Type: CX22 (dedicado vCPU)
  4 cores, 8 GB RAM, 160 GB NVMe SSD (~€12.08/mes)
SSH Key: Crear y agregar tu llave SSH
```

### 1.4 Crear y esperar
- Clic en "Create Server"
- Esperar ~2-3 minutos
- Copiar la IP pública (ej: 49.12.234.56)

---

## 🔗 PASO 2: Conectar Coolify al Servidor

### 2.1 Acceder a Coolify
```
https://app.coolify.io/
```

### 2.2 Crear nuevo proyecto
1. Dashboard → "New Project"
2. Nombre: `ift-multi-tenant`
3. Clic en "Create"

### 2.3 Agregar servidor
1. En el proyecto → "Servers" → "Link New Server"
2. Seleccionar "Bring Your Own VPS"
3. Configurar:
```
Server Name: hetzner-ift
IP Address: 49.12.234.56 (la IP de tu servidor)
SSH User: root
SSH Port: 22
```
4. Clic en "Link Server"

### 2.4 Coolify instalará requisitos
- Docker
- Coolify Agent
- Configuración necesaria

---

## 📤 PASO 3: Subir el Proyecto

### 3.1 Clonar repo (Opción A - desde tu máquina)
```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/TU_USUARIO/ift-multi-tenant.git
git push -u origin main
```

### 3.2 Subir manualmente (Opción B - SFTP)
```bash
# En tu máquina local
scp -r ift_multi_tenant root@49.12.234.56:/root/
```

---

## 🐳 PASO 4: Crear Aplicación en Coolify

### 4.1 En Coolify, crear nueva aplicación
1. Proyecto → "Resources" → "New Resource"
2. Seleccionar "Application"

### 4.2 Configurar aplicación
```
Application Name: ift-backend
Repository: https://github.com/TU_USUARIO/ift-multi-tenant.git
Branch: main
Build Path: backend
Root Directory: backend
```

### 4.3 Configurar variables de entorno
Clic en "Environment Variables" → "Add":

```env
# Database
DATABASE_URL=postgresql://ift_admin:TU_CLAVE_SEGURA@postgres:5432/ift_multi_tenant
POSTGRES_USER=ift_admin
POSTGRES_PASSWORD=TU_CLAVE_SEGURA_MUY_LARGA
POSTGRES_DB=ift_multi_tenant
POSTGRES_HOST=postgres
POSTGRES_PORT=5432

# Redis
REDIS_URL=redis://redis:6379/0
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_DB=0

# Security - GENERAR CLAVE SEGURA
SECRET_KEY=TU_CLAVE_SUPER_SECRETA_ALEATORIA_MUY_LARGA
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
REFRESH_TOKEN_EXPIRE_DAYS=30

# CORS
CORS_ORIGINS=["https://tu-dominio.com","https://www.tu-dominio.com"]

# Limits
MAX_CONSULTATIONS_PER_MONTH=4000
GRACE_PERIOD_DAYS=5
MAX_FILE_SIZE_MB=50
MAX_NUMBERS_PER_FILE=10000

# Selenium
SELENIUM_DELAY=1.5
SELENIUM_HEADLESS=true
SELENIUM_TIMEOUT=30

# Celery
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

# App
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO
```

### 4.4 Deploy
Clic en "Save" → Coolify detectará el Dockerfile y buildará

---

## 🗄️ PASO 5: Crear Servicios de Datos

### 5.1 Crear PostgreSQL
1. Proyecto → "Resources" → "New Resource"
2. Seleccionar "Database"
3. Configurar:
```
Database Name: ift-postgres
Database Type: PostgreSQL
Version: 16
Username: ift_admin
Password: Generar contraseña segura
```
4. Clic en "Save"

### 5.2 Crear Redis
1. Proyecto → "Resources" → "New Resource"
2. Seleccionar "Database"
3. Configurar:
```
Database Name: ift-redis
Database Type: Redis
Version: 7
```
4. Clic en "Save"

---

## 🔧 PASO 6: Configurar Servicios

### 6.1 Actualizar DATABASE_URL
En la aplicación `ift-backend`:
1. "Environment Variables"
2. Editar `DATABASE_URL`:
```
postgresql://ift_admin:PASSWORD_GENERADO@ift-postgres:5432/ift_multi_tenant
```
3. Editar `REDIS_URL`:
```
redis://ift-redis:6379/0
```

### 6.2 Actualizar variables Celery
```
CELERY_BROKER_URL=redis://ift-redis:6379/0
CELERY_RESULT_BACKEND=redis://ift-redis:6379/0
```

### 6.3 Redeploy
Clic en "Deploy" para aplicar cambios

---

## 🌐 PASO 7: Configurar Dominio (Opcional)

### 7.1 Comprar dominio
- [Namecheap](https://www.namecheap.com/)
- [GoDaddy](https://www.godaddy.com/)
- [Cloudflare Registrar](https://www.cloudflare.com/products/registrar/)

### 7.2 Configurar DNS
Apuntar dominio a IP del servidor Hetzner:
```
Type: A
Name: @
Value: 49.12.234.56 (IP del servidor)
TTL: 3600
```

### 7.3 Agregar dominio en Coolify
1. Aplicación → "Domains" → "Add Domain"
2. Ingresar tu dominio: `tu-dominio.com`
3. Coolify configurará SSL automáticamente con Let's Encrypt

---

## 🔐 PASO 8: Inicializar Base de Datos

### 8.1 Acceder al servidor
```bash
ssh root@49.12.234.56
```

### 8.2 Ejecutar script de inicialización
```bash
cd /root/ift-multi-tenant/backend
python scripts/create_super_admin.py
```

### 8.3 Ingresar datos del Super Admin
```
Email: admin@tu-dominio.com
Contraseña: [Tu contraseña segura]
Nombre completo: SuperAdmin
```

---

## ✅ PASO 9: Verificar Despliegue

### 9.1 Verificar servicios en Coolify
- ✅ `ift-backend` → Running
- ✅ `ift-postgres` → Running
- ✅ `ift-redis` → Running

### 9.2 Probar API
```bash
# Health check
curl https://tu-dominio.com/health

# Info
curl https://tu-dominio.com/info
```

### 9.3 Probar Login
```bash
curl -X POST https://tu-dominio.com/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@tu-dominio.com",
    "password": "tu-password"
  }'
```

---

## 📊 PASO 10: Configurar Workers (Manual)

Coolify no tiene soporte nativo para Celery workers. Ejecutar manualmente:

### 10.1 SSH al servidor
```bash
ssh root@49.12.234.56
```

### 10.2 Ejecutar Celery Worker
```bash
cd /root/ift-multi-tenant/backend

# Worker
docker run -d --name ift-celery-worker \
  --link ift-redis:redis \
  -e REDIS_URL=redis://ift-redis:6379/0 \
  -e DATABASE_URL=postgresql://ift_admin:PASSWORD@ift-postgres:5432/ift_multi_tenant \
  -v /root/ift-multi-tenant:/app \
  ift-backend \
  celery -A app.tasks.celery_app worker --loglevel=info --concurrency=2

# Beat
docker run -d --name ift-celery-beat \
  --link ift-redis:redis \
  -e REDIS_URL=redis://ift-redis:6379/0 \
  -v /root/ift-multi-tenant:/app \
  ift-backend \
  celery -A app.tasks.celery_app beat --loglevel=info
```

### 10.3 Verificar workers
```bash
docker logs ift-celery-worker -f
docker logs ift-celery-beat -f
```

---

## 🔧 PASO 11: Configurar Health Check

En Coolify, configurar health checks para reiniciar automáticamente:

### 11.1 Para la API
```
Type: HTTP
Check Interval: 60s
Timeout: 10s
Retries: 3
Path: /health
Expected: 200 OK
```

### 11.2 Para PostgreSQL
```
Type: TCP
Check Interval: 30s
Timeout: 5s
Retries: 3
Port: 5432
```

### 11.3 Para Redis
```
Type: TCP
Check Interval: 30s
Timeout: 5s
Retries: 3
Port: 6379
```

---

## 📝 PASO 12: Crear Primer Tenant (Prueba)

### 12.1 Hacer login como Super Admin
```bash
curl -X POST https://tu-dominio.com/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@tu-dominio.com",
    "password": "tu-password"
  }'
```

Guardar el `access_token`

### 12.2 Crear tenant de prueba
```bash
curl -X POST https://tu-dominio.com/api/admin/tenants \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -d '{
    "name": "Empresa Prueba SA",
    "email": "admin@empresaprueba.com",
    "password": "TestPass123",
    "confirm_password": "TestPass123",
    "subscription_plan": "standard",
    "trial_days": 30
  }'
```

### 12.3 Verificar tenant creado
```bash
curl https://tu-dominio.com/api/admin/tenants \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

---

## 🔍 PASO 13: Monitoreo

### 13.1 Logs en Coolify
- Aplicación → "Logs" → Ver logs en tiempo real

### 13.2 Ver logs en servidor
```bash
# Aplicación
docker logs ift-backend -f

# Workers
docker logs ift-celery-worker -f
docker logs ift-celery-beat -f

# Base de datos
docker logs ift-postgres -f

# Redis
docker logs ift-redis -f
```

### 13.3 Métricas
```bash
# En el servidor
docker stats

# Memoria y CPU
htop
```

---

## 🔐 SEGURIDAD ADICIONAL

### 1. Firewall
```bash
# En el servidor Hetzner
ufw allow 22    # SSH
ufw allow 80    # HTTP
ufw allow 443   # HTTPS
ufw enable
```

### 2. Fail2Ban (protección SSH)
```bash
apt install fail2ban
systemctl enable fail2ban
systemctl start fail2ban
```

### 3. Backup automático
En Coolify, configurar backups automáticos de PostgreSQL:
- Database → "Backups"
- Schedule: Diario a las 3 AM
- Retention: 30 días

---

## 💰 COSTOS ESTIMADOS

### Hetzner
- CX22: ~€12.08/mes
- 4 vCPU, 8 GB RAM, 160 GB SSD
- Adecuado para 10-20 tenants concurrentes

### Dominio
- ~$10-15/año

### Total estimado
- **~€25-30/mes** para producción

---

## 🚨 TROUBLESHOOTING

### Workers no procesan
```bash
# Ver logs de Celery
docker logs ift-celery-worker -f

# Ver tareas en cola
docker exec -it ift-redis redis-cli

# En Redis CLI
> KEYS celery*
> LLEN celery-task-meta
```

### Error de conexión a DB
```bash
# Verificar PostgreSQL
docker logs ift-postgres -f

# Verificar conexión
docker exec -it ift-backend python -c "
from app.database import get_db
db = get_db()
print('DB OK:', db)
"
```

### Dominio no funciona
```bash
# Verificar DNS
dig tu-dominio.com

# Verificar Nginx
docker logs nginx -f
```

---

## 📚 REFERENCIAS

- [Coolify Documentation](https://coolify.io/docs)
- [Hetzner Cloud Docs](https://docs.hetzner.com)
- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/)
- [Celery Best Practices](https://docs.celeryq.io/en/latest/userguide/optimizing.html)

---

## ✅ CHECKLIST DE DESPLIEGUE

### Antes de desplegar
- [ ] Tener cuenta en Hetzner
- [ ] Tener cuenta en Coolify
- [ ] Código en Git
- [ ] Dominio comprado (opcional)

### Durante despliegue
- [ ] Servidor creado en Hetzner
- [ ] Servidor conectado a Coolify
- [ ] Aplicación creada y desplegada
- [ ] PostgreSQL creado
- [ ] Redis creado
- [ ] Variables de entorno configuradas
- [ ] Dominio configurado (opcional)
- [ ] Super Admin creado
- [ ] Workers ejecutándose

### Después de despliegue
- [ ] Login funciona
- [ ] Creación de tenant funciona
- [ ] Subida de archivo funciona
- [ ] Procesamiento funciona
- [ ] Health checks OK
- [ ] Logs sin errores
- [ ] Backups configurados

---

**¿Problemas durante el despliegue?** Revisa la sección de Troubleshooting o consulta los logs en Coolify.
