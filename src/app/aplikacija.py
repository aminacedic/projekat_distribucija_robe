import os
import sys
import math
import random
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st
import folium
from streamlit_folium import st_folium

PUTANJA_ALGORITMI = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "algoritmi"))
if PUTANJA_ALGORITMI not in sys.path:
    sys.path.append(PUTANJA_ALGORITMI)

from evaluator import ucitaj_instancu, ocijeni_rjesenje
from pohlepni_2opt import rijesi_pohlepno_2opt
from simulirano_kaljenje import rijesi_simulirano_kaljenje

BOJE_RUTA = ["blue", "red", "green", "purple", "orange", "darkred", "cadetblue", "darkgreen"]


def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    zracna = 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(zracna * 1.3, 2)


def generisi_novu_instancu(broj_marketa, br_malih, br_velikih, seed):
    rng = random.Random(int(seed))
    redovi = [{
        "id": 0, "naziv": "Depo (Rajlovac)",
        "lat": 43.8685, "lon": 18.3168,
        "potraznja_kg": 0, "tw_od_min": 0.0, "tw_do_min": 840.0,
        "servis_min": 0.0, "pristup_sleper": 1
    }]

    for i in range(1, broj_marketa + 1):
        potraznja = rng.randint(5, 20) * 100
        tw_od = float(rng.choice([0, 60, 120, 180]))
        redovi.append({
            "id": i, "naziv": "Market_" + str(i),
            "lat": round(rng.uniform(43.82, 43.89), 5),
            "lon": round(rng.uniform(18.29, 18.44), 5),
            "potraznja_kg": potraznja,
            "tw_od_min": tw_od,
            "tw_do_min": tw_od + 360.0,
            "servis_min": 20.0,
            "pristup_sleper": 1 if rng.random() < 0.75 else 0
        })

    marketi = pd.DataFrame(redovi)
    vozila = pd.DataFrame([
        {"tip_vozila": "Mali_Kamion", "kapacitet_kg": 3500, "fiksni_trosak_km": 80.0,
         "cijena_po_km": 0.75, "broj_dostupnih": int(br_malih), "zahtijeva_pristup_sleper": 0},
        {"tip_vozila": "Veliki_Kamion", "kapacitet_kg": 12000, "fiksni_trosak_km": 180.0,
         "cijena_po_km": 1.35, "broj_dostupnih": int(br_velikih), "zahtijeva_pristup_sleper": 1}
    ])

    n = len(marketi)
    m_km = np.zeros((n, n))
    m_min = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i != j:
                km = haversine_km(marketi.loc[i, "lat"], marketi.loc[i, "lon"],
                                  marketi.loc[j, "lat"], marketi.loc[j, "lon"])
                m_km[i, j] = km
                m_min[i, j] = round((km / 50.0) * 60.0, 2)

    return marketi, vozila, m_km, m_min


def napravi_mapu(marketi, rjesenje):
    mapa = folium.Map(location=[float(marketi.loc[0, "lat"]), float(marketi.loc[0, "lon"])], zoom_start=11)
    folium.Marker([marketi.loc[0, "lat"], marketi.loc[0, "lon"]], tooltip="Depo").add_to(mapa)

    for idx, ruta in enumerate(rjesenje):
        boja = BOJE_RUTA[idx % len(BOJE_RUTA)]
        tacke = [[float(marketi.loc[0, "lat"]), float(marketi.loc[0, "lon"])]]
        for m_id in ruta["marketi"]:
            lat, lon = float(marketi.loc[m_id, "lat"]), float(marketi.loc[m_id, "lon"])
            tacke.append([lat, lon])
            folium.CircleMarker([lat, lon], radius=6, color=boja, fill=True,
                                tooltip=str(marketi.loc[m_id, "naziv"])).add_to(mapa)
        tacke.append([float(marketi.loc[0, "lat"]), float(marketi.loc[0, "lon"])])
        folium.PolyLine(tacke, color=boja, weight=3).add_to(mapa)
    return mapa


def crtaj_ravan(marketi, rjesenje, naslov):
    fig, ax = plt.subplots(figsize=(8, 5))
    dx, dy = float(marketi.loc[0, "lon"]), float(marketi.loc[0, "lat"])

    for idx, ruta in enumerate(rjesenje):
        boja = BOJE_RUTA[idx % len(BOJE_RUTA)]
        xs, ys = [dx], [dy]
        for m_id in ruta["marketi"]:
            x, y = float(marketi.loc[m_id, "lon"]), float(marketi.loc[m_id, "lat"])
            xs.append(x)
            ys.append(y)
            ax.scatter(x, y, color=boja, s=40)
        xs.append(dx)
        ys.append(dy)
        ax.plot(xs, ys, color=boja, linewidth=2, label="Ruta " + str(idx + 1))

    ax.scatter(dx, dy, color="black", marker="s", s=100, label="Depo")
    ax.set_title(naslov)
    ax.grid(True)
    ax.legend()
    return fig


def formatiraj_sat(minute):
    ukupno = int(7 * 60 + round(minute))
    return f"{ukupno // 60:02d}:{ukupno % 60:02d}"


# --- GLAVNI DIO ---
st.set_page_config(page_title="Distribucija robe u BiH", layout="wide")
st.title("Optimizacija distribucije robe u BiH (HVRPTW)")
#dodano za random generator seed-a
st.markdown(
    "<style>[data-testid='stNumberInputStepDown'], [data-testid='stNumberInputStepUp'] {display: none;}</style>",
    unsafe_allow_html=True,
)
OPCIJE = {
    "BiH_Mala": "data/bih_mala",
    "BiH_Velika": "data/bih_velika",
    "Benchmark: solomon_C101": "data/benchmark/solomon_C101",
    "Benchmark: solomon_R101": "data/benchmark/solomon_R101",
    "Benchmark: solomon_RC101": "data/benchmark/solomon_RC101",
    "Benchmark: liushen_HC201": "data/benchmark/liushen_HC201",
    "Benchmark: liushen_HR201": "data/benchmark/liushen_HR201",
    "Benchmark: liushen_HRC201": "data/benchmark/liushen_HRC201"
}

