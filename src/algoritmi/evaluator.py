import os
import numpy as np
import pandas as pd

#otvara sva 4 fajla iz foldera i vraca ih programu da ih moze koristiti
def ucitaj_instancu(folder):
    """Ucitava markete, vozila i matrice udaljenosti i vremena iz zadatog foldera."""
    marketi = pd.read_csv(os.path.join(folder, "marketi_hvrptw.csv"))
    vozila = pd.read_csv(os.path.join(folder, "vozila.csv"))
    matrica_km = np.load(os.path.join(folder, "udaljenosti_km.npy"))
    matrica_min = np.load(os.path.join(folder, "vremena_min.npy"))
    return marketi, vozila, matrica_km, matrica_min

#simulacija rute: za svako vozilo simulira kretanje od skladišta 0, sabira teret u kilogramima, prati satnicu dolaska i čekanja ispred marketa, sabira kilometre i na kraju vraća vozilo u skladište.
def ocijeni_rjesenje(rjesenje, marketi, vozila, matrica_km, matrica_min, kazna_po_gresci=10000.0):
    """
    Provjerava sva HVRPTW ogranicenja i racuna ukupni trosak u KM.
    Ako rjesenje krsi neko ogranicenje, vraca dopustivo=False, listu tacnih gresaka
    i uvecani trosak (sa kaznom) kako bi ga algoritam mogao izbjegavati.
    """
    greske = []
    ukupni_trosak = 0.0
    ukupno_km = 0.0

    # Mapa tipa vozila -> podaci o vozilu
    mapa_vozila = vozila.set_index("tip_vozila").to_dict("index")
    iskoristena_vozila = {tip: 0 for tip in mapa_vozila}

    posjeceni_marketi = []
    kraj_rada_skladista = float(marketi.loc[0, "tw_do_min"])

    for r_idx, ruta in enumerate(rjesenje):
        tip = ruta["tip_vozila"]
        lista_marketa = ruta["marketi"]

        # Prazna ruta se preskace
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

        # Dodajemo fiksni trosak izlaska vozila iz garaze
        ukupni_trosak += float(info_vozila["fiksni_trosak_km"])

        trenutni_cvor = 0  # krecemo iz distributivnog centra (id = 0)
        trenutno_vrijeme = 0.0
        trenutni_teret = 0

        for m_id in lista_marketa:
            posjeceni_marketi.append(m_id)
            m_podaci = marketi.loc[m_id]

            # 2. Provjera zabrane pristupa za veliki kamion
            if info_vozila["zahtijeva_pristup_sleper"] == 1 and int(m_podaci["pristup_sleper"]) == 0:
                greske.append(
                    f"Ruta {r_idx + 1}: {tip} ne smije prici marketu ID {m_id} ({m_podaci['naziv']})."
                )

            # 3. Provjera kapaciteta vozila
            trenutni_teret += int(m_podaci["potraznja_kg"])
            if trenutni_teret > info_vozila["kapacitet_kg"]:
                greske.append(
                    f"Ruta {r_idx + 1}: prekoracen kapacitet za {tip} ({trenutni_teret} kg > {info_vozila['kapacitet_kg']} kg)."
                )

            # 4. Vožnja do marketa i provjera vremenskog prozora
            km_dionica = float(matrica_km[trenutni_cvor, m_id])
            min_dionica = float(matrica_min[trenutni_cvor, m_id])

            ukupno_km += km_dionica
            ukupni_trosak += km_dionica * float(info_vozila["cijena_po_km"])

            dolazak = trenutno_vrijeme + min_dionica
            tw_od = float(m_podaci["tw_od_min"])
            tw_do = float(m_podaci["tw_do_min"])

            # Ako vozilo stigne ranije, ceka otvaranje vremenskog prozora
            pocetak_istovara = max(dolazak, tw_od)

            if pocetak_istovara > tw_do:
                greske.append(
                    f"Ruta {r_idx + 1}: kasnjenje u market ID {m_id} (dolazak {round(dolazak, 1)} min > kraj prozora {tw_do} min)."
                )

            # Dodajemo vrijeme istovara robe
            trenutno_vrijeme = pocetak_istovara + float(m_podaci["servis_min"])
            trenutni_cvor = m_id

        # 5. Povratak vozila nazad u distributivni centar (id = 0)
        km_povratak = float(matrica_km[trenutni_cvor, 0])
        min_povratak = float(matrica_min[trenutni_cvor, 0])

        ukupno_km += km_povratak
        ukupni_trosak += km_povratak * float(info_vozila["cijena_po_km"])
        povratak_vrijeme = trenutno_vrijeme + min_povratak

        if povratak_vrijeme > kraj_rada_skladista:
            greske.append(
                f"Ruta {r_idx + 1}: povratak u skladiste nakon radnog vremena ({round(povratak_vrijeme, 1)} min > {kraj_rada_skladista} min)."
            )

    # 6. Provjera da li je svaki market posjecen tacno jednom
    svi_marketi = set(range(1, len(marketi)))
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

#radi, ispisat ce false jer smo stavili namjerno 3 marketa u jedan mali kamion, uhvatio je prekoracenje za kg i preskocene markete od 4 do 25