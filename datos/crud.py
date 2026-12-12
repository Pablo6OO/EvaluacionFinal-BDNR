"""Operaciones CRUD en PyMongo sobre la base 'mercabox'."""

import os
from getpass import getpass
from pymongo import MongoClient


def main() -> None:
    uri = os.environ.get("MONGO_URI") or getpass("Cadena de conexión de Atlas: ")
    db = MongoClient(uri)["mercabox"]

    cliente_id_prueba = "cli_9999_prueba"
    producto_id_prueba = "prod_1"

    # 1. CREAR un cliente nuevo
    nuevo_cliente = {
        "_id": cliente_id_prueba,
        "nombre": "Valentina Soto",
        "email": "valentina.soto.prueba@correo-ejemplo.com",
        "region": "Valparaíso",
        "fecha_registro": "2025-02-10T12:00:00",
    }
    # Evita duplicar si corres el script más de una vez
    db.clientes.delete_one({"_id": cliente_id_prueba})
    insert_res = db.clientes.insert_one(nuevo_cliente)
    print(f"\n--- 1. CREAR cliente ---\nInsertado _id: {insert_res.inserted_id}")

    # 2. LEER el cliente creado
    cliente_leido = db.clientes.find_one({"_id": cliente_id_prueba})
    print(f"\n--- 2. LEER cliente ---\n{cliente_leido}")

    # 3. ACTUALIZAR el precio de un producto
    producto_antes = db.productos.find_one({"_id": producto_id_prueba})
    precio_original = producto_antes["precio"]
    nuevo_precio = precio_original + 5000

    db.productos.update_one(
        {"_id": producto_id_prueba},
        {"$set": {"precio": nuevo_precio}},
    )
    producto_actualizado = db.productos.find_one({"_id": producto_id_prueba})
    print(
        f"\n--- 3. ACTUALIZAR precio ({producto_id_prueba}) ---\n"
        f"Precio anterior: {precio_original} -> Nuevo precio: {producto_actualizado['precio']}"
    )

    # Opcional: restaurar precio original para no alterar el catálogo base
    db.productos.update_one(
        {"_id": producto_id_prueba},
        {"$set": {"precio": precio_original}},
    )
    print(f"(Precio de {producto_id_prueba} restaurado a {precio_original} para mantener consistencia)")

    # 4. ELIMINAR el cliente creado
    delete_res = db.clientes.delete_one({"_id": cliente_id_prueba})
    cliente_verificacion = db.clientes.find_one({"_id": cliente_id_prueba})
    print(
        f"\n--- 4. ELIMINAR cliente ---\n"
        f"Eliminados: {delete_res.deleted_count} | Existe tras borrar?: {cliente_verificacion is not None}"
    )


if __name__ == "__main__":
    main()