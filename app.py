import base64
from datetime import datetime
import requests
import streamlit as st

st.set_page_config(page_title="Parada Inteligente", page_icon="🚌", layout="centered")

AIO_USERNAME = st.secrets["AIO_USERNAME"]
AIO_KEY = st.secrets["AIO_KEY"]
HEADERS = {"X-AIO-Key": AIO_KEY}


@st.cache_data(ttl=3, show_spinner=False)
def leer_feed(feed_key):
    url = f"https://io.adafruit.com/api/v2/{AIO_USERNAME}/feeds/{feed_key}/data/last"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=6)
        if resp.status_code == 200:
            return str(resp.json().get("value", "")).strip()
    except Exception:
        pass
    return ""


@st.fragment(run_every=4)
def panel_monitoreo():
    parada = leer_feed("parada.parada-actual")
    hora = leer_feed("parada.hora-deteccion")
    img_b64 = leer_feed("parada.imagen-camion")

    st.caption(f"Conectado | Última sync: {datetime.now().strftime('%H:%M:%S')}")

    # Indicador visual de recorrido según el estado
    if parada == "Punto A":
        st.markdown("### 🟢 Punto A ┈┈┈┈ ⚪ Punto B")
        st.success(f"🚌 El autobús se encuentra en **Punto A** (registrado a las {hora or '--:--:--'})")
    elif parada == "Punto B":
        st.markdown("### 🟢 Punto A ━━━━ 🟢 Punto B")
        st.success(f"🚌 El autobús llegó a **Punto B** (registrado a las {hora or '--:--:--'})")
    elif parada.startswith("En camino"):
        if "Punto B" in parada:
            st.markdown("### 🟢 Punto A ━━🚌━━ ⚪ Punto B")
        else:
            st.markdown("### ⚪ Punto A ┈┈🚌┈┈ ⚪ Punto B")
        st.info(f"🚌 **{parada}** (actualizado a las {hora or '--:--:--'})")
    else:
        st.markdown("### ⚪ Punto A ┈┈┈┈ ⚪ Punto B")
        st.info("🚌 El autobús está en camino a la siguiente estación.")

    st.metric("Estado actual", parada or "En camino a la siguiente estación", delta=f"Hora: {hora or '--:--:--'}")

    if img_b64:
        try:
            if "," in img_b64:
                img_b64 = img_b64.split(",", 1)[1]
            etiqueta = "Última captura registrada" if parada.startswith("En camino") else f"Última captura ({parada})"
            st.image(base64.b64decode(img_b64), caption=etiqueta, use_container_width=True)
        except Exception:
            st.warning("No fue posible decodificar la última captura.")


st.title("🚌 Monitoreo de Parada Inteligente")
panel_monitoreo()
