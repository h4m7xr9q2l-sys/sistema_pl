from __future__ import annotations

from typing import Any
import pandas as pd


def _fmt_num(valor: Any, decimales: int = 2, por_defecto: str = "N/A") -> str:
    """Formatea un valor numérico con separador de miles y decimales fijos."""
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return por_defecto
    try:
        num = float(valor)
    except (TypeError, ValueError):
        return str(valor)
    return f"{num:,.{decimales}f}"


def _imprimir_tabla(encabezados: list[str], filas: list[list[str]], alineaciones: list[str] | None = None) -> None:
    """Imprime una tabla de texto alineada en consola sin dependencias externas."""
    if not filas:
        print("  (Sin registros para mostrar)")
        return

    if alineaciones is None:
        alineaciones = ["l"] * len(encabezados)

    anchos = [len(h) for h in encabezados]
    for fila in filas:
        for i, celda in enumerate(fila):
            if i < len(anchos):
                anchos[i] = max(anchos[i], len(str(celda)))

    def _formatear_fila(valores: list[str]) -> str:
        partes = []
        for i, val in enumerate(valores):
            s = str(val)
            w = anchos[i]
            al = alineaciones[i] if i < len(alineaciones) else "l"
            if al == "r":
                partes.append(s.rjust(w))
            elif al == "c":
                partes.append(s.center(w))
            else:
                partes.append(s.ljust(w))
        return " | ".join(partes)

    linea_encabezado = _formatear_fila(encabezados)
    separador = "-+-".join("-" * w for w in anchos)

    print(linea_encabezado)
    print(separador)
    for fila in filas:
        print(_formatear_fila(fila))


def imprimir_solucion(resultado: dict[str, Any], decimales: int = 2) -> None:
    """Imprime el resumen de optimización, variables de decisión y uso de recursos."""
    id_caso = resultado.get("id_caso", "?")
    nombre_caso = resultado.get("nombre_caso", "Caso sin nombre")
    sentido = str(resultado.get("sentido", "")).upper()
    estado = resultado.get("estado", "Desconocido")
    valor_z = resultado.get("valor_objetivo")

    print("=" * 78)
    print(f"SOLUCIÓN DE PROGRAMACIÓN LINEAL — Caso #{id_caso}: {nombre_caso}")
    print("=" * 78)
    print(f"Sentido : {sentido or 'N/A'}")
    print(f"Estado  : {estado}")
    print(f"Valor Z : {_fmt_num(valor_z, decimales=decimales)}")
    print()

    df_prod: pd.DataFrame = resultado.get("productos", pd.DataFrame())
    print("--- Plan de Producción (Variables de Decisión) ---")
    if isinstance(df_prod, pd.DataFrame) and not df_prod.empty:
        enc_prod = ["ID", "Producto", "Unidad", "Cantidad", "Coef. Z", "C. Reducido"]
        filas_prod: list[list[str]] = []
        for _, row in df_prod.iterrows():
            filas_prod.append(
                [
                    str(row.get("id_producto", "")),
                    str(row.get("nombre", "")),
                    str(row.get("unidad", "")),
                    _fmt_num(row.get("cantidad"), decimales=decimales),
                    _fmt_num(row.get("coef_objetivo"), decimales=decimales),
                    _fmt_num(row.get("costo_reducido"), decimales=decimales),
                ]
            )
        _imprimir_tabla(enc_prod, filas_prod, ["r", "l", "l", "r", "r", "r"])
    else:
        print("  (Sin datos de productos)")
    print()

    df_rec: pd.DataFrame = resultado.get("recursos", pd.DataFrame())
    print("--- Uso de Recursos y Restricciones ---")
    if isinstance(df_rec, pd.DataFrame) and not df_rec.empty:
        enc_rec = ["ID", "Recurso", "Tipo", "Disp.", "Uso", "Unidad"]
        filas_rec: list[list[str]] = []
        for _, row in df_rec.iterrows():
            filas_rec.append(
                [
                    str(row.get("id_recurso", "")),
                    str(row.get("nombre", "")),
                    str(row.get("tipo_restriccion", "")),
                    _fmt_num(row.get("disponibilidad"), decimales=decimales),
                    _fmt_num(row.get("uso"), decimales=decimales),
                    str(row.get("unidad", "")),
                ]
            )
        _imprimir_tabla(enc_rec, filas_rec, ["r", "l", "c", "r", "r", "l"])
    else:
        print("  (Sin datos de recursos)")
    print()


