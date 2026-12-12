"""Consultas analíticas en PyMongo sobre la base 'mercabox'."""

import os
from getpass import getpass
from pymongo import MongoClient


def main() -> None:
    uri = os.environ.get("MONGO_URI") or getpass("Cadena de conexión de Atlas: ")
    db = MongoClient(uri)["mercabox"]

    # Q1: Filtro y proyección (pedidos 'Completado' de un cliente, solo fecha y estado)
    cliente_ejemplo = "cli_169"
    q1_cursor = db.pedidos.find(
        {"cliente_id": cliente_ejemplo, "estado": "Completado"},
        {"_id": 0, "fecha": 1, "estado": 1},
    )
    print(f"\n--- Q1: Pedidos Completados de {cliente_ejemplo} (fecha y estado) ---")
    for doc in q1_cursor:
        print(doc)

    # Q2: $unwind de items para obtener los 5 productos con más unidades vendidas
    q2_pipeline = [
        {"$unwind": "$items"},
        {
            "$group": {
                "_id": "$items.producto_id",
                "unidades_vendidas": {"$sum": {"$toDouble": "$items.cantidad"}},
            }
        },
        {"$sort": {"unidades_vendidas": -1}},
        {"$limit": 5},
        {
            "$lookup": {
                "from": "productos",
                "localField": "_id",
                "foreignField": "_id",
                "as": "producto_info",
            }
        },
        {
            "$project": {
                "_id": 0,
                "producto_id": "$_id",
                "nombre": {"$arrayElemAt": ["$producto_info.nombre", 0]},
                "unidades_vendidas": 1,
            }
        },
    ]
    print("\n--- Q2: Top 5 productos con más unidades vendidas ---")
    for doc in db.pedidos.aggregate(q2_pipeline):
        print(doc)

    # Q3: $group para obtener el total vendido por mes (AAAA-MM)
    q3_pipeline = [
        {"$unwind": "$items"},
        {
            "$addFields": {
                "mes": {"$substrBytes": ["$fecha", 0, 7]},
                "subtotal_item": {
                    "$multiply": [
                        {"$toDouble": "$items.cantidad"},
                        {"$toDouble": "$items.precio_unitario"},
                    ]
                },
            }
        },
        {
            "$group": {
                "_id": "$mes",
                "total_vendido": {"$sum": "$subtotal_item"},
            }
        },
        {"$sort": {"_id": 1}},
        {"$project": {"_id": 0, "mes": "$_id", "total_vendido": 1}},
    ]
    print("\n--- Q3: Total vendido por mes ---")
    for doc in db.pedidos.aggregate(q3_pipeline):
        print(doc)

    # Q4: $lookup entre pedidos y clientes para contar pedidos por región
    q4_pipeline = [
        {
            "$lookup": {
                "from": "clientes",
                "localField": "cliente_id",
                "foreignField": "_id",
                "as": "cliente_info",
            }
        },
        {"$unwind": "$cliente_info"},
        {
            "$group": {
                "_id": "$cliente_info.region",
                "cantidad_pedidos": {"$sum": 1},
            }
        },
        {"$sort": {"cantidad_pedidos": -1}},
        {"$project": {"_id": 0, "region": "$_id", "cantidad_pedidos": 1}},
    ]
    print("\n--- Q4: Cantidad de pedidos por región ---")
    for doc in db.pedidos.aggregate(q4_pipeline):
        print(doc)


if __name__ == "__main__":
    main()