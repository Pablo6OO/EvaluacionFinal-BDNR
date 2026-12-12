# Evaluación Final Transversal — MercaBox (BDY0101)

Solución de base de datos no relacional, procesamiento ETL, API REST y visualización analítica para el caso **MercaBox** (primer semestre de 2025), desarrollada con **MongoDB Atlas (Clúster M0)**, **Python 3.12** (`PyMongo`, `Pandas`, `Flask`) y **Atlas Charts**.

## Estructura del repositorio

- `cargar.py`: Carga inicial de datos crudos (`clientes.json`, `productos.json` y `pedidos.json`) hacia la base `mercabox`.
- `consultas.py`: Consultas y agregaciones `Q1` a `Q4` sobre `mercabox`.
- `crud.py`: Operaciones de crear, leer, actualizar y eliminar.
- `etl.py`: Limpieza y transformación `T1` a `T6` con Pandas para poblar `mercabox_analitica` (`pedidos_limpios` y `detalle_ventas`) sin duplicados ante reejecuciones.
- `api.py`: API en Flask con los endpoints `GET /kpis` y `GET /top-productos`.
- `agregar_pedidos.py`: Script de prueba para agregar pedidos y validar la actualización posterior con `etl.py`.
- `clientes.json`, `productos.json`, `pedidos.json`: Conjuntos de datos de entrada.
- `requirements.txt`: Dependencias de Python del proyecto.
- `evidencias/`: Capturas de pantalla de consola, API, dashboard y pruebas de actualización.

## Requisitos y configuración

1. Contar con **Python 3.12** instalado y acceso a un clúster **MongoDB Atlas** configurado con usuario y red habilitada.
2. Instalar dependencias ejecutando `py -3.12 -m pip install -r requirements.txt`.
3. **Seguridad:** No se incluyen contraseñas ni cadenas de conexión con credenciales en este repositorio. La conexión a Atlas se proporciona al ejecutar los scripts o mediante variable de entorno.

## Orden de ejecución

1. **Ingesta inicial:** ejecutar `py -3.12 cargar.py`.
2. **Consultas y CRUD:** ejecutar `py -3.12 consultas.py` y luego `py -3.12 crud.py`.
3. **Transformación ETL (`mercabox` -> `mercabox_analitica`):** ejecutar `py -3.12 etl.py`.
4. **API Flask:** ejecutar `py -3.12 api.py` y revisar `[http://127.0.0.1:5000/kpis](http://127.0.0.1:5000/kpis)` y `[http://127.0.0.1:5000/top-productos](http://127.0.0.1:5000/top-productos)`.
5. **Dashboard en Atlas Charts:** abrir el panel **MercaBox - Panel de ventas** conectado a `mercabox_analitica` con KPIs (`K1`-`K4`), gráficos (`V1`-`V5`), filtro por región y actualización automática programada.
6. **Prueba de actualización:** ejecutar `py -3.12 agregar_pedidos.py` y luego `py -3.12 etl.py` (en clúster gratuito M0, el refresco manual en Atlas Charts está restringido a planes de pago y los cambios se reflejan según la actualización automática programada)[cite: 1, 2, 11, 13, 15].
