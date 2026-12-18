import os
import sys
import math
import numpy as np
import pandas as pd
import streamlit as st
import folium
from streamlit_folium import st_folium

# Dodajemo putanju do src/algoritmi da mozemo uvesti nase funkcije
PUTANJA_ALGORITMI = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "algoritmi"))
if PUTANJA_ALGORITMI not in sys.path:
    sys.path.append(PUTANJA_ALGORITMI)

from evaluator import ucitaj_instancu, ocijeni_rjesenje
from pohlepni_2opt import rijesi_pohlepno_2opt
from simulirano_kaljenje import rijesi_simulirano_kaljenje


BOJE_RUTA = [
    "blue", "red", "green", "purple", "orange", "darkred",
    "cadetblue", "darkgreen", "darkpurple", "pink", "lightblue", "lightgreen"
]


def haversine_km(lat1, lon1, lat2, lon2):
    """Racuna cestovnu udaljenost u km (zracna * 1.3)."""
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    zracna = 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(zracna * 1.3, 2)


def dodaj_novi_market(marketi, m_km, m_min, novi_podaci):
    """Dodaje jedan novi market u tabelu i prosiruje matrice udaljenosti i vremena."""
    novi_id = len(marketi)
    novi_red = pd.DataFrame([{
        "id": novi_id,
        "naziv": novi_podaci["naziv"],
        "lat": novi_podaci["lat"],
        "lon": novi_podaci["lon"],
        "potraznja_kg": novi_podaci["potraznja_kg"],
        "tw_od_min": novi_podaci["tw_od_min"],
        "tw_do_min": novi_podaci["tw_do_min"],
        "servis_min": novi_podaci["servis_min"],
        "pristup_sleper": novi_podaci["pristup_sleper"]
    }])
    novi_marketi = pd.concat([marketi, novi_red], ignore_index=True)

    n = len(novi_marketi)
    nova_km = np.zeros((n, n), dtype=float)
    nova_min = np.zeros((n, n), dtype=float)
    nova_km[:n - 1, :n - 1] = m_km
    nova_min[:n - 1, :n - 1] = m_min

    for i in range(n - 1):
        lat_i = float(novi_marketi.loc[i, "lat"])
        lon_i = float(novi_marketi.loc[i, "lon"])
        km = haversine_km(lat_i, lon_i, novi_podaci["lat"], novi_podaci["lon"])
        minute = round((km / 50.0) * 60.0, 2)
        nova_km[i, novi_id] = km
        nova_km[novi_id, i] = km
        nova_min[i, novi_id] = minute
        nova_min[novi_id, i] = minute

    return novi_marketi, nova_km, nova_min


def formatiraj_vrijeme(minute_od_7):
    """Pretvara minute od 07:00 u citljiv sat (npr. 90 -> '08:30')."""
    ukupno_min = int(7 * 60 + round(minute_od_7))
    sati = ukupno_min // 60
    minute = ukupno_min % 60
    return f"{sati:02d}:{minute:02d}"


def napravi_mapu(marketi, rjesenje, m_min):
    """Crta OpenStreetMap kartu sa skladistem, marketima i obojenim rutama vozila."""
    depot_lat = float(marketi.loc[0, "lat"])
    depot_lon = float(marketi.loc[0, "lon"])
    zoom = 12 if len(marketi) <= 35 else 8

    mapa = folium.Map(location=[depot_lat, depot_lon], zoom_start=zoom)

    # Marker za centralno skladiste
    folium.Marker(
        location=[depot_lat, depot_lon],
        popup=f"<b>SKLADISTE (Depot)</b><br>{marketi.loc[0, 'naziv']}<br>Radno vrijeme: 07:00 - 21:00",
        tooltip="Centralno skladiste (Start/Kraj)",
        icon=folium.Icon(color="black", icon="home", prefix="fa")
    ).add_to(mapa)

    # Crtanje svake rute posebnom bojom
    for r_idx, ruta in enumerate(rjesenje):
        boja = BOJE_RUTA[r_idx % len(BOJE_RUTA)]
        tip = ruta["tip_vozila"]
        tacke_linije = [[depot_lat, depot_lon]]

        trenutni_cvor = 0
        trenutno_vrijeme = 0.0

        for redoslijed, m_id in enumerate(ruta["marketi"], start=1):
            m = marketi.loc[m_id]
            lat, lon = float(m["lat"]), float(m["lon"])
            tacke_linije.append([lat, lon])

            dolazak = trenutno_vrijeme + float(m_min[trenutni_cvor, m_id])
            pocetak = max(dolazak, float(m["tw_od_min"]))
            trenutno_vrijeme = pocetak + float(m["servis_min"])
            trenutni_cvor = m_id

            pristup_tekst = "Da" if int(m["pristup_sleper"]) == 1 else "Ne (samo mali kamion)"
            popup_html = (
                f"<b>Ruta {r_idx + 1} ({tip})</b><br>"
                f"Redoslijed posjete: <b>#{redoslijed}</b><br>"
                f"Market: {m['naziv']} (ID {m_id})<br>"
                f"Potraznja: {m['potraznja_kg']} kg<br>"
                f"Prozor: {formatiraj_vrijeme(m['tw_od_min'])} - {formatiraj_vrijeme(m['tw_do_min'])}<br>"
                f"Dolazak vozila: <b>{formatiraj_vrijeme(dolazak)}</b><br>"
                f"Pristup sleperu: {pristup_tekst}"
            )

            folium.CircleMarker(
                location=[lat, lon],
                radius=7,
                color=boja,
                fill=True,
                fill_color=boja,
                fill_opacity=0.9,
                popup=folium.Popup(popup_html, max_width=280),
                tooltip=f"R{r_idx + 1} #{redoslijed}: {m['naziv']}"
            ).add_to(mapa)

        # Povratak linije u skladiste
        tacke_linije.append([depot_lat, depot_lon])
        folium.PolyLine(
            locations=tacke_linije,
            color=boja,
            weight=3.5,
            opacity=0.8,
            tooltip=f"Ruta {r_idx + 1} ({tip})"
        ).add_to(mapa)

    return mapa


