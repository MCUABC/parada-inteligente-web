import base64
from datetime import datetime
import requests
import streamlit as st

# ==========================================================
# CONFIGURACIÓN DE PÁGINA
# ==========================================================
st.set_page_config(
    page_title="Parada inteligente UABC",
    page_icon="🚌",
    layout="centered",
)

AIO_USERNAME = st.secrets["AIO_USERNAME"]
AIO_KEY = st.secrets["AIO_KEY"]
HEADERS = {"X-AIO-Key": AIO_KEY}


# ==========================================================
# MODELO: LECTURA DE DATOS DESDE ADAFRUIT IO
# ==========================================================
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


def render_html(bloque_html):
    """Elimina sangrías para evitar que Markdown interprete el HTML como código."""
    limpio = "\n".join(linea.strip() for linea in bloque_html.splitlines() if linea.strip())
    st.markdown(limpio, unsafe_allow_html=True)


# ==========================================================
# ESTILOS CSS (Tarjetas, Timeline, LEDs con brillo y responsividad)
# ==========================================================
CSS_ESTILOS = """
<style>
.block-container {
    padding-top: 1.4rem;
    padding-bottom: 2rem;
    max-width: 720px;
}

/* Encabezado institucional UABC */
.uabc-header {
    background: linear-gradient(135deg, #00723F 0%, #00542E 100%);
    border-bottom: 4px solid #DAAA00;
    border-radius: 14px;
    padding: 20px 24px;
    color: #FFFFFF;
    box-shadow: 0 6px 18px rgba(0, 114, 63, 0.22);
    margin-bottom: 18px;
}
.uabc-header h1 {
    margin: 0;
    font-size: 1.75rem;
    font-weight: 800;
    letter-spacing: -0.3px;
    color: #FFFFFF;
}
.uabc-header p {
    margin: 4px 0 0 0;
    font-size: 0.92rem;
    color: #D1FAE5;
}

/* Tarjetas agrupadas (equivalente visual a LabelFrame) */
.ui-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 18px 20px;
    margin-bottom: 16px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05);
    color: #0F172A;
}
.card-title {
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #64748B;
    margin-bottom: 14px;
}

/* Timeline horizontal con LEDs */
.timeline-wrap {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 8px;
    padding: 6px 4px;
}
.stop-node {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
}
.stop-name {
    font-weight: 800;
    font-size: 0.95rem;
    color: #0F172A;
    margin-bottom: 8px;
}
.led {
    width: 48px;
    height: 48px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 800;
    font-size: 1.15rem;
    color: #FFFFFF;
    transition: all 0.3s ease;
}
.led-off {
    background: radial-gradient(circle at 35% 35%, #CBD5E1, #94A3B8);
    border: 3px solid #E2E8F0;
    color: #F8FAFC;
    box-shadow: inset 0 2px 4px rgba(0, 0, 0, 0.15);
}
.led-on {
    background: radial-gradient(circle at 35% 35%, #4ADE80, #16A34A);
    border: 3px solid #BBF7D0;
    box-shadow: 0 0 18px rgba(34, 197, 94, 0.85), 0 0 6px rgba(22, 163, 74, 0.9);
    animation: pulse-green 1.8s infinite;
}
@keyframes pulse-green {
    0%   { box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.75); }
    70%  { box-shadow: 0 0 0 12px rgba(34, 197, 94, 0); }
    100% { box-shadow: 0 0 0 0 rgba(34, 197, 94, 0); }
}
.stop-legend {
    margin-top: 10px;
    font-size: 0.82rem;
    line-height: 1.3;
    min-height: 34px;
    color: #64748B;
}
.stop-legend.active {
    color: #15803D;
    font-weight: 700;
}

/* Conector central del timeline */
.track-col {
    flex: 1.3;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding-top: 38px;
}
.track-line {
    width: 100%;
    height: 6px;
    border-radius: 999px;
    background: #E2E8F0;
}
.track-line.done {
    background: linear-gradient(90deg, #22C55E, #16A34A);
}
.track-line.transit {
    background: repeating-linear-gradient(
        90deg,
        #F59E0B,
        #F59E0B 10px,
        #FEF3C7 10px,
        #FEF3C7 18px
    );
}
.transit-pill {
    margin-top: 10px;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 700;
    text-align: center;
}
.pill-idle {
    background: #F1F5F9;
    color: #64748B;
}
.pill-transit {
    background: #FEF3C7;
    color: #B45309;
    border: 1px solid #FCD34D;
}
.pill-done {
    background: #DCFCE7;
    color: #166534;
    border: 1px solid #86EFAC;
}

/* Grid de métricas (Estado + Hora) */
.metrics-grid {
    display: grid;
    grid-template-columns: 1.3fr 1fr;
    gap: 12px;
    margin-bottom: 16px;
}
.metric-box {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 14px 16px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
}
.metric-label {
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #64748B;
}
.metric-value {
    margin-top: 4px;
    font-size: 1.15rem;
    font-weight: 800;
    color: #0F172A;
}
.metric-value.time {
    color: #00723F;
    font-size: 1.3rem;
}

/* Banner visual cuando el camión va en camino */
.transit-banner {
    background: linear-gradient(135deg, #FFFBEB 0%, #FEF3C7 100%);
    border: 1px solid #FCD34D;
    border-radius: 12px;
    padding: 16px;
    text-align: center;
    margin-bottom: 12px;
    color: #92400E;
}
.transit-banner .bus-icon {
    font-size: 2.2rem;
    line-height: 1;
}
.transit-banner .banner-title {
    font-weight: 800;
    font-size: 1.05rem;
    margin-top: 6px;
}
.transit-banner .banner-sub {
    font-size: 0.84rem;
    margin-top: 2px;
    color: #B45309;
}

/* Insignia sobre la imagen */
.photo-badge {
    display: inline-block;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 700;
    margin-bottom: 10px;
}
.badge-live {
    background: #DCFCE7;
    color: #166534;
}
.badge-last {
    background: #F1F5F9;
    color: #475569;
}

/* Barra de estado inferior */
.status-bar {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 8px 14px;
    font-size: 0.8rem;
    color: #475569;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 8px;
}

@media (max-width: 520px) {
    .metrics-grid { grid-template-columns: 1fr; }
    .uabc-header h1 { font-size: 1.4rem; }
}
</style>
"""


