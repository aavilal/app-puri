"""Ingresos por venta de garrafones - App en Streamlit.

Para compartirla con varias personas:
1. Sube app.py y requirements.txt a un repositorio de GitHub.
2. En https://share.streamlit.io crea una app nueva con ese repo.
3. Comparte el enlace. Todas las personas con el enlace ven y
   guardan en la misma base de datos (ingresos.db) del servidor.

Un registro por día: si ya existe un registro para la fecha elegida,
al guardar se actualiza con los valores nuevos.
"""

import os
import sqlite3
from datetime import date

import pandas as pd
import streamlit as st

DB_PATH = os.path.join(os.path.dirname(__file__), "ingresos.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS daily_records (
            fecha TEXT PRIMARY KEY,
            rellenados_cantidad INTEGER NOT NULL DEFAULT 0,
            rellenados_ingreso REAL NOT NULL DEFAULT 0,
            nuevos_cantidad INTEGER NOT NULL DEFAULT 0,
            nuevos_ingreso REAL NOT NULL DEFAULT 0,
            notas TEXT NOT NULL DEFAULT ''
        )
        """
    )
    return conn


def save_record(fecha, rellenados_cantidad, rellenados_ingreso,
                nuevos_cantidad, nuevos_ingreso, notas):
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT INTO daily_records
                (fecha, rellenados_cantidad, rellenados_ingreso,
                 nuevos_cantidad, nuevos_ingreso, notas)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(fecha) DO UPDATE SET
                rellenados_cantidad = excluded.rellenados_cantidad,
                rellenados_ingreso = excluded.rellenados_ingreso,
                nuevos_cantidad = excluded.nuevos_cantidad,
                nuevos_ingreso = excluded.nuevos_ingreso,
                notas = excluded.notas
            """,
            (str(fecha), int(rellenados_cantidad), float(rellenados_ingreso),
             int(nuevos_cantidad), float(nuevos_ingreso), notas or ""),
        )
        conn.commit()
    finally:
        conn.close()


def load_records():
    conn = get_conn()
    try:
        df = pd.read_sql_query(
            "SELECT * FROM daily_records ORDER BY fecha DESC", conn
        )
    finally:
        conn.close()
    if not df.empty:
        df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
        df["total"] = df["rellenados_ingreso"] + df["nuevos_ingreso"]
    return df


def delete_record(fecha):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM daily_records WHERE fecha = ?", (str(fecha),))
        conn.commit()
    finally:
        conn.close()


def main():
    st.set_page_config(
        page_title="Ingresos por venta de garrafones",
        page_icon="💧",
        layout="centered",
    )
    st.title("💧 Ingresos por venta de garrafones")
    st.write(
        "Registra cada día lo que vendiste. Un registro por día: "
        "si ya hay uno para esa fecha, al guardar se actualiza."
    )

    df = load_records()

    # Resumen del mes actual
    hoy = date.today()
    st.subheader(f"Resumen de {hoy.strftime('%B %Y')}")
    if not df.empty:
        mes = df[
            (pd.to_datetime(df["fecha"]).dt.year == hoy.year)
            & (pd.to_datetime(df["fecha"]).dt.month == hoy.month)
        ]
    else:
        mes = df

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Ingreso total del mes", f"${mes['total'].sum():,.2f}" if not mes.empty else "$0.00")
    col2.metric("Garrafones rellenados", int(mes["rellenados_cantidad"].sum()) if not mes.empty else 0)
    col3.metric("Garrafones nuevos", int(mes["nuevos_cantidad"].sum()) if not mes.empty else 0)
    col4.metric("Días registrados", len(mes))

    # Formulario diario
    st.subheader("Registrar día")
    with st.form("registro_diario"):
        fecha = st.date_input("Fecha", value=hoy)
        rellenados_cantidad = st.number_input(
            "Cantidad de garrafones rellenados", min_value=0, step=1, value=0
        )
        rellenados_ingreso = st.number_input(
            "Ingreso por garrafones rellenados ($)", min_value=0.0, step=1.0, value=0.0
        )
        nuevos_cantidad = st.number_input(
            "Cantidad de garrafones nuevos vendidos", min_value=0, step=1, value=0
        )
        nuevos_ingreso = st.number_input(
            "Ingreso por garrafones nuevos ($)", min_value=0.0, step=1.0, value=0.0
        )
        notas = st.text_area("Notas (opcional)", placeholder="Cliente, zona, etc.")
        total_dia = float(rellenados_ingreso) + float(nuevos_ingreso)
        st.write(f"**Total del día: ${total_dia:,.2f}**")
        guardar = st.form_submit_button("Guardar registro")

    if guardar:
        if not df.empty and fecha in set(df["fecha"]):
            st.info("Ya había un registro para esa fecha, se actualizó.")
        save_record(
            fecha, rellenados_cantidad, rellenados_ingreso,
            nuevos_cantidad, nuevos_ingreso, notas,
        )
        st.success(f"Registro del {fecha} guardado. Total: ${total_dia:,.2f}")
        st.rerun()

    # Gráfica últimos días
    st.subheader("Últimos días")
    df = load_records()
    if df.empty:
        st.info("Aún no hay registros. Guarda el primero arriba.")
    else:
        ultimos = df.sort_values("fecha").tail(14).copy()
        ultimos["fecha"] = pd.to_datetime(ultimos["fecha"])
        st.bar_chart(ultimos.set_index("fecha")["total"])
        st.dataframe(
            ultimos.sort_values("fecha", ascending=False),
            use_container_width=True,
            hide_index=True,
        )
        st.download_button(
            "Descargar historial en CSV",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name="ingresos_garrafones.csv",
            mime="text/csv",
        )

        # Eliminar un registro
        st.subheader("Eliminar un registro")
        fecha_borrar = st.selectbox(
            "Elige la fecha a eliminar",
            options=sorted(df["fecha"].tolist(), reverse=True),
        )
        if st.button("Eliminar registro", type="secondary"):
            delete_record(fecha_borrar)
            st.success(f"Registro del {fecha_borrar} eliminado.")
            st.rerun()


if __name__ == "__main__":
    main()
