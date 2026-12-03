from __future__ import annotations

import warnings
from typing import Any
import pandas as pd

from src.conexion import obtener_conexion

warnings.filterwarnings(
    "ignore",
    message="pandas only supports SQLAlchemy connectable.*",
    category=UserWarning,
)


def _leer_df(sql: str, params: tuple[Any, ...] | dict[str, Any] | None = None) -> pd.DataFrame:
    """Ejecuta una consulta SQL en PostgreSQL y devuelve un DataFrame sin emitir UserWarning."""
    with obtener_conexion() as conn:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            if params is not None:
                return pd.read_sql_query(sql, conn, params=params)
            return pd.read_sql_query(sql, conn)


def cargar_caso_completo(id_caso: int) -> dict[str, Any]:
    """
    Carga desde PostgreSQL el registro del caso y sus tablas asociadas:
    `producto`, `recurso` y `consumo`.
    """
    caso_id = int(id_caso)

    df_caso = _leer_df(
        """
        SELECT id_caso, nombre, descripcion, sentido
        FROM caso
        WHERE id_caso = %s
        """,
        (caso_id,),
    )
    if df_caso.empty:
        raise ValueError(f"No existe un caso con id_caso={caso_id}.")

    caso_dict = df_caso.iloc[0].to_dict()

    df_productos = _leer_df(
        """
        SELECT id_producto, id_caso, nombre, unidad, valor_unitario, minimo, maximo
        FROM producto
        WHERE id_caso = %s
        ORDER BY id_producto
        """,
        (caso_id,),
    )

    df_recursos = _leer_df(
        """
        SELECT id_recurso, id_caso, nombre, unidad, disponibilidad, tipo_restriccion, costo_unitario
        FROM recurso
        WHERE id_caso = %s
        ORDER BY id_recurso
        """,
        (caso_id,),
    )

    df_consumos = _leer_df(
        """
        SELECT c.id_producto, c.id_recurso, c.cantidad
        FROM consumo c
        INNER JOIN producto p ON c.id_producto = p.id_producto
        WHERE p.id_caso = %s
        ORDER BY c.id_producto, c.id_recurso
        """,
        (caso_id,),
    )

    return {
        "caso": caso_dict,
        "productos": df_productos,
        "recursos": df_recursos,
        "consumos": df_consumos,
    }


def validar_datos_caso(datos: dict[str, Any]) -> None:
    """Valida que el caso tenga productos, recursos y campos numéricos coherentes."""
    caso = datos.get("caso") or {}
    sentido = str(caso.get("sentido", "")).strip().lower()
    if sentido not in {"max", "min"}:
        raise ValueError(f"Sentido de optimización inválido en caso: '{caso.get('sentido')}'.")

    df_productos = datos.get("productos")
    if df_productos is None or df_productos.empty:
        raise ValueError("El caso no tiene productos registrados.")

    df_recursos = datos.get("recursos")
    if df_recursos is None or df_recursos.empty:
        raise ValueError("El caso no tiene recursos registrados.")

    if df_productos["valor_unitario"].isna().any():
        raise ValueError("Hay productos sin valor_unitario definido.")

    if df_recursos["disponibilidad"].isna().any():
        raise ValueError("Hay recursos sin disponibilidad definida.")

def listar_casos() -> pd.DataFrame:
    """Devuelve todos los casos registrados, ordenados por id."""
    return _leer_df(
        """
        SELECT id_caso, nombre, descripcion, sentido
        FROM caso
        ORDER BY id_caso
        """
    )


def _valor_o_none(valor: Any) -> Any:
    """Devuelve None si el valor está vacío (NaN o None); en otro caso, el mismo valor."""
    if valor is None:
        return None
    try:
        if pd.isna(valor):
            return None
    except (TypeError, ValueError):
        pass
    return valor


def _texto_requerido(valor: Any, campo: str) -> str:
    """Valida que un texto no esté vacío y lo devuelve sin espacios sobrantes."""
    texto = str(_valor_o_none(valor) or "").strip()
    if not texto:
        raise ValueError(f"El campo '{campo}' no puede quedar vacío.")
    return texto


def crear_caso(nombre: str, descripcion: str, sentido: str) -> int:
    """Registra un caso nuevo y devuelve su id."""
    with obtener_conexion() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO caso (nombre, descripcion, sentido)
                VALUES (%s, %s, %s)
                RETURNING id_caso
                """,
                (_texto_requerido(nombre, "nombre"), descripcion.strip() or None, sentido),
            )
            return int(cur.fetchone()[0])


def actualizar_caso(id_caso: int, nombre: str, descripcion: str, sentido: str) -> None:
    """Modifica el nombre, la descripción y el sentido de un caso."""
    with obtener_conexion() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE caso SET nombre = %s, descripcion = %s, sentido = %s
                WHERE id_caso = %s
                """,
                (_texto_requerido(nombre, "nombre"), descripcion.strip() or None, sentido, int(id_caso)),
            )


