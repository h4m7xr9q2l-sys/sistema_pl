from __future__ import annotations

from typing import Any
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.datos import (
    actualizar_caso,
    cargar_caso_completo,
    crear_caso,
    eliminar_caso,
    guardar_consumos,
    guardar_productos,
    guardar_recursos,
    listar_casos,
)
from src.modelo import resolver_caso
from src.sensibilidad import analizar_sensibilidad
from src.escenarios import comparar_escenarios, guardar_escenario, listar_escenarios


st.set_page_config(page_title="Planificación óptima", layout="wide")


def _numeros_a_float(df: pd.DataFrame, columnas: list[str]) -> pd.DataFrame:
    """Convierte columnas numéricas (que PostgreSQL entrega como Decimal) a float."""
    df = df.copy()
    for col in columnas:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _formato_numeros(columnas: list[str]) -> dict[str, Any]:
    """Configura las columnas indicadas para mostrarse con dos decimales."""
    return {col: st.column_config.NumberColumn(col, format="%.2f") for col in columnas}


def _mostrar_datos_caso(datos: dict[str, Any]) -> None:
    """Muestra los productos, recursos y la matriz de consumos del caso."""
    df_prod = _numeros_a_float(datos["productos"], ["valor_unitario", "minimo", "maximo"])
    df_rec = _numeros_a_float(datos["recursos"], ["disponibilidad", "costo_unitario"])
    df_cons = _numeros_a_float(datos["consumos"], ["cantidad"])

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Productos**")
        df_prod["maximo"] = df_prod["maximo"].apply(lambda v: "Sin límite" if pd.isna(v) else f"{v:,.2f}")
        tabla = df_prod[["nombre", "unidad", "valor_unitario", "minimo", "maximo"]].rename(
            columns={
                "nombre": "Producto",
                "unidad": "Unidad",
                "valor_unitario": "Valor unitario",
                "minimo": "Mínimo",
                "maximo": "Máximo",
            }
        )
        st.dataframe(
            tabla,
            hide_index=True,
            use_container_width=True,
            column_config=_formato_numeros(["Valor unitario", "Mínimo"]),
        )
    with col2:
        st.markdown("**Recursos**")
        tabla = df_rec[["nombre", "unidad", "disponibilidad", "tipo_restriccion", "costo_unitario"]].rename(
            columns={
                "nombre": "Recurso",
                "unidad": "Unidad",
                "disponibilidad": "Disponibilidad",
                "tipo_restriccion": "Tipo",
                "costo_unitario": "Costo unitario",
            }
        )
        st.dataframe(
            tabla,
            hide_index=True,
            use_container_width=True,
            column_config=_formato_numeros(["Disponibilidad", "Costo unitario"]),
        )

    st.markdown("**Consumo de recursos por unidad de producto**")
    if df_cons.empty:
        st.info("El caso no tiene consumos registrados.")
        return
    nombres_prod = dict(zip(df_prod["id_producto"], df_prod["nombre"]))
    nombres_rec = dict(zip(df_rec["id_recurso"], df_rec["nombre"]))
    df_cons["Producto"] = df_cons["id_producto"].map(nombres_prod)
    df_cons["Recurso"] = df_cons["id_recurso"].map(nombres_rec)
    matriz = df_cons.pivot_table(
        index="Producto", columns="Recurso", values="cantidad", aggfunc="sum", fill_value=0
    )
    matriz = matriz.reindex(index=list(nombres_prod.values()), columns=list(nombres_rec.values()), fill_value=0)
    st.dataframe(matriz, use_container_width=True, column_config=_formato_numeros(list(matriz.columns)))


def _grafico_produccion(df_prod: pd.DataFrame) -> go.Figure:
    """Gráfico de barras con la cantidad óptima de cada producto."""
    fig = go.Figure(go.Bar(x=df_prod["nombre"], y=df_prod["cantidad"], text=df_prod["cantidad"].round(2)))
    fig.update_traces(textposition="outside")
    fig.update_layout(
        title="Plan de producción óptimo",
        xaxis_title="Producto",
        yaxis_title="Cantidad",
        height=380,
        margin=dict(t=60, b=40),
    )
    return fig


