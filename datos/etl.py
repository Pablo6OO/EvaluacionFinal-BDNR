"""ETL de MercaBox: extrae desde 'mercabox', transforma con Pandas y carga 'mercabox_analitica'."""

import os
from getpass import getpass
import pandas as pd
from pymongo import MongoClient


def main() -> None:
    uri = os.environ.get("MONGO_URI") or getpass("Cadena de conexión de Atlas: ")
    client = MongoClient(uri)
    db_origen = client["mercabox"]
    db_destino = client["mercabox_analitica"]

    # Extracción desde MongoDB Atlas
    df_clientes = pd.DataFrame(list(db_origen["clientes"].find()))
    df_productos = pd.DataFrame(list(db_origen["productos"].find()))
    df_pedidos_raw = pd.DataFrame(list(db_origen["pedidos"].find()))

    n_pedidos_inicial = len(df_pedidos_raw)

    # T4: Convertir fecha de pedido a fecha y obtener mes en formato AAAA-MM
    df_pedidos = df_pedidos_raw.copy()
    df_pedidos["fecha_dt"] = pd.to_datetime(df_pedidos["fecha"], errors="coerce")
    df_pedidos["mes"] = df_pedidos["fecha_dt"].dt.strftime("%Y-%m")

    # T1: Eliminar pedidos duplicados (mismo cliente_id y misma fecha/día: se conserva uno)
    df_pedidos["dia_str"] = df_pedidos["fecha_dt"].dt.strftime("%Y-%m-%d")
    df_pedidos = df_pedidos.drop_duplicates(subset=["cliente_id", "dia_str"], keep="first").copy()
    n_pedidos_sin_dup = len(df_pedidos)

    # Preparar clientes: T2 (normalizar región con strip + title) y cliente_nuevo (registrado en 2025)
    clientes_prep = df_clientes.rename(columns={"_id": "cliente_id", "nombre": "cliente_nombre"}).copy()
    clientes_prep["region"] = (
        clientes_prep["region"]
        .astype(str)
        .str.strip()
        .str.title()
    )
    regiones_unicas = sorted(clientes_prep["region"].dropna().unique().tolist())

    reg_dt = pd.to_datetime(clientes_prep["fecha_registro"], errors="coerce")
    clientes_prep["cliente_nuevo"] = (reg_dt.dt.year == 2025).astype(int)

    # Cruzar pedidos con clientes para traer cliente_nombre, region y cliente_nuevo
    pedidos_cli = df_pedidos.merge(
        clientes_prep[["cliente_id", "cliente_nombre", "region", "cliente_nuevo"]],
        on="cliente_id",
        how="left",
    )

    # T3 y T5: Desanidar items (un registro por ítem) y convertir precio_unitario y cantidad a número
    pedidos_exp = pedidos_cli.explode("items", ignore_index=True)
    items_norm = pd.json_normalize(pedidos_exp["items"])

    items_norm["cantidad_num"] = pd.to_numeric(items_norm["cantidad"], errors="coerce").fillna(0)
    items_norm["precio_num"] = pd.to_numeric(items_norm["precio_unitario"], errors="coerce").fillna(0.0)
    items_norm["subtotal_item"] = items_norm["cantidad_num"] * items_norm["precio_num"]

    # Unir campos del pedido con los ítems normalizados
    base_cols = ["_id", "cliente_id", "cliente_nombre", "region", "fecha_dt", "mes", "estado", "campana", "cliente_nuevo"]
    detalle_base = pd.concat(
        [
            pedidos_exp[base_cols].reset_index(drop=True),
            items_norm[["producto_id", "cantidad_num", "precio_num", "subtotal_item"]].reset_index(drop=True),
        ],
        axis=1,
    )

    # T6: Calcular total del pedido (suma de cantidad * precio_unitario de sus ítems)
    totales_pedido = (
        detalle_base.groupby("_id", as_index=False)["subtotal_item"]
        .sum()
        .rename(columns={"subtotal_item": "total"})
    )

    # Armar pedidos_limpios (un documento por pedido sin duplicados)
    pedidos_limpios = df_pedidos.merge(
        clientes_prep[["cliente_id", "cliente_nombre", "region", "cliente_nuevo"]],
        on="cliente_id",
        how="left",
    ).merge(totales_pedido, on="_id", how="left")

    pedidos_limpios["total"] = pedidos_limpios["total"].fillna(0.0)
    pedidos_limpios["completado"] = (pedidos_limpios["estado"] == "Completado").astype(int)
    pedidos_limpios["campana"] = pedidos_limpios["campana"].fillna("Sin campaña").replace("", "Sin campaña")
    pedidos_limpios["pedido_id"] = pedidos_limpios["_id"]
    pedidos_limpios["fecha"] = pedidos_limpios["fecha_dt"]

    cols_pedidos_limpios = [
        "pedido_id",
        "cliente_id",
        "cliente_nombre",
        "region",
        "fecha",
        "mes",
        "estado",
        "campana",
        "total",
        "completado",
        "cliente_nuevo",
    ]
    df_pedidos_limpios = pedidos_limpios[cols_pedidos_limpios].copy()

    # T5 y T6: detalle_ventas -> un documento por ítem de un pedido 'Completado', unido con productos
    productos_prep = df_productos.rename(columns={"_id": "producto_id", "nombre": "producto"}).copy()

    detalle_completados = detalle_base[detalle_base["estado"] == "Completado"].merge(
        productos_prep[["producto_id", "producto", "categoria"]],
        on="producto_id",
        how="left",
    )
    detalle_completados["campana"] = detalle_completados["campana"].fillna("Sin campaña").replace("", "Sin campaña")
    detalle_completados["pedido_id"] = detalle_completados["_id"]
    detalle_completados["cantidad"] = detalle_completados["cantidad_num"]
    detalle_completados["precio_unitario"] = detalle_completados["precio_num"]
    detalle_completados["monto"] = detalle_completados["subtotal_item"]

    cols_detalle_ventas = [
        "pedido_id",
        "mes",
        "region",
        "campana",
        "producto",
        "categoria",
        "cantidad",
        "precio_unitario",
        "monto",
    ]
    df_detalle_ventas = detalle_completados[cols_detalle_ventas].copy()

    # Escribir en 'mercabox_analitica' reemplazando sin duplicar
    db_destino["pedidos_limpios"].drop()
    db_destino["detalle_ventas"].drop()

    if len(df_pedidos_limpios) > 0:
        db_destino["pedidos_limpios"].insert_many(df_pedidos_limpios.to_dict(orient="records"))
    if len(df_detalle_ventas) > 0:
        db_destino["detalle_ventas"].insert_many(df_detalle_ventas.to_dict(orient="records"))

    # Resumen en consola para el informe y verificación
    print("\n--- Resumen ETL (mercabox -> mercabox_analitica) ---")
    print(f"Pedidos originales: {n_pedidos_inicial}")
    print(f"Pedidos tras eliminar duplicados (T1): {n_pedidos_sin_dup} (eliminados: {n_pedidos_inicial - n_pedidos_sin_dup})")
    print(f"Regiones normalizadas (T2, total {len(regiones_unicas)}): {regiones_unicas}")
    print(f"Documentos en pedidos_limpios: {db_destino['pedidos_limpios'].count_documents({})}")
    print(f"Documentos en detalle_ventas (ítems en Completado): {db_destino['detalle_ventas'].count_documents({})}")


if __name__ == "__main__":
    main()