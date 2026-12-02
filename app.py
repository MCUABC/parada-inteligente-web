import base64
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import requests
import streamlit as st

# ==========================================================
# CONFIGURACIÓN DE PÁGINA Y FEEDS
# ==========================================================
st.set_page_config(
    page_title="Parada Inteligente",
    page_icon="🚌",
    layout="centered",
)

FEED_PARADA = "parada.parada-actual"
FEED_HORA = "parada.hora-deteccion"
FEED_IMAGEN = "parada.imagen-camion"

# Estilos para simular la apariencia móvil de tu app
st.markdown(
    """
    <style>
    .stApp {
        background-color: #141921;
        color: #FFFFFF;
    }
    .block-container {
        max-width: 440px;
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }
    .titulo-app {
        text-align: center;
        color: #33D98C;
        font-size: 26px;
        font-weight: 800;
        margin-bottom: 2px;
        letter-spacing: 0.5px;
    }
    .estado-sync {
        text-align: center;
        color: #B3BFCE;
        font-size: 13px;
        margin-bottom: 18px;
    }
    .tarjeta {
        background-color: #242B38;
        border-radius: 14px;
        padding: 16px;
        margin-bottom: 14px;
    }
    .etiqueta-sec {
        color: #99B3CC;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.6px;
        margin-bottom: 8px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .ruta-diagrama {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 10px 10px 4px 10px;
    }
    .nodo {
        width: 42px;
        height: 42px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 800;
        font-size: 18px;
        color: #FFFFFF;
        flex-shrink: 0;
    }
    .linea-ruta {
        flex-grow: 1;
        height: 6px;
        margin: 0 8px;
        border-radius: 3px;
    }
    .ruta-nombres {
        display: flex;
        justify-content: space-between;
        padding: 4px 6px 0 6px;
        font-size: 13px;
        font-weight: 700;
    }
    .hora-grande {
        color: #F2C233;
        font-size: 32px;
        font-weight: 800;
        margin-top: 4px;
    }
    .placeholder-cam {
        background-color: #0F141A;
        border-radius: 10px;
        padding: 48px 16px;
        text-align: center;
        color: #808FA3;
        font-size: 14px;
    }
    div.stButton > button {
        width: 100%;
        background-color: #1F9E66;
        color: white;
        font-weight: 700;
        border: none;
        border-radius: 10px;
        height: 46px;
    }
    div.stButton > button:hover {
        background-color: #27B878;
        color: white;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _hora_local():
    try:
        return datetime.now(ZoneInfo("America/Tijuana")).strftime("%H:%M:%S")
    except Exception:
        return datetime.now(timezone(timedelta(hours=-8))).strftime("%H:%M:%S")


def _leer_ultimo_dato(username, api_key, feed_key):
    url = f"https://io.adafruit.com/api/v2/{username}/feeds/{feed_key}/data/last"
    resp = requests.get(url, headers={"X-AIO-Key": api_key}, timeout=8)
    if resp.status_code == 200:
        return resp.json()
    return None


@st.cache_data(ttl=8, show_spinner=False)
def obtener_datos_adafruit(username, api_key):
    resultado = {
        "parada": None,
        "hora": None,
        "img_bytes": None,
        "error": None,
        "sync": _hora_local(),
    }

    try:
        d_parada = _leer_ultimo_dato(username, api_key, FEED_PARADA)
        if d_parada:
            resultado["parada"] = str(d_parada.get("value", "")).strip()

        d_hora = _leer_ultimo_dato(username, api_key, FEED_HORA)
        if d_hora:
            resultado["hora"] = str(d_hora.get("value", "")).strip()

        d_imagen = _leer_ultimo_dato(username, api_key, FEED_IMAGEN)
        if d_imagen:
            raw_b64 = str(d_imagen.get("value", "")).strip()
            if raw_b64:
                if "," in raw_b64:
                    raw_b64 = raw_b64.split(",", 1)[1]
                resultado["img_bytes"] = base64.b64decode(raw_b64)

    except requests.exceptions.RequestException:
        resultado["error"] = "Sin conexión con Adafruit IO."
    except Exception as e:
        resultado["error"] = f"Error al procesar datos: {e}"

    return resultado


def calcular_colores_ruta(parada_texto):
    gris_nodo = "#475466"
    gris_linea = "#384252"
    gris_texto = "#99A6B8"
    verde_activo = "#33D98C"
    verde_pasado = "#1F7A52"
    blanco = "#FFFFFF"

    texto = (parada_texto or "").lower()
    if "punto a" in texto or texto == "a":
        return verde_activo, gris_linea, gris_nodo, blanco, gris_texto
    if "punto b" in texto or texto == "b":
        return verde_pasado, verde_activo, verde_activo, gris_texto, blanco
    return gris_nodo, gris_linea, gris_nodo, gris_texto, gris_texto


@st.fragment(run_every=10)
def panel_en_vivo():
    # Leer credenciales desde Secrets de Streamlit
    if "AIO_USERNAME" not in st.secrets or "AIO_KEY" not in st.secrets:
        st.error("Falta configurar AIO_USERNAME y AIO_KEY en los Secrets de Streamlit.")
        return

    datos = obtener_datos_adafruit(st.secrets["AIO_USERNAME"], st.secrets["AIO_KEY"])

    # Encabezado
    estado_txt = (
        datos["error"]
        if datos["error"]
        else f"Conectado | Última sync: {datos['sync']}"
    )
    st.markdown('<div class="titulo-app">PARADA INTELIGENTE</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="estado-sync">{estado_txt}</div>', unsafe_allow_html=True)

    # Tarjeta 1: Línea de Proceso (Punto A -> Punto B)
    parada = datos["parada"]
    parada_label = f"En {parada}" if parada else "Sin registro"
    c_a, c_lin, c_b, t_a, t_b = calcular_colores_ruta(parada)

    st.markdown(
        f"""
        <div class="tarjeta">
            <div class="etiqueta-sec">
                <span>RUTA DEL CAMIÓN</span>
                <span style="color:#33D98C;">{parada_label}</span>
            </div>
            <div class="ruta-diagrama">
                <div class="nodo" style="background-color:{c_a};">A</div>
                <div class="linea-ruta" style="background-color:{c_lin};"></div>
                <div class="nodo" style="background-color:{c_b};">B</div>
            </div>
            <div class="ruta-nombres">
                <span style="color:{t_a};">Punto A</span>
                <span style="color:{t_b};">Punto B</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Tarjeta 2: Hora de Detección
    hora_txt = f"{datos['hora']} hrs" if datos["hora"] else "--:--:--"
    st.markdown(
        f"""
        <div class="tarjeta">
            <div class="etiqueta-sec"><span>HORA DE DETECCIÓN DEL CAMIÓN</span></div>
            <div class="hora-grande">{hora_txt}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Tarjeta 3: Captura de Cámara
    st.markdown(
        """
        <div class="tarjeta" style="padding-bottom: 10px;">
            <div class="etiqueta-sec">
                <span>ÚLTIMA CAPTURA DE CÁMARA</span>
                <span style="font-weight:400; font-size:11px;">Toca la imagen para ampliar</span>
            </div>
        """,
        unsafe_allow_html=True,
    )
    if datos["img_bytes"]:
        st.image(datos["img_bytes"])
    else:
        st.markdown(
            '<div class="placeholder-cam">La imagen aparecerá aquí cuando llegue el camión</div>',
            unsafe_allow_html=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)

    # Botón de actualización manual
    if st.button("Actualizar Ahora"):
        obtener_datos_adafruit.clear()
        st.rerun(scope="fragment")


panel_en_vivo()