# ==========================================================
# VISTAS DE COMPONENTES
# ==========================================================
def render_header():
    render_html("""
    <div class="uabc-header">
        <h1>🚌 Parada inteligente UABC</h1>
        <p>Monitoreo en tiempo real • Ruta Punto A — Punto B</p>
    </div>
    """)


def render_timeline(parada):
    en_a = parada == "Punto A"
    en_b = parada == "Punto B"
    en_camino = not en_a and not en_b

    led_a_cls = "led led-on" if en_a else "led led-off"
    led_b_cls = "led led-on" if en_b else "led led-off"

    leg_a_cls = "stop-legend active" if en_a else "stop-legend"
    leg_b_cls = "stop-legend active" if en_b else "stop-legend"

    texto_a = "El camión está en el Punto A" if en_a else ("Parada anterior" if en_b else "Sin unidad en parada")
    texto_b = "El camión está en el Punto B" if en_b else "En espera de arribo"

    if en_b:
        linea_cls = "track-line done"
        pill_cls = "transit-pill pill-done"
        pill_txt = "Recorrido A → B"
    elif en_camino:
        linea_cls = "track-line transit"
        pill_cls = "transit-pill pill-transit"
        pill_txt = parada if parada.startswith("En camino") else "En camino a la siguiente estación"
    else:
        linea_cls = "track-line"
        pill_cls = "transit-pill pill-idle"
        pill_txt = "En estación A"

    render_html(f"""
    <div class="ui-card">
        <div class="card-title">Línea de recorrido (Timeline)</div>
        <div class="timeline-wrap">
            <div class="stop-node">
                <div class="stop-name">PUNTO A</div>
                <div class="{led_a_cls}">A</div>
                <div class="{leg_a_cls}">{texto_a}</div>
            </div>
            <div class="track-col">
                <div class="{linea_cls}"></div>
                <div class="{pill_cls}">{pill_txt}</div>
            </div>
            <div class="stop-node">
                <div class="stop-name">PUNTO B</div>
                <div class="{led_b_cls}">B</div>
                <div class="{leg_b_cls}">{texto_b}</div>
            </div>
        </div>
    </div>
    """)


