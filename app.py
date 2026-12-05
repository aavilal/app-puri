"""Registro de venta diaria - App en Streamlit con Supabase.

Primera pantalla: el encargado de la planta mete los ingresos
por venta y los gastos del día, y le da Guardar para registrar
esos datos en la base de datos.

Campos por registro: fecha, venta mostrador, venta domicilio,
garrafón nuevo, otro ingreso y gastos del día.

Base de datos:
- Si en Streamlit Cloud configuras los Secrets SUPABASE_URL y
  SUPABASE_KEY, la app guarda en Supabase (Postgres). Esa es la
  base permanente y compartida: todos los que entren con el enlace
  ven y guardan en la misma tabla.
- Si no hay Secrets, usa un archivo local ingresos.db (SQLite)
  como respaldo. En Streamlit Cloud ese archivo se puede perder
  al reiniciar, así que configura Supabase.

Tabla en Supabase (ver supabase.sql):
  daily_records(fecha DATE PRIMARY KEY, venta_mostrador NUMERIC,
  gastos_dia NUMERIC)

Un registro por día: si ya existe uno para la fecha elegida,
al guardar se actualiza con los valores nuevos.
La fecha usa la hora de America/Mexico_City.
"""

import os
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

DB_PATH = os.path.join(os.path.dirname(__file__), "ingresos.db")


def hoy_mexico():
    return datetime.now(ZoneInfo("America/Mexico_City")).date()


def get_supabase_client():
    try:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_KEY"]
    except Exception:
        return None
    if not url or not key:
        return None
    try:
        from supabase import create_client
        return create_client(url, key)
    except Exception:
        return None


SUPABASE = get_supabase_client()
USE_SUPABASE = SUPABASE is not None


# ---- SQLite (respaldo local) ----
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS daily_records (
            fecha TEXT PRIMARY KEY,
            venta_mostrador REAL NOT NULL DEFAULT 0,
            venta_domicilio REAL NOT NULL DEFAULT 0,
            garrafon_nuevo REAL NOT NULL DEFAULT 0,
            otro_ingreso REAL NOT NULL DEFAULT 0,
            gastos_dia REAL NOT NULL DEFAULT 0
        )
        """
    )
    return conn


def save_record_sqlite(fecha, venta_mostrador, venta_domicilio,
                       garrafon_nuevo, otro_ingreso, gastos_dia):
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT INTO daily_records
            (fecha, venta_mostrador, venta_domicilio, garrafon_nuevo,
             otro_ingreso, gastos_dia)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(fecha) DO UPDATE SET
                venta_mostrador = excluded.venta_mostrador,
                venta_domicilio = excluded.venta_domicilio,
                garrafon_nuevo = excluded.garrafon_nuevo,
                otro_ingreso = excluded.otro_ingreso,
                gastos_dia = excluded.gastos_dia
            """,
            (str(fecha), float(venta_mostrador), float(venta_domicilio),
             float(garrafon_nuevo), float(otro_ingreso),
             float(gastos_dia)),
        )
        conn.commit()
    finally:
        conn.close()


def load_records_sqlite():
    conn = get_conn()
    try:
        df = pd.read_sql_query(
            "SELECT * FROM daily_records ORDER BY fecha DESC", conn
        )
    finally:
        conn.close()
    return df


def delete_record_sqlite(fecha):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM daily_records WHERE fecha = ?", (str(fecha),))
        conn.commit()
    finally:
        conn.close()


# ---- Supabase ----
def save_record_supabase(fecha, venta_mostrador, venta_domicilio,
                         garrafon_nuevo, otro_ingreso, gastos_dia):
    SUPABASE.table("daily_records").upsert({
        "fecha": str(fecha),
        "venta_mostrador": float(venta_mostrador),
        "venta_domicilio": float(venta_domicilio),
        "garrafon_nuevo": float(garrafon_nuevo),
        "otro_ingreso": float(otro_ingreso),
        "gastos_dia": float(gastos_dia),
    }).execute()


def load_records_supabase():
    res = SUPABASE.table("daily_records").select("*").order(
        "fecha", desc=True).execute()
    return pd.DataFrame(res.data or [])