def _grafico_recursos(df_rec: pd.DataFrame) -> go.Figure:
    """Gráfico de barras que compara el uso de cada recurso con su disponibilidad."""
    fig = go.Figure()
    fig.add_trace(go.Bar(name="Disponibilidad", x=df_rec["nombre"], y=df_rec["disponibilidad"]))
    fig.add_trace(go.Bar(name="Uso", x=df_rec["nombre"], y=df_rec["uso"]))
    fig.update_layout(
        title="Uso de recursos",
        barmode="group",
        xaxis_title="Recurso",
        yaxis_title="Cantidad",
        height=380,
        margin=dict(t=60, b=40),
    )
    return fig


def _mostrar_resultado(sens: dict[str, Any], sentido: str) -> None:
    """Muestra el resultado de la optimización, sus gráficos y su interpretación."""
    estado = str(sens.get("estado", ""))
    if "optimal" not in estado.lower():
        st.error(
            f"El modelo no tiene solución óptima (estado: {estado}). "
            "Revise que los recursos alcancen para cumplir los mínimos de producción."
        )
        return

    df_prod = sens["productos_sensibilidad"]
    df_rec = sens["recursos_sensibilidad"]
    etiqueta_z = "Utilidad máxima" if sentido == "max" else "Costo mínimo"

    col1, col2, col3 = st.columns(3)
    col1.metric(etiqueta_z, f"{sens['valor_objetivo']:,.2f}")
    col2.metric("Estado", "Óptimo")
    col3.metric("Recursos agotados", int((df_rec["estado_restriccion"] == "activa").sum()))

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(_grafico_produccion(df_prod), use_container_width=True)
        tabla = df_prod[["nombre", "cantidad", "coef_objetivo", "costo_reducido"]].rename(
            columns={
                "nombre": "Producto",
                "cantidad": "Cantidad",
                "coef_objetivo": "Coef. Z",
                "costo_reducido": "Costo reducido",
            }
        )
        st.dataframe(
            tabla,
            hide_index=True,
            use_container_width=True,
            column_config=_formato_numeros(["Cantidad", "Coef. Z", "Costo reducido"]),
        )
    with col2:
        st.plotly_chart(_grafico_recursos(df_rec), use_container_width=True)
        tabla = df_rec[["nombre", "disponibilidad", "uso", "holgura", "estado_restriccion", "precio_sombra"]].rename(
            columns={
                "nombre": "Recurso",
                "disponibilidad": "Disponibilidad",
                "uso": "Uso",
                "holgura": "Holgura",
                "estado_restriccion": "Estado",
                "precio_sombra": "Precio sombra",
            }
        )
        st.dataframe(
            tabla,
            hide_index=True,
            use_container_width=True,
            column_config=_formato_numeros(["Disponibilidad", "Uso", "Holgura", "Precio sombra"]),
        )

    st.markdown("**Interpretación**")
    lineas = []
    for _, rec in df_rec.iterrows():
        ps = rec["precio_sombra"] or 0.0
        if rec["estado_restriccion"] == "activa" and abs(ps) > 1e-9:
            lineas.append(
                f"- **{rec['nombre']}** se agota. Una unidad adicional ({rec['unidad']}) "
                f"cambiaría el valor objetivo en **{ps:+,.2f}**."
            )
        elif rec["estado_restriccion"] == "holgura":
            lineas.append(
                f"- **{rec['nombre']}** no se agota: sobran {rec['holgura']:,.2f} ({rec['unidad']}). "
                "Aumentar su disponibilidad no mejora el resultado."
            )
    st.markdown("\n".join(lineas) if lineas else "Sin observaciones.")


def pantalla_optimizar(id_caso: int, sentido: str) -> None:
    """Pantalla para ver los datos del caso, optimizar y guardar el escenario."""
    st.subheader("Datos del caso")
    _mostrar_datos_caso(cargar_caso_completo(id_caso))

    st.divider()
    if st.button("Optimizar", type="primary"):
        try:
            st.session_state["sensibilidad"] = analizar_sensibilidad(resolver_caso(id_caso))
        except ValueError as error:
            st.error(str(error))
            return

    sens = st.session_state.get("sensibilidad")
    if not sens or int(sens["id_caso"]) != id_caso:
        st.info("Presione **Optimizar** para resolver el modelo.")
        return

    st.subheader("Resultado")
    _mostrar_resultado(sens, sentido)

    st.divider()
    with st.form("guardar_escenario"):
        nombre = st.text_input("Nombre del escenario", placeholder="Por ejemplo: Base, Tela a 24 Bs")
        if st.form_submit_button("Guardar escenario"):
            if not nombre.strip():
                st.warning("Escriba un nombre para el escenario.")
            else:
                id_esc = guardar_escenario(sens, nombre.strip())
                st.success(f"Escenario guardado con id {id_esc}.")


