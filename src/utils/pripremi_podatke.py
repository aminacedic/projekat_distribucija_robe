import os
import math
import time
import random
import requests
import numpy as np
import pandas as pd

#Uzima GPS koordinate dvije tačke, računa zračnu udaljenost preko Haversine formule, množi je sa 1.3 zbog krivudavosti cesta u BiH i dijeli sa prosječnom brzinom (50 km/h) da dobije minute vožnje
def izracunaj_udaljenost_i_vrijeme(lat1, lon1, lat2, lon2):
    #Racuna cestovnu udaljenost (km) i vrijeme voznje (min) izmedju dvije tacke.
    if lat1 == lat2 and lon1 == lon2:
        return 0.0, 0.0

    R = 6371.0  # poluprecnik Zemlje u kilometrima
    # Pretvaramo stepene u radijane
    lat1_r, lon1_r = math.radians(lat1), math.radians(lon1)
    lat2_r, lon2_r = math.radians(lat2), math.radians(lon2)

    dlat = lat2_r - lat1_r
    dlon = lon2_r - lon1_r

    # Haversine formula za zracnu udaljenost
    a = math.sin(dlat / 2)**2 + math.cos(lat1_r) * math.cos(lat2_r) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    zracna_km = R * c

    # Mnozimo sa 1.3 jer ceste u BiH nisu prave linije nego prate teren
    cestovna_km = round(zracna_km * 1.3, 2)
    # Prosjecna brzina dostavnog vozila je 50 km/h -> pretvaramo sate u minute (* 60)
    vrijeme_min = round((cestovna_km / 50.0) * 60.0, 1)

    return cestovna_km, vrijeme_min

#Računa stvarne cestovne udaljenosti (km) i vremena vožnje (min) po blokovima preko OSRM Table API-ja (uz Haversine kao rezervu) i puni dvije tablice (NxN) za spremanje u .npy fajlove
def napravi_matrice(df, velicina_bloka=25):
    # Pravi dvije kvadratne matrice (NxN): stvarna cestovna udaljenost (km) i vrijeme (min) preko OSRM API-ja
    n = len(df)
    matrica_km = np.zeros((n, n))
    matrica_min = np.zeros((n, n))

    for i in range(0, n, velicina_bloka):
        kraj_i = min(i + velicina_bloka, n)
        blok_i = list(range(i, kraj_i))

        for j in range(0, n, velicina_bloka):
            kraj_j = min(j + velicina_bloka, n)
            blok_j = list(range(j, kraj_j))

            if i == j:
                svi_indeksi = blok_i
                izvori = list(range(len(blok_i)))
                odredista = list(range(len(blok_i)))
            else:
                svi_indeksi = blok_i + blok_j
                izvori = list(range(len(blok_i)))
                odredista = list(range(len(blok_i), len(blok_i) + len(blok_j)))

            # OSRM trazi format: lon,lat (obrnuto od uobicajenog lat,lon)
            koord_lista = []
            for idx in svi_indeksi:
                koord_lista.append(f"{df.loc[idx, 'lon']},{df.loc[idx, 'lat']}")
            koord_str = ";".join(koord_lista)

            izvori_str = ";".join(str(x) for x in izvori)
            odredista_str = ";".join(str(x) for x in odredista)

            url = (
                f"https://router.project-osrm.org/table/v1/driving/{koord_str}"
                f"?sources={izvori_str}&destinations={odredista_str}"
                f"&annotations=distance,duration"
            )

            uspjeh = False
            try:
                odgovor = requests.get(url, timeout=30)
                odgovor.raise_for_status()
                podaci = odgovor.json()

                if podaci.get("code") == "Ok":
                    udaljenosti = podaci["distances"]  # u metrima
                    vremena = podaci["durations"]      # u sekundama

                    for r in range(len(blok_i)):
                        for c in range(len(blok_j)):
                            a = blok_i[r]
                            b = blok_j[c]
                            if a != b:
                                d_m = udaljenosti[r][c]
                                t_s = vremena[r][c]
                                if d_m is not None and t_s is not None:
                                    matrica_km[a, b] = round(d_m / 1000.0, 2)
                                    matrica_min[a, b] = round(t_s / 60.0, 1)
                                else:
                                    km, min_v = izracunaj_udaljenost_i_vrijeme(
                                        df.loc[a, "lat"], df.loc[a, "lon"],
                                        df.loc[b, "lat"], df.loc[b, "lon"]
                                    )
                                    matrica_km[a, b] = km
                                    matrica_min[a, b] = min_v
                    uspjeh = True
            except Exception as e:
                print(f"OSRM greska za blok ({i}:{kraj_i}, {j}:{kraj_j}), koristim Haversine: {e}")

            if not uspjeh:
                for a in blok_i:
                    for b in blok_j:
                        if a != b:
                            km, min_v = izracunaj_udaljenost_i_vrijeme(
                                df.loc[a, "lat"], df.loc[a, "lon"],
                                df.loc[b, "lat"], df.loc[b, "lon"]
                            )
                            matrica_km[a, b] = km
                            matrica_min[a, b] = min_v

            time.sleep(0.5)  # kratka pauza da ne preopteretimo javni OSRM server

    return matrica_km, matrica_min