def eliminar_caso(id_caso: int) -> None:
    """Elimina un caso con todos sus productos, recursos, consumos y escenarios."""
    with obtener_conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM caso WHERE id_caso = %s", (int(id_caso),))


def guardar_productos(id_caso: int, df: pd.DataFrame) -> None:
    """
    Sincroniza los productos de un caso con la tabla editada: actualiza las filas
    existentes, inserta las nuevas (sin id) y elimina las que ya no aparecen.
    """
    caso_id = int(id_caso)
    with obtener_conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_producto FROM producto WHERE id_caso = %s", (caso_id,))
            ids_actuales = {int(fila[0]) for fila in cur.fetchall()}
            ids_editados = {
                int(v) for v in df["id_producto"] if _valor_o_none(v) is not None
            }

            for id_borrar in ids_actuales - ids_editados:
                cur.execute("DELETE FROM producto WHERE id_producto = %s", (id_borrar,))

            for _, fila in df.iterrows():
                valores = (
                    _texto_requerido(fila["nombre"], "producto"),
                    str(_valor_o_none(fila["unidad"]) or "unidad").strip(),
                    float(_valor_o_none(fila["valor_unitario"]) or 0),
                    float(_valor_o_none(fila["minimo"]) or 0),
                    _valor_o_none(fila["maximo"]),
                )
                id_prod = _valor_o_none(fila["id_producto"])
                if id_prod is not None and int(id_prod) in ids_actuales:
                    cur.execute(
                        """
                        UPDATE producto
                        SET nombre = %s, unidad = %s, valor_unitario = %s, minimo = %s, maximo = %s
                        WHERE id_producto = %s
                        """,
                        (*valores, int(id_prod)),
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO producto (nombre, unidad, valor_unitario, minimo, maximo, id_caso)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (*valores, caso_id),
                    )


def guardar_recursos(id_caso: int, df: pd.DataFrame) -> None:
    """
    Sincroniza los recursos de un caso con la tabla editada: actualiza las filas
    existentes, inserta las nuevas (sin id) y elimina las que ya no aparecen.
    """
    caso_id = int(id_caso)
    with obtener_conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_recurso FROM recurso WHERE id_caso = %s", (caso_id,))
            ids_actuales = {int(fila[0]) for fila in cur.fetchall()}
            ids_editados = {
                int(v) for v in df["id_recurso"] if _valor_o_none(v) is not None
            }

            for id_borrar in ids_actuales - ids_editados:
                cur.execute("DELETE FROM recurso WHERE id_recurso = %s", (id_borrar,))

            for _, fila in df.iterrows():
                disponibilidad = _valor_o_none(fila["disponibilidad"])
                if disponibilidad is None:
                    raise ValueError(f"El recurso '{fila['nombre']}' no tiene disponibilidad.")
                valores = (
                    _texto_requerido(fila["nombre"], "recurso"),
                    _texto_requerido(fila["unidad"], "unidad"),
                    float(disponibilidad),
                    str(_valor_o_none(fila["tipo_restriccion"]) or "<=").strip(),
                    float(_valor_o_none(fila["costo_unitario"]) or 0),
                )
                id_rec = _valor_o_none(fila["id_recurso"])
                if id_rec is not None and int(id_rec) in ids_actuales:
                    cur.execute(
                        """
                        UPDATE recurso
                        SET nombre = %s, unidad = %s, disponibilidad = %s,
                            tipo_restriccion = %s, costo_unitario = %s
                        WHERE id_recurso = %s
                        """,
                        (*valores, int(id_rec)),
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO recurso
                            (nombre, unidad, disponibilidad, tipo_restriccion, costo_unitario, id_caso)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (*valores, caso_id),
                    )


def guardar_consumos(id_caso: int, matriz: pd.DataFrame) -> None:
    """
    Reemplaza los consumos de un caso con los de la matriz editada.
    La matriz tiene como índice el id_producto y como columnas el id_recurso.
    Solo se guardan las cantidades mayores que cero.
    """
    filas = []
    for id_prod, fila in matriz.iterrows():
        for id_rec, cantidad in fila.items():
            cant = _valor_o_none(cantidad)
            if cant is not None and float(cant) < 0:
                raise ValueError("Los consumos no pueden ser negativos.")
            if cant is not None and float(cant) > 0:
                filas.append((int(id_prod), int(id_rec), float(cant)))

    with obtener_conexion() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                DELETE FROM consumo
                WHERE id_producto IN (SELECT id_producto FROM producto WHERE id_caso = %s)
                """,
                (int(id_caso),),
            )
            cur.executemany(
                "INSERT INTO consumo (id_producto, id_recurso, cantidad) VALUES (%s, %s, %s)",
                filas,
            )
