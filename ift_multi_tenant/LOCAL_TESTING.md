# 🧪 GUÍA DE PRUEBAS LOCALES

## PASO 1: INICIAR SERVICIOS CON DOCKER COMPOSE

Abre una terminal en la carpeta del proyecto:

```bash
cd "D:\proyectos nuevos\consulta de operadores\ift_multi_tenant"

# Iniciar todos los servicios
docker-compose up -d

# Verificar que estén corriendo
docker-compose ps
```

Debe mostrar:
- ✅ postgres (running)
- ✅ redis (running)
- ✅ api (running)
- ✅ celery_worker (running)
- ✅ celery_beat (running)

**Si hay error, ver logs:**
```bash
docker-compose logs api
```

---

## PASO 2: CREAR SUPER ADMIN

Abre **OTRA terminal** (mantén docker-compose corriendo):

```bash
cd "D:\proyectos nuevos\consulta de operadores\ift_multi_tenant\backend"

# Ejecutar script de Super Admin
python scripts/create_super_admin.py
```

Ingresa estos datos:
```
Email: admin@test.com
Contraseña: Admin123
Confirmar Contraseña: Admin123
Nombre completo: SuperAdmin
```

Deberías ver:
```
✅ SuperAdmin creado exitosamente
   ID: xxx-xxx-xxx
   Email: admin@test.com
```

---

## PASO 3: ABRIR FRONTEND

En tu navegador abre:

```
http://localhost:8000/index.html
```

---

## PASO 4: PROBAR LOGIN

### 4.1 Login como Super Admin

Usa las credenciales que creaste:
```
Email: admin@test.com
Contraseña: Admin123
```

✅ Debería redirigirte a: `http://localhost:8000/admin.html`

### 4.2 Verificar Panel Super Admin

Deberías ver:
- Tarjetas con estadísticas (Total: 0, Active: 0, Suspended: 0)
- Tabla vacía de tenants
- Botón "Crear Tenant"

---

## PASO 5: CREAR UN TENANT DE PRUEBA

En el panel de Super Admin:

1. Clic en botón **"Crear Tenant"**
2. Llenar formulario:
   ```
   Nombre Empresa: Empresa Test SA
   Email: admin@empresatest.com
   Contraseña: Tenant123
   Confirmar: Tenant123
   Plan: standard
   Días de prueba: 30
   ```

3. Clic en **"Crear"**

✅ Debería aparecer el nuevo tenant en la tabla

---

## PASO 6: PROBAR DASHBOARD TENANT

### 6.1 Cerrar sesión

En el sidebar, clic en **"Cerrar Sesión"**

### 6.2 Login como Tenant

Usa las credenciales del tenant:
```
Email: admin@empresatest.com
Contraseña: Tenant123
```

✅ Debería redirigirte a: `http://localhost:8000/dashboard.html`

### 6.3 Verificar Dashboard

Deberías ver:
- Estado de suscripción (Prueba/Standard)
- Consultas este mes: 0 / 4000
- Barra de progreso: 0%
- Sección "Subir Archivo"
- Historial vacío

---

## PASO 7: PROBAR SUBIDA DE ARCHIVO

### 7.1 Crear archivo de prueba

Crea un archivo Excel llamado `numeros_test.xlsx` con esta columna:

| NUMERO |
|--------|
| 7773354612 |
| 5512237348 |
| 2461868437 |

O crea un CSV `numeros_test.csv`:
```csv
NUMERO
7773354612
5512237348
2461868437
```

### 7.2 Subir archivo

1. En el Dashboard, arrastra el archivo a la zona "Subir Archivo"
2. O haz clic y selecciona el archivo
3. Clic en **"Procesar Archivo"**

✅ Debería ver mensaje: "Archivo subido exitosamente. Procesando 3 números..."

### 7.3 Ver progreso

El historial debería mostrar:
- Archivo: `numeros_test.xlsx`
- Estado: **PROCESSING** (azul)
- Progreso: 0% → 33% → 66% → 100%

**Espera ~30 segundos** (3 números × ~7-10s c/u)

### 7.4 Ver resultado completado

El estado cambiará a:
- Estado: **COMPLETED** (verde)
- Progreso: 100%
- Resultados: 3 / 3