#Svakom marketu dodjeljuje narudžbu u kilogramima, radno vrijeme prijema robe, trajanje istovara i oznaku da li mu može prići veliki šleper (pristup_sleper), pravi spisak dostupnih malih i velikih kamiona (vozila.csv)
def pripremi_instancu(folder, je_velika=False):
    df = pd.read_csv(os.path.join(folder, "lokacije.csv"))

    # Fiksni seed osigurava da svaki put dobijemo iste brojeve (ponovljivost)
    random.seed(42 if not je_velika else 100)

    potraznje = []
    tw_od = []
    tw_do = []
    servis = []
    pristup_sleper = []

    # Radni dan pocinje u 07:00 (0 min). Traje 10h (600 min) za Sarajevo, 14h (840 min) za BiH
    kraj_dana = 600 if not je_velika else 840

    for idx, red in df.iterrows():
        if red["tip"] == "depot":
            # Skladiste nema potraznju i otvoreno je cijeli dan
            potraznje.append(0)
            tw_od.append(0)
            tw_do.append(kraj_dana)
            servis.append(0)
            pristup_sleper.append(1)
        else:
            # 1. Kolicina robe koju market narucuje (u kg)
            kg = random.randint(300, 1800) if not je_velika else random.randint(500, 2500)
            potraznje.append(kg)

            # 2. Vremenski prozor prijema robe (npr. od 08:00 do 12:00)
            pocetak = random.choice([0, 60, 120, 180, 240, 300])
            sirina_prozora = random.choice([180, 240, 300])
            kraj = min(pocetak + sirina_prozora, kraj_dana - 30)
            tw_od.append(pocetak)
            tw_do.append(kraj)

            # 3. Vrijeme istovara: 15 min osnovno + 10 min po toni robe
            istovar = int(15 + round((kg / 1000.0) * 10))
            servis.append(istovar)

            # 4. Pristup za sleper: 1 = moze sleper, 0 = uska ulica (samo mali kamion)
            naziv = str(red["naziv"]).lower()
            if "amko" in naziv or "mini" in naziv:
                pristup_sleper.append(0)  # manji gradski objekti nemaju pristup za sleper
            else:
                pristup_sleper.append(random.choice([0, 1, 1, 1]))  # ~75% vecih marketa prima sleper

    df["potraznja_kg"] = potraznje
    df["tw_od_min"] = tw_od
    df["tw_do_min"] = tw_do
    df["servis_min"] = servis
    df["pristup_sleper"] = pristup_sleper

    df.to_csv(os.path.join(folder, "marketi_hvrptw.csv"), index=False, encoding="utf-8")

    # Pravimo tabelu sa dva tipa vozila (heterogena flota)
    vozila = pd.DataFrame([
        {
            "tip_vozila": "Mali_Kamion",
            "naziv": "Dostavni kamion (3.5t)",
            "kapacitet_kg": 3500,
            "fiksni_trosak_km": 80.0,
            "cijena_po_km": 0.75,
            "zahtijeva_pristup_sleper": 0,
            "broj_dostupnih": 6 if not je_velika else 30 # a bilo 15
        },
        {
            "tip_vozila": "Veliki_Kamion",
            "naziv": "Veliki kamion / Sleper (12t)",
            "kapacitet_kg": 12000,
            "fiksni_trosak_km": 180.0,
            "cijena_po_km": 1.35,
            "zahtijeva_pristup_sleper": 1,
            "broj_dostupnih": 4 if not je_velika else 20 # a bilo 12
        }
    ])
    vozila.to_csv(os.path.join(folder, "vozila.csv"), index=False, encoding="utf-8")

    # Racunamo i spremamo matrice udaljenosti i vremena
    matrica_km, matrica_min = napravi_matrice(df)
    np.save(os.path.join(folder, "udaljenosti_km.npy"), matrica_km)
    np.save(os.path.join(folder, "vremena_min.npy"), matrica_min)
    print(f"Spremno: {folder} ({len(df)-1} marketa, ukupno {sum(potraznje)} kg robe)")

#glavni blok
if __name__ == "__main__":
    pripremi_instancu("data/bih_mala", je_velika=False)
    pripremi_instancu("data/bih_velika", je_velika=True)