with st.sidebar:
    je_nova = st.toggle("Nova instanca (Sarajevo)")

    if not je_nova:
        izbor = st.selectbox("Postojeća instanca:", list(OPCIJE.keys()))
    else:
        br_marketa = st.slider("Broj marketa:", 5, 25, 10)
        br_malih = st.number_input("Dostupno malih kamiona (3.5t):", 0, 15, 4)
        br_velikih = st.number_input("Dostupno velikih kamiona (12t):", 0, 15, 3)

    st.divider()
    prikaz = st.selectbox("Prikazi rute za:", ["Simulirano kaljenje", "Pohlepni + 2-opt"])
    if "seed" not in st.session_state:
        st.session_state["seed"] = 42

    def nasumicni_seed():
        st.session_state["seed"] = random.randint(1, 9999)

    st.write("Seed:")
    col_s1, col_s2 = st.columns([3, 1])
    with col_s1:
        seed = st.number_input(
            "Seed",
            min_value=1,
            max_value=9999,
            step=1,
            key="seed",
            label_visibility="collapsed",
        )
    with col_s2:
        st.button("🎲", on_click=nasumicni_seed, help="Nasumični seed", use_container_width=True)
    iteracije = st.slider("Iteracije SK:", 500, 3000, 1500, step=500)
    pokreni = st.button("Pokreni oba algoritma", type="primary")

if je_nova:
    marketi, vozila, m_km, m_min = generisi_novu_instancu(br_marketa, br_malih, br_velikih, seed)
    je_bench = False
else:
    marketi, vozila, m_km, m_min = ucitaj_instancu(OPCIJE[izbor])
    je_bench = izbor.startswith("Benchmark")

if je_nova:
    kljuc = ("NOVA", int(br_marketa), int(br_malih), int(br_velikih), int(seed))
else:
    kljuc = (izbor, int(seed))

if pokreni or "oc_sk" not in st.session_state or st.session_state.get("kljuc") != kljuc:
    rj_p = rijesi_pohlepno_2opt(marketi, vozila, m_km, m_min, seed=int(seed))
    rj_sk = rijesi_simulirano_kaljenje(marketi, vozila, m_km, m_min, seed=int(seed), broj_iteracija=int(iteracije))
    st.session_state["rj_p"] = rj_p
    st.session_state["oc_p"] = ocijeni_rjesenje(rj_p, marketi, vozila, m_km, m_min)
    st.session_state["rj_sk"] = rj_sk
    st.session_state["oc_sk"] = ocijeni_rjesenje(rj_sk, marketi, vozila, m_km, m_min)
    st.session_state["kljuc"] = kljuc

oc_p = st.session_state["oc_p"]
oc_sk = st.session_state["oc_sk"]

# 1. Oba algoritma jedan pored drugog
kol1, kol2 = st.columns(2)
with kol1:
    st.subheader("Pohlepni + 2-opt")
    st.write("Status:", "DOPUSTIVO" if oc_p["dopustivo"] else "NEUSPJESNO")
    st.write("Trosak:", oc_p["stvarni_trosak_km"], "| Km:", oc_p["ukupno_km"])
    st.write("Iskoristena vozila:", oc_p["iskoristena_vozila"])
    if oc_p["greske"]:
        st.error("\n".join(oc_p["greske"][:3]))

with kol2:
    st.subheader("Simulirano kaljenje")
    st.write("Status:", "DOPUSTIVO" if oc_sk["dopustivo"] else "NEUSPJESNO")
    st.write("Trosak:", oc_sk["stvarni_trosak_km"], "| Km:", oc_sk["ukupno_km"])
    st.write("Iskoristena vozila:", oc_sk["iskoristena_vozila"])
    if oc_sk["greske"]:
        st.error("\n".join(oc_sk["greske"][:3]))

# 2. Mapa ili 2D ravan
odabrano = st.session_state["rj_sk"] if prikaz == "Simulirano kaljenje" else st.session_state["rj_p"]
if je_bench:
    st.pyplot(crtaj_ravan(marketi, odabrano, izbor))
else:
    st_folium(napravi_mapu(marketi, odabrano), width=1000, height=450, returned_objects=[])

# 3. Raspored s vremenom dolaska i prozorom
redovi = []
for idx, ruta in enumerate(odabrano, start=1):
    cvor = 0
    vrijeme = 0.0
    for m_id in ruta["marketi"]:
        dolazak = vrijeme + float(m_min[cvor, m_id])
        tw_od = float(marketi.loc[m_id, "tw_od_min"])
        tw_do = float(marketi.loc[m_id, "tw_do_min"])
        vrijeme = max(dolazak, tw_od) + float(marketi.loc[m_id, "servis_min"])
        cvor = m_id

        if je_bench:
            dol_str, proz_str = f"{round(dolazak, 1)} min", f"{round(tw_od, 1)} - {round(tw_do, 1)}"
        else:
            dol_str, proz_str = formatiraj_sat(dolazak), f"{formatiraj_sat(tw_od)} - {formatiraj_sat(tw_do)}"

        redovi.append({
            "Ruta": idx, "Vozilo": ruta["tip_vozila"],
            "Market": marketi.loc[m_id, "naziv"],
            "Dolazak": dol_str, "Prozor": proz_str
        })

st.subheader("Raspored posjeta")
st.dataframe(pd.DataFrame(redovi), width="stretch")