def delete_record_supabase(fecha):
    SUPABASE.table("daily_records").delete().eq(
        "fecha", str(fecha)).execute()


# ---- Funciones comunes ----
def save_record(fecha, venta_mostrador, venta_domicilio,
                garrafon_nuevo, otro_ingreso, gastos_dia):
    if USE_SUPABASE:
        save_record_supabase(fecha, venta_mostrador, venta_domicilio,
                             garrafon_nuevo, otro_ingreso, gastos_dia)
    else:
        save_record_sqlite(fecha, venta_mostrador, venta_domicilio,
                           garrafon_nuevo, otro_ingreso, gastos_dia)


def load_records():
    df = load_records_supabase() if USE_SUPABASE else load_records_sqlite()
    if not df.empty:
        df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
        for col in ("venta_domicilio", "garrafon_nuevo", "otro_ingreso",
                    "gastos_dia"):
            if col not in df.columns:
                df[col] = 0
    return df


def delete_record(fecha):
    if USE_SUPABASE:
        delete_record_supabase(fecha)
    else:
        delete_record_sqlite(fecha)


def parse_monto(texto):
    """Convierte el texto de un monto a float. Vacío = 0.0.
    Devuelve None si el texto no es un número válido."""
    if texto is None:
        return 0.0
    limpio = str(texto).strip().replace("$", "").replace(" ", "")
    if limpio == "":
        return 0.0
    if "," in limpio and "." not in limpio:
        limpio = limpio.replace(",", ".")
    else:
        limpio = limpio.replace(",", "")
    try:
        valor = float(limpio)
    except ValueError:
        return None
    if valor < 0:
        return None
    return valor