def pantalla_escenarios(id_caso: int) -> None:
    """Pantalla para ver los escenarios guardados y comparar dos de ellos."""
    df_esc = _numeros_a_float(listar_escenarios(id_caso), ["valor_objetivo"])
    if df_esc.empty:
        st.info("Este caso todavía no tiene escenarios guardados.")
        return

    st.subheader("Escenarios guardados")
    tabla = df_esc.rename(
        columns={
            "id_escenario": "Id",
            "nombre": "Nombre",
            "fecha": "Fecha",
            "estado": "Estado",
            "valor_objetivo": "Valor Z",
        }
    )
    st.dataframe(
        tabla,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Valor Z": st.column_config.NumberColumn("Valor Z", format="%.2f"),
            "Fecha": st.column_config.DatetimeColumn("Fecha", format="DD/MM/YYYY HH:mm"),
        },
    )

    if len(df_esc) < 2:
        st.info("Guarde al menos dos escenarios para poder compararlos.")
        return

    st.subheader("Comparar escenarios")
    etiquetas = {f"#{fila.id_escenario} {fila.nombre}": int(fila.id_escenario) for fila in df_esc.itertuples()}
    lista = list(etiquetas)
    col1, col2 = st.columns(2)
    sel_a = col1.selectbox("Escenario A", lista, index=len(lista) - 1)
    sel_b = col2.selectbox("Escenario B", lista, index=0)
    if sel_a == sel_b:
        st.warning("Elija dos escenarios distintos.")
        return

    comp = comparar_escenarios(etiquetas[sel_a], etiquetas[sel_b])
    col1, col2, col3 = st.columns(3)
    col1.metric("Valor Z en A", f"{comp['valor_objetivo_a']:,.2f}")
    col2.metric(
        "Valor Z en B",
        f"{comp['valor_objetivo_b']:,.2f}",
        delta=f"{comp['dif_valor_objetivo']:,.2f}",
    )
    col3.metric("Variación", f"{comp['dif_valor_objetivo'] / comp['valor_objetivo_a']:.1%}" if comp["valor_objetivo_a"] else "N/A")

    st.markdown("**Productos**")
    tabla = comp["productos"][
        ["nombre", "coef_objetivo_a", "coef_objetivo_b", "cantidad_a", "cantidad_b", "dif_cantidad"]
    ].rename(
        columns={
            "nombre": "Producto",
            "coef_objetivo_a": "Coef. A",
            "coef_objetivo_b": "Coef. B",
            "cantidad_a": "Cantidad A",
            "cantidad_b": "Cantidad B",
            "dif_cantidad": "Diferencia",
        }
    )
    st.dataframe(
        tabla,
        hide_index=True,
        use_container_width=True,
        column_config=_formato_numeros(["Coef. A", "Coef. B", "Cantidad A", "Cantidad B", "Diferencia"]),
    )

    st.markdown("**Recursos**")
    tabla = comp["recursos"][
        ["nombre", "uso_a", "uso_b", "precio_sombra_a", "precio_sombra_b"]
    ].rename(
        columns={
            "nombre": "Recurso",
            "uso_a": "Uso A",
            "uso_b": "Uso B",
            "precio_sombra_a": "Precio sombra A",
            "precio_sombra_b": "Precio sombra B",
        }
    )
    st.dataframe(
        tabla,
        hide_index=True,
        use_container_width=True,
        column_config=_formato_numeros(["Uso A", "Uso B", "Precio sombra A", "Precio sombra B"]),
    )


def _refrescar(*claves: str) -> None:
    """Borra el estado de los editores indicados y del último resultado, y recarga la página."""
    for clave in (*claves, "sensibilidad"):
        st.session_state.pop(clave, None)
    st.rerun()


