import os
import math
import random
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

# Prolazi kroz sve parove marketa duplom for petljom i puni dvije tablice (NxN) — jednu sa kilometrima, drugu sa minutama, ih sprema u .npy fajlove da ih algoritmi mogu brzo čitati
def napravi_matrice(df):
    #Pravi dvije kvadratne matrice (NxN): udaljenosti u km i vremena u minutama.
    n = len(df)
    matrica_km = np.zeros((n, n))
    matrica_min = np.zeros((n, n))

    for i in range(n):
        for j in range(n):
            if i != j:
                km, min_voznje = izracunaj_udaljenost_i_vrijeme(
                    df.loc[i, "lat"], df.loc[i, "lon"],
                    df.loc[j, "lat"], df.loc[j, "lon"]
                )
                matrica_km[i, j] = km
                matrica_min[i, j] = min_voznje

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