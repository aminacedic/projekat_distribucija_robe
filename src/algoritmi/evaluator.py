import os
import numpy as np
import pandas as pd


def ucitaj_instancu(folder):
    """Ucitava markete, vozila i matrice udaljenosti i vremena iz zadatog foldera."""
    marketi = pd.read_csv(os.path.join(folder, "marketi_hvrptw.csv"))
    vozila = pd.read_csv(os.path.join(folder, "vozila.csv"))
    matrica_km = np.load(os.path.join(folder, "udaljenosti_km.npy"))
    matrica_min = np.load(os.path.join(folder, "vremena_min.npy"))
    return marketi, vozila, matrica_km, matrica_min


def pripremi_podatke(marketi, vozila):
    """Jednom pretvara DataFrame u obicne liste/rjecnik radi brzeg racunanja."""
    m_podaci = (
        marketi["naziv"].tolist(),
        marketi["potraznja_kg"].astype(int).tolist(),
        marketi["tw_od_min"].astype(float).tolist(),
        marketi["tw_do_min"].astype(float).tolist(),
        marketi["servis_min"].astype(float).tolist(),
        marketi["pristup_sleper"].astype(int).tolist(),
    )
    mapa_vozila = {}
    for tip_v, kap, fiksni, cijena, br_d, req_p in zip(
        vozila["tip_vozila"], vozila["kapacitet_kg"], vozila["fiksni_trosak_km"],
        vozila["cijena_po_km"], vozila["broj_dostupnih"], vozila["zahtijeva_pristup_sleper"]
    ):
        mapa_vozila[tip_v] = {
            "kapacitet_kg": int(kap),
            "fiksni_trosak_km": float(fiksni),
            "cijena_po_km": float(cijena),
            "broj_dostupnih": int(br_d),
            "zahtijeva_pristup_sleper": int(req_p),
        }
    return m_podaci, mapa_vozila