def _mostrar_error(error: Exception) -> None:
    """Muestra un error de validación o de la base de datos en lenguaje claro."""
    texto = str(error).splitlines()[0]
    if "duplicate key" in texto or "llave duplicada" in texto:
        texto = "Ya existe un registro con ese nombre en este caso."
    elif "violates check constraint" in texto or "viola la restricción" in texto:
        texto = "Algún valor no es válido (por ejemplo, un número negativo o un máximo menor que el mínimo)."
    st.error(f"No se guardaron los cambios. {texto}")


def pantalla_datos(id_caso: int | None, df_casos: pd.DataFrame) -> None:
    """Pantalla para registrar casos y editar sus productos, recursos y consumos."""
    with st.expander("Registrar un caso nuevo", expanded=id_caso is None):
        with st.form("nuevo_caso", clear_on_submit=True):
            nombre = st.text_input("Nombre del caso")
            descripcion = st.text_area("Descripción")
            sentido = st.radio("Objetivo", ["max", "min"], horizontal=True,
                               format_func=lambda s: "Maximizar" if s == "max" else "Minimizar")
            if st.form_submit_button("Crear caso"):
                try:
                    crear_caso(nombre, descripcion, sentido)
                    st.session_state["caso_pendiente"] = nombre.strip()
                    _refrescar()
                except Exception as error:
                    _mostrar_error(error)

    if id_caso is None:
        return

    caso = df_casos[df_casos["id_caso"] == id_caso].iloc[0]
    datos = cargar_caso_completo(id_caso)

    with st.expander("Datos generales del caso"):
        with st.form(f"editar_caso_{id_caso}"):
            nombre = st.text_input("Nombre del caso", value=caso["nombre"])
            descripcion = st.text_area("Descripción", value=caso["descripcion"] if pd.notna(caso["descripcion"]) else "")
            sentido = st.radio("Objetivo", ["max", "min"], horizontal=True,
                               index=0 if caso["sentido"] == "max" else 1,
                               format_func=lambda s: "Maximizar" if s == "max" else "Minimizar")
            if st.form_submit_button("Guardar datos generales"):
                try:
                    actualizar_caso(id_caso, nombre, descripcion, sentido)
                    st.session_state["caso_pendiente"] = nombre.strip()
                    _refrescar()
                except Exception as error:
                    _mostrar_error(error)
        confirmar = st.checkbox("Confirmo que deseo eliminar este caso con todos sus datos y escenarios")
        if st.button("Eliminar caso", disabled=not confirmar):
            eliminar_caso(id_caso)
            _refrescar()

    st.subheader("Productos")
    st.caption("Agregue filas con el botón + al pie de la tabla. Para eliminar, seleccione la fila y use el ícono de la papelera.")
    df_prod = _numeros_a_float(datos["productos"], ["valor_unitario", "minimo", "maximo"])
    clave_prod = f"editor_prod_{id_caso}"
    editado_prod = st.data_editor(
        df_prod[["id_producto", "nombre", "unidad", "valor_unitario", "minimo", "maximo"]],
        key=clave_prod,
        num_rows="dynamic",
        hide_index=True,
        use_container_width=True,
        column_order=["nombre", "unidad", "valor_unitario", "minimo", "maximo"],
        column_config={
            "nombre": st.column_config.TextColumn("Producto", required=True),
            "unidad": st.column_config.TextColumn("Unidad", default="unidad"),
            "valor_unitario": st.column_config.NumberColumn(
                "Valor unitario", help="Precio de venta (maximizar) o costo (minimizar)", default=0.0, format="%.2f"),
            "minimo": st.column_config.NumberColumn("Mínimo", min_value=0.0, default=0.0, format="%.2f"),
            "maximo": st.column_config.NumberColumn("Máximo", min_value=0.0, help="Vacío = sin límite", format="%.2f"),
        },
    )
    if st.button("Guardar productos"):
        try:
            guardar_productos(id_caso, editado_prod)
            _refrescar(clave_prod, f"editor_cons_{id_caso}")
        except Exception as error:
            _mostrar_error(error)

    st.subheader("Recursos")
    df_rec = _numeros_a_float(datos["recursos"], ["disponibilidad", "costo_unitario"])
    clave_rec = f"editor_rec_{id_caso}"
    editado_rec = st.data_editor(
        df_rec[["id_recurso", "nombre", "unidad", "disponibilidad", "tipo_restriccion", "costo_unitario"]],
        key=clave_rec,
        num_rows="dynamic",
        hide_index=True,
        use_container_width=True,
        column_order=["nombre", "unidad", "disponibilidad", "tipo_restriccion", "costo_unitario"],
        column_config={
            "nombre": st.column_config.TextColumn("Recurso", required=True),
            "unidad": st.column_config.TextColumn("Unidad", required=True),
            "disponibilidad": st.column_config.NumberColumn("Disponibilidad", min_value=0.0, required=True, format="%.2f"),
            "tipo_restriccion": st.column_config.SelectboxColumn("Tipo", options=["<=", ">=", "="], default="<=", required=True),
            "costo_unitario": st.column_config.NumberColumn(
                "Costo unitario", min_value=0.0, default=0.0, help="0 si es un costo fijo", format="%.2f"),
        },
    )
    if st.button("Guardar recursos"):
        try:
            guardar_recursos(id_caso, editado_rec)
            _refrescar(clave_rec, f"editor_cons_{id_caso}")
        except Exception as error:
            _mostrar_error(error)

    st.subheader("Consumo de recursos por unidad de producto")
    if df_prod.empty or df_rec.empty:
        st.info("Registre y guarde primero al menos un producto y un recurso.")
        return
    st.caption("Escriba cuánto de cada recurso consume una unidad de cada producto. Deje 0 si no lo consume.")
    df_cons = _numeros_a_float(datos["consumos"], ["cantidad"])
    ids_prod = [int(v) for v in df_prod["id_producto"]]
    ids_rec = [int(v) for v in df_rec["id_recurso"]]
    matriz = pd.DataFrame(0.0, index=ids_prod, columns=ids_rec)
    for _, fila in df_cons.iterrows():
        if int(fila["id_producto"]) in matriz.index and int(fila["id_recurso"]) in matriz.columns:
            matriz.loc[int(fila["id_producto"]), int(fila["id_recurso"])] = float(fila["cantidad"])
    nombres_prod = dict(zip(df_prod["id_producto"].astype(int), df_prod["nombre"]))
    nombres_rec = dict(zip(df_rec["id_recurso"].astype(int), df_rec["nombre"]))
    vista = matriz.rename(index=nombres_prod, columns=nombres_rec)
    clave_cons = f"editor_cons_{id_caso}"
    editado_cons = st.data_editor(
        vista,
        key=clave_cons,
        use_container_width=True,
        column_config={nombre: st.column_config.NumberColumn(nombre, min_value=0.0, format="%.4f")
                       for nombre in vista.columns},
    )
    if st.button("Guardar consumos"):
        try:
            editado = editado_cons.copy()
            editado.index = ids_prod
            editado.columns = ids_rec
            guardar_consumos(id_caso, editado)
            _refrescar(clave_cons)
        except Exception as error:
            _mostrar_error(error)