def imprimir_sensibilidad(sensibilidad: dict[str, Any], decimales: int = 2) -> None:
    """Imprime las tablas de sensibilidad para recursos y coeficientes objetivo."""
    id_caso = sensibilidad.get("id_caso", "?")
    nombre_caso = sensibilidad.get("nombre_caso", "Caso sin nombre")
    estado = sensibilidad.get("estado", "Desconocido")
    valor_z = sensibilidad.get("valor_objetivo")

    print("=" * 78)
    print(f"ANÁLISIS DE SENSIBILIDAD — Caso #{id_caso}: {nombre_caso}")
    print("=" * 78)
    print(f"Estado  : {estado} | Valor Z base: {_fmt_num(valor_z, decimales=decimales)}")
    print()

    df_rec_s: pd.DataFrame = sensibilidad.get("recursos_sensibilidad", pd.DataFrame())
    print("--- Sensibilidad de Recursos (Lado Derecho b_i) ---")
    if isinstance(df_rec_s, pd.DataFrame) and not df_rec_s.empty:
        enc_rec = [
            "Recurso",
            "Disp.",
            "Uso",
            "Holgura",
            "Estado",
            "Precio Sombra",
        ]
        filas_rec: list[list[str]] = []
        for _, row in df_rec_s.iterrows():
            filas_rec.append(
                [
                    str(row.get("nombre", "")),
                    _fmt_num(row.get("disponibilidad"), decimales=decimales),
                    _fmt_num(row.get("uso"), decimales=decimales),
                    _fmt_num(row.get("holgura"), decimales=decimales),
                    str(row.get("estado_restriccion", "")),
                    _fmt_num(row.get("precio_sombra"), decimales=decimales),
                ]
            )
        _imprimir_tabla(enc_rec, filas_rec, ["l", "r", "r", "r", "c", "r"])
    else:
        print("  (Sin datos de sensibilidad de recursos)")
    print()

    df_prod_s: pd.DataFrame = sensibilidad.get("productos_sensibilidad", pd.DataFrame())
    print("--- Sensibilidad de Productos (Coeficiente Objetivo c_j) ---")
    if isinstance(df_prod_s, pd.DataFrame) and not df_prod_s.empty:
        enc_prod = [
            "Producto",
            "Cantidad",
            "Coef. Actual",
            "Costo Reducido",
        ]
        filas_prod: list[list[str]] = []
        for _, row in df_prod_s.iterrows():
            filas_prod.append(
                [
                    str(row.get("nombre", "")),
                    _fmt_num(row.get("cantidad"), decimales=decimales),
                    _fmt_num(row.get("coef_objetivo"), decimales=decimales),
                    _fmt_num(row.get("costo_reducido"), decimales=decimales),
                ]
            )
        _imprimir_tabla(enc_prod, filas_prod, ["l", "r", "r", "r"])
    else:
        print("  (Sin datos de sensibilidad de productos)")
    print()


def imprimir_reporte_completo(
    resultado: dict[str, Any],
    sensibilidad: dict[str, Any] | None = None,
    decimales: int = 2,
) -> None:
    """Imprime la solución completa y, si se proporciona, su análisis de sensibilidad."""
    imprimir_solucion(resultado, decimales=decimales)
    if sensibilidad is not None:
        imprimir_sensibilidad(sensibilidad, decimales=decimales)

def imprimir_comparacion(comparacion: dict[str, Any], decimales: int = 2) -> None:
    """Imprime la comparación entre dos escenarios guardados (A y B)."""
    esc_a = comparacion.get("escenario_a", {})
    esc_b = comparacion.get("escenario_b", {})

    print("=" * 78)
    print(f"COMPARACIÓN DE ESCENARIOS — Caso: {esc_a.get('nombre_caso', '')}")
    print("=" * 78)
    print(f"A: #{esc_a.get('id_escenario', '?')} {esc_a.get('nombre', '')}")
    print(f"B: #{esc_b.get('id_escenario', '?')} {esc_b.get('nombre', '')}")
    print(
        f"Valor Z  A: {_fmt_num(comparacion.get('valor_objetivo_a'), decimales=decimales)}"
        f" | B: {_fmt_num(comparacion.get('valor_objetivo_b'), decimales=decimales)}"
        f" | Diferencia: {_fmt_num(comparacion.get('dif_valor_objetivo'), decimales=decimales)}"
    )
    print()

    df_prod: pd.DataFrame = comparacion.get("productos", pd.DataFrame())
    print("--- Productos ---")
    filas_prod: list[list[str]] = []
    for _, row in df_prod.iterrows():
        filas_prod.append(
            [
                str(row.get("nombre", "")),
                _fmt_num(row.get("coef_objetivo_a"), decimales=decimales),
                _fmt_num(row.get("coef_objetivo_b"), decimales=decimales),
                _fmt_num(row.get("cantidad_a"), decimales=decimales),
                _fmt_num(row.get("cantidad_b"), decimales=decimales),
                _fmt_num(row.get("dif_cantidad"), decimales=decimales),
            ]
        )
    _imprimir_tabla(
        ["Producto", "Coef. A", "Coef. B", "Cant. A", "Cant. B", "Dif."],
        filas_prod,
        ["l", "r", "r", "r", "r", "r"],
    )
    print()

    df_rec: pd.DataFrame = comparacion.get("recursos", pd.DataFrame())
    print("--- Recursos ---")
    filas_rec: list[list[str]] = []
    for _, row in df_rec.iterrows():
        filas_rec.append(
            [
                str(row.get("nombre", "")),
                _fmt_num(row.get("uso_a"), decimales=decimales),
                _fmt_num(row.get("uso_b"), decimales=decimales),
                _fmt_num(row.get("precio_sombra_a"), decimales=decimales),
                _fmt_num(row.get("precio_sombra_b"), decimales=decimales),
            ]
        )
    _imprimir_tabla(
        ["Recurso", "Uso A", "Uso B", "P. Sombra A", "P. Sombra B"],
        filas_rec,
        ["l", "r", "r", "r", "r"],
    )
    print()