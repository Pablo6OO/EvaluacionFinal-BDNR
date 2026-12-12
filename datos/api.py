"""API en Flask conectada a MongoDB Atlas ('mercabox_analitica')."""

import os
from getpass import getpass
from flask import Flask, jsonify
from pymongo import MongoClient

app = Flask(__name__)

URI = os.environ.get("MONGO_URI") or getpass("Cadena de conexión de Atlas: ")
CLIENT = MongoClient(URI)
DB_ANALITICA = CLIENT["mercabox_analitica"]


@app.get("/kpis")
def get_kpis():
    col_pedidos = DB_ANALITICA["pedidos_limpios"]

    # K1 y K2: Ventas totales y ticket promedio en pedidos 'Completado'
    pipeline_completados = [
        {"$match": {"estado": "Completado"}},
        {
            "$group": {
                "_id": None,
                "ventas_totales": {"$sum": "$total"},
                "ticket_promedio": {"$avg": "$total"},
                "pedidos_completados": {"$sum": 1},
            }
        },
    ]
    res_comp = list(col_pedidos.aggregate(pipeline_completados))
    ventas_totales = float(res_comp[0]["ventas_totales"]) if res_comp else 0.0
    ticket_promedio = float(res_comp[0]["ticket_promedio"]) if res_comp else 0.0

    # K3 y K4: Tasa de conversión % y Pedidos de clientes nuevos % en pedidos_limpios
    pipeline_tasas = [
        {
            "$group": {
                "_id": None,
                "tasa_conversion_pct": {"$avg": {"$multiply": ["$completado", 100]}},
                "pedidos_clientes_nuevos_pct": {"$avg": {"$multiply": ["$cliente_nuevo", 100]}},
                "total_pedidos_limpios": {"$sum": 1},
            }
        }
    ]
    res_tasas = list(col_pedidos.aggregate(pipeline_tasas))
    tasa_conversion = round(float(res_tasas[0]["tasa_conversion_pct"]), 2) if res_tasas else 0.0
    pedidos_nuevos_pct = round(float(res_tasas[0]["pedidos_clientes_nuevos_pct"]), 2) if res_tasas else 0.0

    return jsonify(
        {
            "k1_ventas_totales": round(ventas_totales, 2),
            "k2_ticket_promedio": round(ticket_promedio, 2),
            "k3_tasa_conversion_pct": tasa_conversion,
            "k4_pedidos_clientes_nuevos_pct": pedidos_nuevos_pct,
            "metas": {
                "k1_ventas_totales": ">= $110.000.000",
                "k2_ticket_promedio": ">= $100.000",
                "k3_tasa_conversion_pct": ">= 80%",
                "k4_pedidos_clientes_nuevos_pct": ">= 25%",
            },
        }
    )


@app.get("/top-productos")
def get_top_productos():
    col_detalle = DB_ANALITICA["detalle_ventas"]

    pipeline_top = [
        {
            "$group": {
                "_id": "$producto",
                "categoria": {"$first": "$categoria"},
                "monto_vendido": {"$sum": "$monto"},
                "unidades_vendidas": {"$sum": "$cantidad"},
            }
        },
        {"$sort": {"monto_vendido": -1}},
        {"$limit": 5},
        {
            "$project": {
                "_id": 0,
                "producto": "$_id",
                "categoria": 1,
                "monto_vendido": {"$round": ["$monto_vendido", 2]},
                "unidades_vendidas": 1,
            }
        },
    ]
    top_5 = list(col_detalle.aggregate(pipeline_top))
    return jsonify({"top_productos": top_5})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)