def main() -> None:
    """Punto de entrada de la aplicación."""
    st.title("Sistema de planificación óptima de la producción")
    st.caption("Programación lineal aplicada a pequeñas y medianas empresas")

    df_casos = listar_casos()
    if df_casos.empty:
        st.info("No hay casos registrados. Cree el primero en esta pantalla.")
        pantalla_datos(None, df_casos)
        st.stop()

    casos = {fila.nombre: fila for fila in df_casos.itertuples()}
    pendiente = st.session_state.pop("caso_pendiente", None)
    if pendiente in casos:
        st.session_state["caso_sel"] = pendiente
    elif st.session_state.get("caso_sel") not in casos:
        st.session_state.pop("caso_sel", None)

    with st.sidebar:
        st.header("Caso de estudio")
        nombre_caso = st.selectbox("Seleccione un caso", list(casos), key="caso_sel")
        caso = casos[nombre_caso]
        st.write(caso.descripcion if pd.notna(caso.descripcion) else "")
        st.write(f"Objetivo: **{'maximizar' if caso.sentido == 'max' else 'minimizar'}**")

    tab_opt, tab_esc, tab_dat = st.tabs(["Optimizar", "Escenarios", "Datos"])
    with tab_opt:
        pantalla_optimizar(int(caso.id_caso), str(caso.sentido))
    with tab_esc:
        pantalla_escenarios(int(caso.id_caso))
    with tab_dat:
        pantalla_datos(int(caso.id_caso), df_casos)


main()