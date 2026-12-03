from __future__ import annotations

from typing import Any
import pandas as pd

from src.conexion import obtener_conexion
from src.datos import _leer_df


def _a_float(valor: Any) -> float | None:
    """Convierte un valor a float, devolviendo None si está vacío."""
    if valor is None or pd.isna(valor):
        return None
    return float(valor)


def guardar_escenario(sensibilidad: dict[str, Any], nombre: str) -> int:
    """
    Guarda en la base de datos un escenario resuelto: el registro en `escenario`
    y sus resultados en `resultado_producto` y `resultado_recurso`.
    Recibe el diccionario retornado por `analizar_sensibilidad` y devuelve el id
    del escenario creado. Todo se guarda en una sola transacción.
    """
    id_caso = int(sensibilidad["id_caso"])
    estado = str(sensibilidad.get("estado") or "Desconocido")
    valor_z = _a_float(sensibilidad.get("valor_objetivo"))
    optimo = valor_z is not None and "optimal" in estado.lower()

    with obtener_conexion() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO escenario (id_caso, nombre, estado, valor_objetivo)
                VALUES (%s, %s, %s, %s)
                RETURNING id_escenario
                """,
                (id_caso, nombre, estado, valor_z),
            )
            id_escenario = int(cur.fetchone()[0])

            if optimo:
                filas_prod = [
                    (
                        id_escenario,
                        int(fila["id_producto"]),
                        float(fila["coef_objetivo"]),
                        float(fila["cantidad"]),
                        _a_float(fila["costo_reducido"]),
                    )
                    for _, fila in sensibilidad["productos_sensibilidad"].iterrows()
                ]
                cur.executemany(
                    """
                    INSERT INTO resultado_producto
                        (id_escenario, id_producto, coef_objetivo, cantidad, costo_reducido)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    filas_prod,
                )

                filas_rec = [
                    (
                        id_escenario,
                        int(fila["id_recurso"]),
                        float(fila["disponibilidad"]),
                        float(fila["uso"]),
                        _a_float(fila["holgura"]),
                        _a_float(fila["precio_sombra"]),
                    )
                    for _, fila in sensibilidad["recursos_sensibilidad"].iterrows()
                ]
                cur.executemany(
                    """
                    INSERT INTO resultado_recurso
                        (id_escenario, id_recurso, disponibilidad, uso, holgura, precio_sombra)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    filas_rec,
                )

    return id_escenario


def listar_escenarios(id_caso: int) -> pd.DataFrame:
    """Devuelve los escenarios guardados de un caso, del más reciente al más antiguo."""
    return _leer_df(
        """
        SELECT id_escenario, nombre, fecha, estado, valor_objetivo
        FROM escenario
        WHERE id_caso = %s
        ORDER BY fecha DESC, id_escenario DESC
        """,
        (int(id_caso),),
    )


def cargar_escenario(id_escenario: int) -> dict[str, Any]:
    """Carga un escenario guardado con sus resultados de productos y recursos."""
    esc_id = int(id_escenario)

    df_esc = _leer_df(
        """
        SELECT e.id_escenario, e.id_caso, c.nombre AS nombre_caso, e.nombre,
               e.fecha, e.estado, e.valor_objetivo
        FROM escenario e
        INNER JOIN caso c ON e.id_caso = c.id_caso
        WHERE e.id_escenario = %s
        """,
        (esc_id,),
    )
    if df_esc.empty:
        raise ValueError(f"No existe un escenario con id_escenario={esc_id}.")

    df_prod = _leer_df(
        """
        SELECT rp.id_producto, p.nombre, p.unidad, rp.coef_objetivo,
               rp.cantidad, rp.costo_reducido
        FROM resultado_producto rp
        INNER JOIN producto p ON rp.id_producto = p.id_producto
        WHERE rp.id_escenario = %s
        ORDER BY rp.id_producto
        """,
        (esc_id,),
    )

    df_rec = _leer_df(
        """
        SELECT rr.id_recurso, r.nombre, r.unidad, rr.disponibilidad,
               rr.uso, rr.holgura, rr.precio_sombra
        FROM resultado_recurso rr
        INNER JOIN recurso r ON rr.id_recurso = r.id_recurso
        WHERE rr.id_escenario = %s
        ORDER BY rr.id_recurso
        """,
        (esc_id,),
    )

    return {
        "escenario": df_esc.iloc[0].to_dict(),
        "productos": df_prod,
        "recursos": df_rec,
    }


def comparar_escenarios(id_escenario_a: int, id_escenario_b: int) -> dict[str, Any]:
    """
    Compara dos escenarios del mismo caso. Para cada producto y recurso muestra
    el valor en A, el valor en B y la diferencia (B - A).
    """
    esc_a = cargar_escenario(id_escenario_a)
    esc_b = cargar_escenario(id_escenario_b)

    if int(esc_a["escenario"]["id_caso"]) != int(esc_b["escenario"]["id_caso"]):
        raise ValueError("Solo se pueden comparar escenarios del mismo caso.")

    prod_a = esc_a["productos"][["id_producto", "nombre", "coef_objetivo", "cantidad"]]
    prod_b = esc_b["productos"][["id_producto", "coef_objetivo", "cantidad"]]
    df_prod = prod_a.merge(prod_b, on="id_producto", how="outer", suffixes=("_a", "_b"))
    for col in ["coef_objetivo_a", "coef_objetivo_b", "cantidad_a", "cantidad_b"]:
        df_prod[col] = df_prod[col].astype(float)
    df_prod["dif_cantidad"] = df_prod["cantidad_b"] - df_prod["cantidad_a"]

    rec_a = esc_a["recursos"][["id_recurso", "nombre", "disponibilidad", "uso", "precio_sombra"]]
    rec_b = esc_b["recursos"][["id_recurso", "disponibilidad", "uso", "precio_sombra"]]
    df_rec = rec_a.merge(rec_b, on="id_recurso", how="outer", suffixes=("_a", "_b"))
    for col in [
        "disponibilidad_a", "disponibilidad_b", "uso_a", "uso_b",
        "precio_sombra_a", "precio_sombra_b",
    ]:
        df_rec[col] = df_rec[col].astype(float)
    df_rec["dif_uso"] = df_rec["uso_b"] - df_rec["uso_a"]

    z_a = _a_float(esc_a["escenario"]["valor_objetivo"])
    z_b = _a_float(esc_b["escenario"]["valor_objetivo"])

    return {
        "escenario_a": esc_a["escenario"],
        "escenario_b": esc_b["escenario"],
        "valor_objetivo_a": z_a,
        "valor_objetivo_b": z_b,
        "dif_valor_objetivo": (z_b - z_a) if z_a is not None and z_b is not None else None,
        "productos": df_prod,
        "recursos": df_rec,
    }