### 7.5 Descargar resultados

1. Clic en botón **"Descargar CSV"**
2. Abrir archivo descargado
3. Debería mostrar:
   ```csv
   numero_original,numero_consultado,estado,proveedor_que_atiende,companias
   7773354612,7773354612,ENCONTRADO,AT&T,...
   5512237348,5512237348,ENCONTRADO,MOVISTAR,...
   2461868437,2461868437,ENCONTRADO,MOVISTAR,...
   ```

---

## PASO 8: VERIFICAR LÍMITES

Después de procesar, refresca la página (F5)

Deberías ver actualizado:
- Consultas este mes: **3 / 4000**
- Barra de progreso: **< 1%**

---

## PASO 9: PROBAR SUSPENDER TENANT (como Super Admin)

1. Cerrar sesión del tenant
2. Login como Super Admin (admin@test.com / Admin123)
3. En el panel, buscar el tenant "Empresa Test SA"
4. Clic en botón **"Suspender"**
5. Confirmar

✅ El tenant debería cambiar a estado **"SUSPENDIDO"**

### 9.1 Verificar que tenant suspendido no puede procesar

1. Login como tenant suspendido (admin@empresatest.com / Tenant123)
2. Intentar subir otro archivo
3. Debería mostrar **error** (tenant suspendido)

---

## PASO 10: LIMPIEZA (OPCIONAL)

Para limpiar todo y empezar de nuevo:

```bash
# Detener y eliminar contenedores
docker-compose down -v

# Volver a iniciar
docker-compose up -d

# Crear Super Admin nuevamente
cd backend
python scripts/create_super_admin.py
```

---

## 🐛 TROUBLESHOOTING

### Error: "Cannot connect to database"

**Solución:**
```bash
# Verificar que postgres esté corriendo
docker-compose ps postgres

# Si no está corriendo, reiniciar
docker-compose restart postgres
```

### Error: "Module not found"

**Solución:**
```bash
# Instalar dependencias
cd backend
pip install -r requirements.txt
```

### Error: "Port 8000 already in use"

**Solución:**
```bash
# Ver qué está usando el puerto
netstat -ano | findstr :8000

# Cambiar puerto en docker-compose.yml
# O matar el proceso
taskkill /PID <PID> /F
```

### Frontend no carga

**Verifica:**
1. Que el API esté corriendo: `http://localhost:8000/health`
2. Que el archivo index.html exista
3. Console del navegador (F12) para errores

### Celery no procesa archivos

**Verifica:**
```bash
# Ver logs de Celery
docker-compose logs celery_worker -f

# Verificar que Redis esté corriendo
docker-compose ps redis
```

---

## ✅ CHECKLIST DE PRUEBA

Antes de empezar:
- [ ] Docker Desktop instalado y corriendo
- [ ] Python 3.8+ instalado
- [ ] Navegador (Chrome/Firefox/Edge)

Durante prueba:
- [ ] docker-compose up -d funcionó
- [ ] Todos los servicios están "running"
- [ ] Super Admin creado con script
- [ ] Login Super Admin funciona
- [ ] Crear tenant funciona
- [ ] Login Tenant funciona
- [ ] Subir archivo funciona
- [ ] Procesamiento completado
- [ ] Descargar CSV funciona
- [ ] Límites se actualizan
- [ ] Suspender tenant funciona

---

## 📝 LOGS ÚTILES

```bash
# Ver todos los logs
docker-compose logs -f

# Solo API
docker-compose logs api -f

# Solo Celery
docker-compose logs celery_worker -f

# Solo PostgreSQL
docker-compose logs postgres -f

# Solo Redis
docker-compose logs redis -f
```

---

## 🎯 RESUMEN RÁPIDO

```bash
# 1. Iniciar servicios
docker-compose up -d

# 2. Crear Super Admin
cd backend
python scripts/create_super_admin.py

# 3. Abrir navegador
http://localhost:8000/index.html

# 4. Probar con:
#    Super Admin: admin@test.com / Admin123
#    Crear tenant
#    Probar tenant
#    Subir archivo
#    Descargar resultados
```

---

**¿Listo?** Abre tu terminal y empieza con el PASO 1 🚀
