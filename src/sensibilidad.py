from __future__ import annotations

from typing import Any
import pandas as pd


TOLERANCIA = 1e-6


def _limpiar(valor: Any) -> float | None:
    """Convierte a float y redondea a cero los valores numéricamente despreciables (como -0.0)."""
    if valor is None or pd.isna(valor):
        return None
    num = float(valor)
    return 0.0 if abs(num) <= TOLERANCIA else num


def _calcular_holgura_real(
    tipo: str,
    disponibilidad: float,
    uso: float | None,
) -> tuple[float | None, str]:
    """Calcula la holgura real y si la restricción está activa (el recurso se agota)."""
    if uso is None:
        return None, "sin_solucion"

    tipo_limpio = str(tipo).strip()
    if tipo_limpio == ">=":
        holgura = uso - disponibilidad
    elif tipo_limpio == "=":
        holgura = abs(uso - disponibilidad)
    else:
        holgura = disponibilidad - uso

    if abs(holgura) <= TOLERANCIA:
        return 0.0, "activa"
    if holgura < 0:
        return float(holgura), "violada"
    return float(holgura), "holgura"


def _es_optimo(resultado: dict[str, Any]) -> bool:
    """Verifica si el resultado corresponde a una solución óptima utilizable."""
    estado = str(resultado.get("estado", "")).lower()
    return resultado.get("valor_objetivo") is not None and "optimal" in estado


def analizar_sensibilidad(resultado: dict[str, Any]) -> dict[str, Any]:
    """
    Genera el análisis de sensibilidad a partir del diccionario retornado por
    `resolver_caso(id_caso)`. Usa los precios sombra y costos reducidos que el
    solver ya calculó, sin volver a resolver el modelo.
    """
    optimo = _es_optimo(resultado)
    df_recursos = resultado["recursos"]
    df_productos = resultado["productos"]

    filas_recursos: list[dict[str, Any]] = []
    for _, rec in df_recursos.iterrows():
        disp = float(rec["disponibilidad"])
        uso = _limpiar(rec["uso"]) if optimo else None
        holgura, estado_rest = _calcular_holgura_real(rec["tipo_restriccion"], disp, uso)
        precio_sombra = _limpiar(rec["precio_sombra"]) if optimo else None
        if estado_rest == "holgura":
            precio_sombra = 0.0

        filas_recursos.append(
            {
                "id_recurso": int(rec["id_recurso"]),
                "nombre": rec["nombre"],
                "unidad": rec["unidad"],
                "tipo_restriccion": str(rec["tipo_restriccion"]).strip(),
                "disponibilidad": disp,
                "uso": uso,
                "holgura": holgura,
                "estado_restriccion": estado_rest,
                "precio_sombra": precio_sombra,
            }
        )

    filas_productos: list[dict[str, Any]] = []
    for _, prod in df_productos.iterrows():
        filas_productos.append(
            {
                "id_producto": int(prod["id_producto"]),
                "nombre": prod["nombre"],
                "unidad": prod["unidad"],
                "cantidad": _limpiar(prod["cantidad"]) if optimo else None,
                "coef_objetivo": float(prod["coef_objetivo"]),
                "costo_reducido": _limpiar(prod["costo_reducido"]) if optimo else None,
            }
        )

    return {
        "id_caso": int(resultado["id_caso"]),
        "nombre_caso": resultado.get("nombre_caso"),
        "estado": resultado.get("estado"),
        "valor_objetivo": resultado.get("valor_objetivo"),
        "recursos_sensibilidad": pd.DataFrame(filas_recursos),
        "productos_sensibilidad": pd.DataFrame(filas_productos),
    }