import os
import sys
import math
import random
import requests
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st
import folium
from streamlit_folium import st_folium

PUTANJA_ALGORITMI = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "algoritmi"))
if PUTANJA_ALGORITMI not in sys.path:
    sys.path.append(PUTANJA_ALGORITMI) #povezivanje foldera algoritmi kako bi python mogao uvesti evaluator.py, pohlepni i sim.k.

from evaluator import ucitaj_instancu, ocijeni_rjesenje
from pohlepni_2opt import rijesi_pohlepno_2opt
from simulirano_kaljenje import rijesi_simulirano_kaljenje

#lista boja koje se kružno dodjeljuju rutama na mapi i grafiku
BOJE_RUTA = ["blue", "red", "green", "purple", "orange", "darkred", "cadetblue", "darkgreen"]

#pomocne fje; računa zračnu udaljenost između dvije GPS tačke na Zemlji
def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    zracna = 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(zracna * 1.3, 2) #pomnozimo rezultat sa ovim kako bi približno simulirala stvarnu cestovnu udaljenost umjesto prave linije

# Dohvata stvarne tačke duž ceste preko OSRM API-ja (ako servis ne radi, vraća ravnu liniju)
@st.cache_data(show_spinner=False)
def dohvati_cestovnu_rutu(tacke):
    ruta = []
    for i in range(0, len(tacke) - 1, 24):
        dio = tacke[i : i + 25]
        koord = ";".join(f"{lon},{lat}" for lat, lon in dio)
        url = f"https://router.project-osrm.org/route/v1/driving/{koord}?overview=full&geometries=geojson"
        try:
            tackice = requests.get(url, timeout=10).json()["routes"][0]["geometry"]["coordinates"]
            seg = [[lat, lon] for lon, lat in tackice]
        except Exception:
            seg = [[lat, lon] for lat, lon in dio]
        ruta += seg[1:] if ruta else seg
    return ruta