# --- GLAVNI INTERFEJS APLIKACIJE ---
st.set_page_config(page_title="Optimizacija distribucije robe u BiH", layout="wide")
st.title("Optimizacija distribucije robe u BiH (HVRPTW)")
st.caption("Interaktivni prikaz ruta, vremenskih prozora i heterogene flote vozila (3.5t i 12t)")

with st.sidebar:
    st.header("1. Postavke optimizacije")
    izbor_instance = st.selectbox(
        "Odaberi instancu:",
        ["BiH_Mala (Sarajevo - 25 marketa)", "BiH_Velika (BiH - 110 marketa)"]
    )
    folder = "data/bih_mala" if "Mala" in izbor_instance else "data/bih_velika"

    izbor_algoritma = st.selectbox(
        "Odaberi AI algoritam:",
        ["Simulirano kaljenje (Metaheuristika)", "Pohlepni + 2-opt (Konstruktivni)"]
    )

    seed = st.number_input("Seed (slucajni broj):", min_value=1, max_value=9999, value=42, step=1)
    iteracije_sk = st.slider("Broj iteracija (za Simulirano kaljenje):", 500, 4000, 2000, step=500)

    st.divider()
    st.header("2. Dodaj novi testni market")
    dodaj_flag = st.checkbox("Ukljuci novi market u instancu")
    novi_market_podaci = None
    if dodaj_flag:
        novi_naziv = st.text_input("Naziv marketa:", "Bingo Novi Test")
        novi_lat = st.number_input("Geografska sirina (lat):", value=43.8520, format="%.4f")
        novi_lon = st.number_input("Geografska duzina (lon):", value=18.3850, format="%.4f")
        nova_potraznja = st.number_input("Potraznja (kg):", min_value=100, max_value=5000, value=1200, step=100)
        novi_pristup = st.selectbox("Pristup velikom kamionu (12t):", [1, 0], format_func=lambda x: "Da (1)" if x == 1 else "Ne (0)")
        novi_market_podaci = {
            "naziv": novi_naziv,
            "lat": novi_lat,
            "lon": novi_lon,
            "potraznja_kg": nova_potraznja,
            "tw_od_min": 60,
            "tw_do_min": 600,
            "servis_min": 20,
            "pristup_sleper": novi_pristup
        }

    pokreni = st.button("Pokreni optimizaciju ruta", type="primary", use_container_width=True)

# Ucitavanje podataka i pokretanje algoritma
marketi, vozila, m_km, m_min = ucitaj_instancu(folder)
if dodaj_flag and novi_market_podaci is not None:
    marketi, m_km, m_min = dodaj_novi_market(marketi, m_km, m_min, novi_market_podaci)

if "rjesenje" not in st.session_state or pokreni:
    with st.spinner("Racunam optimalne rute..."):
        if "Simulirano" in izbor_algoritma:
            rj = rijesi_simulirano_kaljenje(marketi, vozila, m_km, m_min, seed=int(seed), broj_iteracija=int(iteracije_sk))
        else:
            rj = rijesi_pohlepno_2opt(marketi, vozila, m_km, m_min, seed=int(seed))
        st.session_state["rjesenje"] = rj
        st.session_state["ocjena"] = ocijeni_rjesenje(rj, marketi, vozila, m_km, m_min)

rjesenje = st.session_state["rjesenje"]
ocjena = st.session_state["ocjena"]

# Prikaz glavnih metrika
col1, col2, col3, col4 = st.columns(4)
col1.metric("Status rjesenja", "DOPUSTIVO" if ocjena["dopustivo"] else "NIJE DOPUSTIVO")
col2.metric("Ukupni trosak", f"{ocjena['stvarni_trosak_km']} KM")
col3.metric("Ukupna kilometraza", f"{ocjena['ukupno_km']} km")
col4.metric(
    "Iskoristena vozila",
    f"Mali: {ocjena['iskoristena_vozila'].get('Mali_Kamion', 0)} | Veliki: {ocjena['iskoristena_vozila'].get('Veliki_Kamion', 0)}"
)

if ocjena["greske"]:
    st.error("Pronadjena krsenja ogranicenja:\n" + "\n".join(f"- {g}" for g in ocjena["greske"]))

# Prikaz mape i tabele rasporeda
st.subheader("Karta ruta vozila")
mapa = napravi_mapu(marketi, rjesenje, m_min)
st_folium(mapa, width=1100, height=500, returned_objects=[])

st.subheader("Detaljni raspored po vozilima")
redovi_tabele = []
for idx, ruta in enumerate(rjesenje, start=1):
    nazivi_marketa = [f"{marketi.loc[m_id, 'naziv']} (#{m_id})" for m_id in ruta["marketi"]]
    ukupni_teret = sum(int(marketi.loc[m_id, "potraznja_kg"]) for m_id in ruta["marketi"])
    redovi_tabele.append({
        "Ruta": f"Vozilo {idx}",
        "Tip vozila": ruta["tip_vozila"],
        "Broj marketa": len(ruta["marketi"]),
        "Ukupni teret (kg)": ukupni_teret,
        "Redoslijed obilaska": " -> ".join(nazivi_marketa)
    })

st.dataframe(pd.DataFrame(redovi_tabele), use_container_width=True)