def render_metricas(parada, hora):
    if parada == "Punto A":
        estado_txt = "En Punto A"
    elif parada == "Punto B":
        estado_txt = "En Punto B"
    elif parada.startswith("En camino"):
        estado_txt = parada
    else:
        estado_txt = "En camino a la siguiente estación"

    hora_txt = hora if hora else "--:--:--"

    render_html(f"""
    <div class="metrics-grid">
        <div class="metric-box">
            <div class="metric-label">Estado actual</div>
            <div class="metric-value">{estado_txt}</div>
        </div>
        <div class="metric-box">
            <div class="metric-label">Hora detectada en última parada</div>
            <div class="metric-value time">🕒 {hora_txt}</div>
        </div>
    </div>
    """)


def render_estado_visual(parada, hora, img_b64):
    en_parada = parada in ("Punto A", "Punto B")
    hora_txt = hora if hora else "--:--:--"

    with st.container(border=True):
        render_html('<div class="card-title">Estado visual actual</div>')

        if not en_parada:
            titulo_transito = (
                parada if parada.startswith("En camino") else "En camino a la siguiente estación"
            )
            render_html(f"""
            <div class="transit-banner">
                <div class="bus-icon">🚌💨</div>
                <div class="banner-title">{titulo_transito}</div>
                <div class="banner-sub">Última detección registrada a las {hora_txt}</div>
            </div>
            """)

        if img_b64:
            try:
                if "," in img_b64:
                    img_b64 = img_b64.split(",", 1)[1]
                img_bytes = base64.b64decode(img_b64)

                if en_parada:
                    render_html(
                        f'<span class="photo-badge badge-live">● EN ESTACIÓN • {parada.upper()}</span>'
                    )
                    pie = f"Captura confirmada en {parada} a las {hora_txt}"
                else:
                    render_html(
                        '<span class="photo-badge badge-last">ÚLTIMA CAPTURA DE PARADA REGISTRADA</span>'
                    )
                    pie = f"Referencia de la última estación visitada ({hora_txt})"

                st.image(img_bytes, caption=pie, use_container_width=True)
            except Exception:
                st.warning("No fue posible decodificar la última captura recibida.")
        else:
            st.info("Esperando la primera captura de las cámaras Kaluga.")


# ==========================================================
# CONTROLADOR PRINCIPAL (Fragmento autoactualizable cada 4 s)
# ==========================================================
st.markdown(CSS_ESTILOS, unsafe_allow_html=True)
render_header()


@st.fragment(run_every=4)
def panel_monitoreo():
    parada = leer_feed("parada.parada-actual")
    hora = leer_feed("parada.hora-deteccion")
    img_b64 = leer_feed("parada.imagen-camion")

    render_timeline(parada)
    render_metricas(parada, hora)
    render_estado_visual(parada, hora, img_b64)

    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("Actualizar", use_container_width=True):
            leer_feed.clear()
            st.rerun()

    sync_hora = datetime.now().strftime("%H:%M:%S")
    render_html(f"""
    <div class="status-bar">
        <span>🟢 Conectado a Adafruit IO</span>
        <span>Última sincronización: <strong>{sync_hora}</strong></span>
    </div>
    """)


panel_monitoreo()
