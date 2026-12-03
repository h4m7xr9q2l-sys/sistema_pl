from __future__ import annotations

import os
from typing import Any
import pandas as pd
import pulp
from src.datos import cargar_caso_completo, validar_datos_caso


def _construir_matriz_consumos(df_consumos: pd.DataFrame) -> dict[tuple[int, int], float]:
    """Convierte el DataFrame de consumos en un diccionario (id_producto, id_recurso) -> cantidad."""
    matriz: dict[tuple[int, int], float] = {}
    if df_consumos.empty:
        return matriz

    for _, fila in df_consumos.iterrows():
        id_prod = int(fila["id_producto"])
        id_rec = int(fila["id_recurso"])
        cant = float(fila["cantidad"]) if pd.notna(fila["cantidad"]) else 0.0
        matriz[(id_prod, id_rec)] = cant
    return matriz


def _calcular_coef_objetivo(
    id_prod: int,
    valor_unitario: float,
    sentido: str,
    matriz_consumos: dict[tuple[int, int], float],
    costo_recurso: dict[int, float],
) -> float:
    """Calcula c_j: valor unitario menos (max) o más (min) el costo de los recursos que consume."""
    costo_insumos = sum(
        cantidad * costo_recurso.get(id_rec, 0.0)
        for (id_p, id_rec), cantidad in matriz_consumos.items()
        if id_p == id_prod
    )
    return valor_unitario - costo_insumos if sentido == "max" else valor_unitario + costo_insumos


def _resolver_silencioso(problema: pulp.LpProblem) -> Any:
    """Ejecuta problema.solve() con HiGHS ocultando la salida en C del solver (fd 1 y fd 2)."""
    devnull_fd = os.open(os.devnull, os.O_WRONLY)
    old_stdout = os.dup(1)
    old_stderr = os.dup(2)
    try:
        os.dup2(devnull_fd, 1)
        os.dup2(devnull_fd, 2)
        return problema.solve(pulp.HiGHS(msg=False))
    finally:
        os.dup2(old_stdout, 1)
        os.dup2(old_stderr, 2)
        os.close(devnull_fd)
        os.close(old_stdout)
        os.close(old_stderr)


def _interpretar_estado(estado: Any, problema: pulp.LpProblem) -> str:
    """Devuelve una etiqueta limpia del estado del solver (por ejemplo, 'Optimal')."""
    if estado is None:
        return "Not Solved"
    if getattr(estado, "has_solution", False):
        status_attr = getattr(estado, "status", None)
        if status_attr is not None:
            nombre_status = getattr(status_attr, "name", None)
            if isinstance(nombre_status, str) and nombre_status:
                return nombre_status.capitalize()
        return "Optimal"
    if isinstance(estado, int) and estado in pulp.LpStatus:
        return pulp.LpStatus[estado]
    if hasattr(problema, "status") and problema.status in pulp.LpStatus:
        return pulp.LpStatus[problema.status]
    texto = str(estado)
    for linea in texto.splitlines():
        if linea.strip().lower().startswith("status:"):
            return linea.split(":", 1)[1].strip().split()[0]
    return texto