#koristi ovo da napravi lokalni generator slučajnih brojeva
def generisi_novu_instancu(broj_marketa, br_malih, br_velikih, seed):
    rng = random.Random(int(seed))
    redovi = [{
        "id": 0, "naziv": "Depo (Rajlovac)", #cvor fiksno na 0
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

    # 1. Prvo popunimo rezervne vrijednosti (Haversine) ako nema interneta
    for i in range(n):
        for j in range(n):
            if i != j:
                km = haversine_km(marketi.loc[i, "lat"], marketi.loc[i, "lon"],
                                  marketi.loc[j, "lat"], marketi.loc[j, "lon"])
                m_km[i, j] = km
                m_min[i, j] = round((km / 50.0) * 60.0, 1)

    # 2. Povezemo sve koordinate za OSRM (format: lon,lat)
    koord_lista = []
    for i in range(n):
        koord_lista.append(f"{marketi.loc[i, 'lon']},{marketi.loc[i, 'lat']}")
    koord_str = ";".join(koord_lista)
    url = f"https://router.project-osrm.org/table/v1/driving/{koord_str}?annotations=distance,duration"

    # 3. Ako OSRM radi, prepisemo stvarne cestovne kilometre i minute
    try:
        odgovor = requests.get(url, timeout=20).json()
        if odgovor.get("code") == "Ok":
            udaljenosti = odgovor["distances"]  # u metrima
            vremena = odgovor["durations"]      # u sekundama
            for i in range(n):
                for j in range(n):
                    if i != j and udaljenosti[i][j] is not None and vremena[i][j] is not None:
                        m_km[i, j] = round(udaljenosti[i][j] / 1000.0, 2)
                        m_min[i, j] = round(vremena[i][j] / 60.0, 1)
    except Exception:
        pass  # ostaju rezervne Haversine vrijednosti

    return marketi, vozila, m_km, m_min

# Pomoćna funkcija za prepoznavanje zajedničkih (preklopljenih) dionica između ruta
def _kljuc_segmenta(t1, t2):
    k1 = (round(t1[0], 3), round(t1[1], 3))
    k2 = (round(t2[0], 3), round(t2[1], 3))
    if k1 == k2:
        return None
    return (k1, k2) if k1 < k2 else (k2, k1)


#Pravi interaktivnu folium mapu centriranu na depo (id=0)
def napravi_mapu(marketi, rjesenje):
    depo_lat = float(marketi.loc[0, "lat"])
    depo_lon = float(marketi.loc[0, "lon"])
    mapa = folium.Map(location=[depo_lat, depo_lon], zoom_start=11)

    depo_ikona = folium.DivIcon(
        icon_size=(28, 40),
        icon_anchor=(14, 40),
        html=(
            '<svg width="28" height="40" viewBox="0 0 28 40" xmlns="http://www.w3.org/2000/svg">'
            '<path d="M14 0C6.3 0 0 6.3 0 14c0 10.5 14 26 14 26s14-15.5 14-26C28 6.3 21.7 0 14 0z" '
            'fill="#2A81CB" stroke="#1B5A91" stroke-width="1.5"/>'
            '<circle cx="14" cy="14" r="5" fill="white"/>'
            '</svg>'
        ),
    )
    folium.Marker(
        [depo_lat, depo_lon],
        tooltip="Depo",
        icon=depo_ikona
    ).add_to(mapa)

    # 1. Dohvatimo cestovne koordinate za sve rute
    geometrije_ruta = []
    segmenti_rute = {}  # kljuc_segmenta -> set indeksa ruta koje prolaze tuda

    for idx, ruta in enumerate(rjesenje):
        tacke = [(depo_lat, depo_lon)]
        for m_id in ruta["marketi"]:
            lat, lon = float(marketi.loc[m_id, "lat"]), float(marketi.loc[m_id, "lon"])
            tacke.append((lat, lon))
        tacke.append((depo_lat, depo_lon))
        linija = dohvati_cestovnu_rutu(tuple(tacke))
        geometrije_ruta.append(linija)

        for i in range(len(linija) - 1):
            kljuc = _kljuc_segmenta(linija[i], linija[i + 1])
            if kljuc is not None:
                segmenti_rute.setdefault(kljuc, set()).add(idx)

    # 2. Crtamo rute: usamljena dionica = puna linija, zajednička dionica = naizmjenične boje
    korak_px = 10
    for idx, ruta in enumerate(rjesenje):
        boja = BOJE_RUTA[idx % len(BOJE_RUTA)]
        linija = geometrije_ruta[idx]

        # Grupisanje uzastopnih tačaka sa istim skupom preklopljenih ruta
        trenutni_skup = None
        trenutni_seg = []

        for i in range(len(linija) - 1):
            kljuc = _kljuc_segmenta(linija[i], linija[i + 1])
            if kljuc is None:
                skup = trenutni_skup if trenutni_skup is not None else (idx,)
            else:
                skup = tuple(sorted(segmenti_rute[kljuc]))

            if trenutni_skup is None:
                trenutni_skup = skup
                trenutni_seg = [linija[i], linija[i + 1]]
            elif skup == trenutni_skup:
                trenutni_seg.append(linija[i + 1])
            else:
                _nacrtaj_dionicu(mapa, trenutni_seg, trenutni_skup, idx, boja, rjesenje, korak_px)
                trenutni_skup = skup
                trenutni_seg = [linija[i], linija[i + 1]]

        if len(trenutni_seg) >= 2:
            _nacrtaj_dionicu(mapa, trenutni_seg, trenutni_skup, idx, boja, rjesenje, korak_px)

    # 3. Markeri marketa crtaju se na vrhu da su uvijek jasno vidljivi
    for idx, ruta in enumerate(rjesenje):
        boja = BOJE_RUTA[idx % len(BOJE_RUTA)]
        for m_id in ruta["marketi"]:
            lat, lon = float(marketi.loc[m_id, "lat"]), float(marketi.loc[m_id, "lon"])
            folium.CircleMarker(
                [lat, lon],
                radius=7,
                color="white",
                weight=2,
                fill=True,
                fill_color=boja,
                fill_opacity=1.0,
                tooltip=f"{marketi.loc[m_id, 'naziv']} (Ruta {idx + 1})"
            ).add_to(mapa)

    return mapa


# Crta jednu neprekidnu dionicu rute: puna ako je sama, isprekidana u fazi ako se preklapa
def _nacrtaj_dionicu(mapa, koordinate, skup_ruta, idx_rute, boja, rjesenje, korak_px=10):
    broj = len(skup_ruta)
    if broj == 1:
        folium.PolyLine(
            koordinate,
            color=boja,
            weight=4,
            opacity=0.95,
            tooltip=f"Ruta {idx_rute + 1} ({rjesenje[idx_rute]['tip_vozila']})"
        ).add_to(mapa)
    else:
        pozicija = skup_ruta.index(idx_rute)
        # Poravnamo smjer samo za crtanje kako bi se boje na dvosmjernim dionicama smjenjivale
        tackice = list(reversed(koordinate)) if koordinate[0] > koordinate[-1] else koordinate
        oznake = ", ".join(str(r + 1) for r in skup_ruta)
        folium.PolyLine(
            tackice,
            color=boja,
            weight=4,
            opacity=1.0,
            dash_array=f"{korak_px}, {korak_px * (broj - 1)}",
            dash_offset=f"{pozicija * korak_px}",
            tooltip=f"Zajednička dionica — Rute: {oznake}"
        ).add_to(mapa)

#Koristi se za benchmark instance iz literature (jer njihove koordinate nisu stvarne GPS lokacije u BiH, već apstraktna 2D ravan)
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

#Pretvara minute protekle od početka rada u format sata HH:MM, pod pretpostavkom da radni dan počinje u 07:00 (7 * 60)
def formatiraj_sat(minute):
    ukupno = int(7 * 60 + round(minute))
    return f"{ukupno // 60:02d}:{ukupno % 60:02d}"


#Podešavanje stranice i bočni meni (with st.sidebar:)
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
    if "iteracije_sk" not in st.session_state:
        st.session_state["iteracije_sk"] = 1500
    if prikaz == "Simulirano kaljenje":
        iteracije = st.slider("Iteracije SK:", 500, 3000, step=500, key="iteracije_sk")
    else:
        iteracije = st.session_state["iteracije_sk"]
    pokreni = st.button("Pokreni oba algoritma", type="primary")

#Čekanje na klik „Pokreni oba algoritma“
if je_nova:
    kljuc = ("NOVA",)
else:
    kljuc = (izbor,)

if pokreni or "oc_sk" not in st.session_state or st.session_state.get("kljuc") != kljuc:
    if je_nova:
        marketi, vozila, m_km, m_min = generisi_novu_instancu(br_marketa, br_malih, br_velikih, seed)
        je_bench = False
    else:
        marketi, vozila, m_km, m_min = ucitaj_instancu(OPCIJE[izbor])
        je_bench = izbor.startswith("Benchmark")

    st.session_state["instanca"] = (marketi, vozila, m_km, m_min, je_bench)

    rj_p = rijesi_pohlepno_2opt(marketi, vozila, m_km, m_min, seed=int(seed))
    rj_sk = rijesi_simulirano_kaljenje(marketi, vozila, m_km, m_min, seed=int(seed), broj_iteracija=int(iteracije))
    st.session_state["rj_p"] = rj_p
    st.session_state["oc_p"] = ocijeni_rjesenje(rj_p, marketi, vozila, m_km, m_min)
    st.session_state["rj_sk"] = rj_sk
    st.session_state["oc_sk"] = ocijeni_rjesenje(rj_sk, marketi, vozila, m_km, m_min)
    st.session_state["kljuc"] = kljuc

marketi, vozila, m_km, m_min, je_bench = st.session_state["instanca"]
oc_p = st.session_state["oc_p"]
oc_sk = st.session_state["oc_sk"]

#prikaz na glavnoj stranici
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