def ocijeni_rjesenje(rjesenje, marketi, vozila, matrica_km, matrica_min, kazna_po_gresci=10000.0, kes=None):
    """
    Provjerava sva HVRPTW ogranicenja i racuna ukupni trosak u KM.
    Ako rjesenje krsi neko ogranicenje, vraca dopustivo=False, listu tacnih gresaka
    i uvecani trosak (sa kaznom) kako bi ga algoritam mogao izbjegavati.
    """
    greske = []
    ukupni_trosak = 0.0
    ukupno_km = 0.0

    if kes is None:
        m_podaci, mapa_vozila = pripremi_podatke(marketi, vozila)
    else:
        m_podaci, mapa_vozila = kes

    nazivi, potraznja, tw_od_lista, tw_do_lista, servis_lista, pristup_lista = m_podaci

    iskoristena_vozila = {tip: 0 for tip in mapa_vozila}
    posjeceni_marketi = []
    kraj_rada_skladista = tw_do_lista[0]

    for r_idx, ruta in enumerate(rjesenje):
        tip = ruta["tip_vozila"]
        lista_marketa = ruta["marketi"]

        if len(lista_marketa) == 0:
            continue

        if tip not in mapa_vozila:
            greske.append(f"Ruta {r_idx + 1}: nepoznat tip vozila '{tip}'.")
            continue

        info_vozila = mapa_vozila[tip]
        iskoristena_vozila[tip] += 1

        # 1. Provjera broja dostupnih vozila tog tipa
        if iskoristena_vozila[tip] > info_vozila["broj_dostupnih"]:
            greske.append(
                f"Prekoracen broj vozila tipa {tip} ({iskoristena_vozila[tip]}/{info_vozila['broj_dostupnih']})."
            )

        ukupni_trosak += info_vozila["fiksni_trosak_km"]
        cijena_km = info_vozila["cijena_po_km"]
        kapacitet = info_vozila["kapacitet_kg"]
        zahtijeva_pristup = info_vozila["zahtijeva_pristup_sleper"] == 1

        trenutni_cvor = 0
        trenutno_vrijeme = 0.0
        trenutni_teret = 0

        for m_id in lista_marketa:
            posjeceni_marketi.append(m_id)

            # 2. Provjera zabrane pristupa za veliki kamion
            if zahtijeva_pristup and pristup_lista[m_id] == 0:
                greske.append(
                    f"Ruta {r_idx + 1}: {tip} ne smije prici marketu ID {m_id} ({nazivi[m_id]})."
                )

            # 3. Provjera kapaciteta vozila
            trenutni_teret += potraznja[m_id]
            if trenutni_teret > kapacitet:
                greske.append(
                    f"Ruta {r_idx + 1}: prekoracen kapacitet za {tip} ({trenutni_teret} kg > {kapacitet} kg)."
                )

            # 4. Vožnja do marketa i provjera vremenskog prozora
            km_dionica = float(matrica_km[trenutni_cvor, m_id])
            min_dionica = float(matrica_min[trenutni_cvor, m_id])

            ukupno_km += km_dionica
            ukupni_trosak += km_dionica * cijena_km

            dolazak = trenutno_vrijeme + min_dionica
            tw_od = tw_od_lista[m_id]
            tw_do = tw_do_lista[m_id]

            pocetak_istovara = max(dolazak, tw_od)
            if pocetak_istovara > tw_do:
                greske.append(
                    f"Ruta {r_idx + 1}: kasnjenje u market ID {m_id} (dolazak {round(dolazak, 1)} min > kraj prozora {tw_do} min)."
                )

            trenutno_vrijeme = pocetak_istovara + servis_lista[m_id]
            trenutni_cvor = m_id

        # 5. Povratak vozila nazad u distributivni centar (id = 0)
        km_povratak = float(matrica_km[trenutni_cvor, 0])
        min_povratak = float(matrica_min[trenutni_cvor, 0])

        ukupno_km += km_povratak
        ukupni_trosak += km_povratak * cijena_km
        povratak_vrijeme = trenutno_vrijeme + min_povratak

        if povratak_vrijeme > kraj_rada_skladista:
            greske.append(
                f"Ruta {r_idx + 1}: povratak u skladiste nakon radnog vremena ({round(povratak_vrijeme, 1)} min > {kraj_rada_skladista} min)."
            )

    # 6. Provjera da li je svaki market posjecen tacno jednom
    svi_marketi = set(range(1, len(nazivi)))
    posjeceni_skup = set(posjeceni_marketi)

    nedostaju = svi_marketi - posjeceni_skup
    if nedostaju:
        greske.append(f"Nisu posjeceni marketi: {sorted(list(nedostaju))}")

    if len(posjeceni_marketi) != len(posjeceni_skup):
        greske.append("Neki marketi su posjeceni vise puta (duplikati u rutama).")

    dopustivo = len(greske) == 0
    trosak_sa_kaznom = ukupni_trosak + len(greske) * kazna_po_gresci

    return {
        "dopustivo": dopustivo,
        "stvarni_trosak_km": round(ukupni_trosak, 2),
        "trosak_sa_kaznom": round(trosak_sa_kaznom, 2),
        "ukupno_km": round(ukupno_km, 2),
        "iskoristena_vozila": iskoristena_vozila,
        "greske": greske
    }


# Kratki test da provjerimo da li evaluator radi ispravno
if __name__ == "__main__":
    marketi, vozila, m_km, m_min = ucitaj_instancu("data/bih_mala")
    probno_rjesenje = [
        {"tip_vozila": "Mali_Kamion", "marketi": [1, 2, 3]}
    ]
    rezultat = ocijeni_rjesenje(probno_rjesenje, marketi, vozila, m_km, m_min)
    print("Dopustivo:", rezultat["dopustivo"])
    print("Stvarni trosak (KM):", rezultat["stvarni_trosak_km"])
    print("Greske:", rezultat["greske"])