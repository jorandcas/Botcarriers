#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para crear el Super Admin inicial
"""
import sys
import os

# Agregar el directorio app al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.database import init_db, get_db
from app.models.super_admin import SuperAdmin
from app.core.auth import AuthManager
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
    db = get_db().__next__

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


def main():
    """Función principal"""
    print("\n" + "=" * 70)
    print(" " * 20 + "CREAR SUPER ADMIN")
    print("=" * 70)
    print()

    # Inicializar base de datos
    print("📊 Inicializando base de datos...")
    if not init_db():
        print("❌ Error inicializando base de datos")
        return

    print("✅ Base de datos inicializada")
    print()

    # Solicitar datos
    print("📝 Ingrese los datos del Super Admin:")
    email = input("  Email: ").strip()
    password = input("  Contraseña: ").strip()
    confirm_password = input("  Confirmar Contraseña: ").strip()
    full_name = input("  Nombre completo (opcional): ").strip() or None

    # Validar
    if not email or not password:
        print("❌ Email y contraseña son obligatorios")
        return

    if password != confirm_password:
        print("❌ Las contraseñas no coinciden")
        return

    if len(password) < 6:
        print("❌ La contraseña debe tener al menos 6 caracteres")
        return

    # Crear Super Admin
    print()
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
        print()

    return admin


if __name__ == "__main__":
    main()
