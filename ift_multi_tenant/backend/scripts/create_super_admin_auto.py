#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para crear el Super Admin inicial con argumentos de línea de comandos
"""
import sys
import os

# Agregar el directorio app al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.database import init_db, get_db
from app.models.super_admin import SuperAdmin
import uuid


def create_super_admin(email: str, password: str, full_name: str = None) -> SuperAdmin:
    """
    Crea un Super Admin

    Args:
        email: Email del super admin
        password: Contraseña
        full_name: Nombre completo (opcional)

    Returns:
        SuperAdmin creado
    """
    # Obtener sesión de base de datos
    db_gen = get_db()
    db = next(db_gen)

    try:
        # Verificar si ya existe
        existing = db.query(SuperAdmin).filter(SuperAdmin.email == email).first()
        if existing:
            print(f"❌ Ya existe un SuperAdmin con email {email}")
            return None

        # Crear SuperAdmin
        admin_id = str(uuid.uuid4())
        admin = SuperAdmin(
            id=admin_id,
            email=email,
            full_name=full_name,
            is_active=True,
            can_create_tenants=True,
            can_delete_tenants=True,
            can_view_all_tenants=True
        )

        # Establecer contraseña
        admin.set_password(password)

        db.add(admin)
        db.commit()
        db.refresh(admin)

        print(f"✅ SuperAdmin creado exitosamente:")
        print(f"   ID: {admin.id}")
        print(f"   Email: {admin.email}")
        print(f"   Nombre: {admin.full_name}")

        return admin
    finally:
        # Cerrar la sesión
        db.close()


def main():
    """Función principal"""
    # Obtener argumentos de línea de comandos
    if len(sys.argv) < 3:
        print("Uso: python create_super_admin_auto.py <email> <password> [full_name]")
        sys.exit(1)

    email = sys.argv[1]
    password = sys.argv[2]
    full_name = sys.argv[3] if len(sys.argv) > 3 else "Super Admin"

    print("\n" + "=" * 70)
    print(" " * 20 + "CREAR SUPER ADMIN")
    print("=" * 70)
    print()

    # Validar
    if len(password) < 6:
        print("❌ La contraseña debe tener al menos 6 caracteres")
        return

    # Inicializar base de datos
    print("📊 Inicializando base de datos...")
    if not init_db():
        print("❌ Error inicializando base de datos")
        return

    print("✅ Base de datos inicializada")
    print()

    # Crear Super Admin
    print("🔒 Creando Super Admin...")
    admin = create_super_admin(email, password, full_name)

    if admin:
        print()
        print("=" * 70)
        print("🎉 SuperAdmin creado exitosamente")
        print("=" * 70)
        print()
        print("📝 Puedes hacer login con:")
        print(f"   Email: {admin.email}")
        print(f"   Contraseña: {password}")
        print()
        print("🔗 API Login: POST /api/auth/login")
        print("🔗 Frontend: http://localhost:80/admin.html")
        print()

    return admin


if __name__ == "__main__":
    main()