def main():
    st.set_page_config(
        page_title="Registro de venta diaria",
        page_icon="💧",
        layout="centered",
    )
    st.title("Registro de venta diaria")
    # Texto de captura 50% más grande que el normal (16px -> 24px):
    # etiquetas y texto dentro de los campos de fecha y montos.
    st.markdown(
        "<style>"
        "div[data-testid='stWidgetLabel'] p, "
        "div[data-testid='stWidgetLabel'] label, "
        "div[data-testid='stWidgetLabel'] { "
        "font-size: 24px !important; line-height: 1.3 !important; }"
        "input, div[data-testid='stTextInput'] input, "
        "div[data-testid='stDateInput'] input, "
        "div[data-testid='stDateInput'] div { "
        "font-size: 24px !important; }"
        "</style>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='font-size: 22px;'>"
        "Registre los montos según corresponda."
        "</p>",
        unsafe_allow_html=True,
    )

    df = load_records()
    hoy = hoy_mexico()

    # Formulario diario: fecha, ingresos por venta y gastos del día
    # Los montos son campos de texto vacíos, sin control de + / -,
    # con el ejemplo solo como sombra (placeholder).
    # Sin st.form, para que el subtotal se calcule en vivo al escribir.
    # Las etiquetas son texto propio a 24px (las etiquetas nativas de
    # Streamlit no respetaban el tamaño en los campos de texto).
    st.markdown(
        "<p style='font-size: 24px; font-weight: 600; margin: 0;'>"
        "Fecha</p>",
        unsafe_allow_html=True,
    )
    fecha = st.date_input(
        "", value=hoy, label_visibility="collapsed", key="fecha"
    )
    st.markdown(
        "<p style='font-size: 24px; font-weight: 600; margin: 0;'>"
        "Venta mostrador ($)</p>",
        unsafe_allow_html=True,
    )
    venta_texto = st.text_input(
        "", placeholder="por ejemplo 100.5",
        label_visibility="collapsed", key="venta_mostrador",
    )
    st.markdown(
        "<p style='font-size: 24px; font-weight: 600; margin: 0;'>"
        "Venta domicilio ($)</p>",
        unsafe_allow_html=True,
    )
    domicilio_texto = st.text_input(
        "", placeholder="por ejemplo 100.5",
        label_visibility="collapsed", key="venta_domicilio",
    )
    st.markdown(
        "<p style='font-size: 24px; font-weight: 600; margin: 0;'>"
        "Garrafón nuevo ($)</p>",
        unsafe_allow_html=True,
    )
    garrafon_texto = st.text_input(
        "", placeholder="por ejemplo 100.5",
        label_visibility="collapsed", key="garrafon_nuevo",
    )
    st.markdown(
        "<p style='font-size: 24px; font-weight: 600; margin: 0;'>"
        "Otro ingreso ($)</p>",
        unsafe_allow_html=True,
    )
    otro_texto = st.text_input(
        "", placeholder="por ejemplo 100.5",
        label_visibility="collapsed", key="otro_ingreso",
    )
    st.markdown(
        "<p style='font-size: 24px; font-weight: 600; margin: 0;'>"
        "Gastos del día ($)</p>",
        unsafe_allow_html=True,
    )
    gastos_texto = st.text_input(
        "", placeholder="por ejemplo 100.5",
        label_visibility="collapsed", key="gastos_dia",
    )

    venta_mostrador = parse_monto(venta_texto)
    domicilio = parse_monto(domicilio_texto)
    garrafon = parse_monto(garrafon_texto)
    otro = parse_monto(otro_texto)
    gastos_dia = parse_monto(gastos_texto)
    venta_valor = venta_mostrador if venta_mostrador is not None else 0.0
    domicilio_valor = domicilio if domicilio is not None else 0.0
    garrafon_valor = garrafon if garrafon is not None else 0.0
    otro_valor = otro if otro is not None else 0.0
    gastos_valor = gastos_dia if gastos_dia is not None else 0.0
    total_dia = (venta_valor + domicilio_valor + garrafon_valor
                 + otro_valor - gastos_valor)

    # Subtotal en tamaño mayor, al final
    st.markdown(
        "<hr>"
        "<p style='font-size: 22px; margin: 4px 0;'>"
        f"Venta mostrador: ${venta_valor:,.2f}</p>"
        "<p style='font-size: 22px; margin: 4px 0;'>"
        f"Venta domicilio: ${domicilio_valor:,.2f}</p>"
        "<p style='font-size: 22px; margin: 4px 0;'>"
        f"Garrafón nuevo: ${garrafon_valor:,.2f}</p>"
        "<p style='font-size: 22px; margin: 4px 0;'>"
        f"Otro ingreso: ${otro_valor:,.2f}</p>"
        "<p style='font-size: 22px; margin: 4px 0;'>"
        f"Gastos: ${gastos_valor:,.2f}</p>"
        "<p style='font-size: 26px; font-weight: bold; margin: 4px 0;'>"
        f"Total del día: ${total_dia:,.2f}</p>",
        unsafe_allow_html=True,
    )

    guardar = st.button("Guardar registro", type="primary")

    if guardar:
        if venta_mostrador is None:
            st.error("Revisa la venta mostrador: escribe solo el monto, por ejemplo 100.5.")
        elif domicilio is None:
            st.error("Revisa la venta domicilio: escribe solo el monto, por ejemplo 100.5.")
        elif garrafon is None:
            st.error("Revisa el garrafón nuevo: escribe solo el monto, por ejemplo 100.5.")
        elif otro is None:
            st.error("Revisa el otro ingreso: escribe solo el monto, por ejemplo 100.5.")
        elif gastos_dia is None:
            st.error("Revisa los gastos del día: escribe solo el monto, por ejemplo 100.5.")
        else:
            if not df.empty and fecha in set(df["fecha"]):
                st.info("Ya había un registro para esa fecha, se actualizó.")
            save_record(fecha, venta_mostrador, domicilio, garrafon,
                        otro, gastos_dia)
            st.success(
                f"Registro del {fecha} guardado. "
                f"Venta mostrador: ${venta_mostrador:,.2f} - "
                f"Venta domicilio: ${domicilio:,.2f} - "
                f"Garrafón nuevo: ${garrafon:,.2f} - "
                f"Otro ingreso: ${otro:,.2f} - "
                f"Gastos: ${gastos_dia:,.2f} - "
                f"Total del día: ${total_dia:,.2f}"
            )
            st.rerun()


if __name__ == "__main__":
    main()