def resolver_caso(id_caso: int, msg: bool = False) -> dict[str, Any]:
    """
    Construye y resuelve el modelo de programación lineal para `id_caso`
    usando PuLP 4.x y el solver HiGHS.
    """
    datos = cargar_caso_completo(id_caso)
    validar_datos_caso(datos)

    caso = datos["caso"]
    df_productos = datos["productos"]
    df_recursos = datos["recursos"]
    matriz_consumos = _construir_matriz_consumos(datos["consumos"])

    sentido_str = str(caso["sentido"]).strip().lower()
    sentido_pulp = pulp.LpMaximize if sentido_str == "max" else pulp.LpMinimize

    problema = pulp.LpProblem(f"Caso_{id_caso}", sentido_pulp)

    costo_recurso = {
        int(rec["id_recurso"]): float(rec["costo_unitario"]) if pd.notna(rec["costo_unitario"]) else 0.0
        for _, rec in df_recursos.iterrows()
    }

    # 1. Variables de decisión x_j con límites mínimo (>= 0) y máximo (opcional)
    variables_prod: dict[int, pulp.LpVariable] = {}
    info_prod: dict[int, dict[str, Any]] = {}

    for _, prod in df_productos.iterrows():
        id_prod = int(prod["id_producto"])
        nombre_var = f"x_{id_prod}"
        low_bound = max(0.0, float(prod["minimo"])) if pd.notna(prod["minimo"]) else 0.0
        up_bound = float(prod["maximo"]) if pd.notna(prod["maximo"]) else None

        var = problema.add_variable(
            nombre_var,
            lowBound=low_bound,
            upBound=up_bound,
            cat="Continuous",
        )
        variables_prod[id_prod] = var
        info_prod[id_prod] = {
            "id_producto": id_prod,
            "nombre": str(prod["nombre"]),
            "unidad": str(prod["unidad"]),
            "coef_objetivo": _calcular_coef_objetivo(
                id_prod, float(prod["valor_unitario"]), sentido_str, matriz_consumos, costo_recurso
            ),
            "minimo": low_bound,
            "maximo": up_bound,
        }

    # 2. Función objetivo: Z = sum(c_j * x_j)
    problema += (
        pulp.lpSum(
            info_prod[id_prod]["coef_objetivo"] * variables_prod[id_prod]
            for id_prod in variables_prod
        ),
        "Funcion_Objetivo",
    )

    # 3. Restricciones de recursos: sum(a_ij * x_j) (<=, >=, =) b_i
    restricciones_rec: dict[int, Any] = {}
    info_rec: dict[int, dict[str, Any]] = {}

    for _, rec in df_recursos.iterrows():
        id_rec = int(rec["id_recurso"])
        disponibilidad = float(rec["disponibilidad"])
        tipo = str(rec["tipo_restriccion"]).strip()

        expresion = pulp.lpSum(
            matriz_consumos.get((id_prod, id_rec), 0.0) * variables_prod[id_prod]
            for id_prod in variables_prod
        )

        nombre_rest = f"Rec_{id_rec}"
        if tipo == "<=":
            restriccion = (expresion <= disponibilidad, nombre_rest)
        elif tipo == ">=":
            restriccion = (expresion >= disponibilidad, nombre_rest)
        elif tipo == "=":
            restriccion = (expresion == disponibilidad, nombre_rest)
        else:
            raise ValueError(f"Tipo de restricción no soportado: {tipo}")

        problema += restriccion

        if hasattr(problema, "get_constraint_by_name"):
            restricciones_rec[id_rec] = problema.get_constraint_by_name(nombre_rest)
        else:
            cons = problema.constraints()
            restricciones_rec[id_rec] = cons.get(nombre_rest) if isinstance(cons, dict) else None

        info_rec[id_rec] = {
            "id_recurso": id_rec,
            "nombre": str(rec["nombre"]),
            "unidad": str(rec["unidad"]),
            "disponibilidad": disponibilidad,
            "tipo_restriccion": tipo,
            "costo_unitario": float(rec["costo_unitario"]),
        }

    # 4. Resolver
    estado_raw = problema.solve(pulp.HiGHS(msg=True)) if msg else _resolver_silencioso(problema)
    estado_texto = _interpretar_estado(estado_raw, problema)

    resultados_productos: list[dict[str, Any]] = []
    for id_prod, var in variables_prod.items():
        val_x = var.varValue
        resultados_productos.append(
            {
                **info_prod[id_prod],
                "cantidad": float(val_x) if val_x is not None else None,
                "costo_reducido": (float(var.dj) if abs(float(var.dj)) > 1e-9 else 0.0) if var.dj is not None else None,
            }
        )

    resultados_recursos: list[dict[str, Any]] = []
    for id_rec, rest in restricciones_rec.items():
        disp = info_rec[id_rec]["disponibilidad"]
        uso = None
        holgura_raw = None
        precio_sombra = None

        if rest is not None:
            slack_val = (
                rest.value()
                if callable(getattr(rest, "value", None))
                else getattr(rest, "slack", None)
            )
            if slack_val is not None:
                holgura_raw = float(slack_val)
                uso = float(slack_val + disp)
            pi_val = getattr(rest, "pi", None)
            if callable(pi_val):
                pi_val = pi_val()
            if pi_val is not None:
                precio_sombra = float(pi_val)

        resultados_recursos.append(
            {
                **info_rec[id_rec],
                "uso": uso,
                "holgura_raw": holgura_raw,
                "precio_sombra": precio_sombra,
            }
        )

    valor_z = pulp.value(problema.objective)

    return {
        "id_caso": id_caso,
        "nombre_caso": str(caso["nombre"]),
        "sentido": sentido_str,
        "estado": estado_texto,
        "valor_objetivo": float(valor_z) if valor_z is not None else None,
        "productos": pd.DataFrame(resultados_productos),
        "recursos": pd.DataFrame(resultados_recursos),
        "problema": problema,
    }