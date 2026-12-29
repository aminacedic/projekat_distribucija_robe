import os
import math
import numpy as np
import pandas as pd

#Čita jedan originalni Solomon .txt fajl i iz njega izvlači čvorove, kapacitet i matrice
def ucitaj_solomon_txt(putanja_txt, broj_kupaca):
    f = open(putanja_txt, "r", encoding="utf-8")
    linije = f.readlines()
    f.close()

    # linija 5 (i=4):u Solomon formatu ovdje pišu broj vozila i kapacitet; skript uzima drugi broj (dijelovi_flote[1]) kao kapacitet
    dijelovi_flote = linije[4].split()
    kapacitet = int(dijelovi_flote[1])

    # Od 10. linije (i=9):preskače zaglavlje i čita depo (id == 0) plus prvih broj_kupaca kupaca. Preskače prazne linije
    redovi = []
    i = 9
    while i < len(linije) and len(redovi) < broj_kupaca + 1:
        linija = linije[i].strip()
        if linija != "":
            d = linija.split()
            id_cvora = int(d[0])
            if id_cvora == 0:
                ime = "Depo"
            else:
                ime = "Kupac_" + d[0]

            redovi.append({
                "id": id_cvora,
                "naziv": ime,
                "lon": float(d[1]),
                "lat": float(d[2]),
                "potraznja_kg": int(d[3]),
                "tw_od_min": float(d[4]),
                "tw_do_min": float(d[5]),
                "servis_min": float(d[6]),
                "pristup_sleper": 1
            })
        i = i + 1

    # Euklidska udaljenost u ravni (1 jedinica udaljenosti = 1 minuta voznje)
    n = len(redovi)
    udaljenosti = np.zeros((n, n))
    for a in range(n):
        for b in range(n):
            dx = redovi[a]["lon"] - redovi[b]["lon"]
            dy = redovi[a]["lat"] - redovi[b]["lat"]
            udaljenosti[a][b] = math.sqrt(dx * dx + dy * dy)

    vremena = udaljenosti.copy()
    tabela_marketa = pd.DataFrame(redovi)
    return tabela_marketa, kapacitet, udaljenosti, vremena

#Pomoćna funkcija koja pravi folder data/benchmark/<naziv_foldera> (ako ne postoji) i u njega snima sva 4 potrebna fajla
def sacuvaj_instancu(naziv_foldera, tabela_marketa, tabela_vozila, udaljenosti, vremena):
    folder = os.path.join("data", "benchmark", naziv_foldera)
    os.makedirs(folder, exist_ok=True)

    tabela_marketa.to_csv(os.path.join(folder, "marketi_hvrptw.csv"), index=False)
    tabela_vozila.to_csv(os.path.join(folder, "vozila.csv"), index=False)
    np.save(os.path.join(folder, "udaljenosti_km.npy"), udaljenosti)
    np.save(os.path.join(folder, "vremena_min.npy"), vremena)
    print("Sacuvano:", folder) #Na kraju ispisuje potvrdu "Sacuvano:" sa putanjom

#Obrađuje svih 6 benchmark instanci iz foldera data/benchmark/original, koristeći prvih 25 kupaca (broj_kupaca = 25)
def napravi_sve_benchmarke():
    original_folder = os.path.join("data", "benchmark", "original")
    broj_kupaca = 25

    # 1. Solomon instance (1 tip vozila, fiksni trosak = 0, cijena po km = 1, bez zabrane pristupa)
    solomon_fajlovi = [
        ("solomon_C101", "C101.txt"),
        ("solomon_R101", "R101.txt"),
        ("solomon_RC101", "RC101.txt")
    ]

    for naziv, fajl in solomon_fajlovi:
        putanja = os.path.join(original_folder, fajl)
        marketa, kap, dist, vrij = ucitaj_solomon_txt(putanja, broj_kupaca)

        vozila = pd.DataFrame([
            {
                "tip_vozila": "Standard",
                "kapacitet_kg": kap,
                "fiksni_trosak_km": 0.0,
                "cijena_po_km": 1.0,
                "broj_dostupnih": broj_kupaca,
                "zahtijeva_pristup_sleper": 0
            }
        ])
        sacuvaj_instancu(naziv, marketa, vozila, dist, vrij)

    # 2. Heterogena flota (originalne C201, R201, RC201 koordinate + 3 tipa vozila)
    heterogene_fajlovi = [
        ("liushen_HC201", "C201.txt"),
        ("liushen_HR201", "R201.txt"),
        ("liushen_HRC201", "RC201.txt")
    ]

    for naziv, fajl in heterogene_fajlovi:
        putanja = os.path.join(original_folder, fajl)
        marketa, kap, dist, vrij = ucitaj_solomon_txt(putanja, broj_kupaca)

        vozila = pd.DataFrame([
            {
                "tip_vozila": "Mali",
                "kapacitet_kg": 100,
                "fiksni_trosak_km": 100.0,
                "cijena_po_km": 1.0,
                "broj_dostupnih": broj_kupaca,
                "zahtijeva_pristup_sleper": 0
            },
            {
                "tip_vozila": "Srednji",
                "kapacitet_kg": 200,
                "fiksni_trosak_km": 180.0,
                "cijena_po_km": 1.0,
                "broj_dostupnih": broj_kupaca,
                "zahtijeva_pristup_sleper": 0
            },
            {
                "tip_vozila": "Veliki",
                "kapacitet_kg": kap,
                "fiksni_trosak_km": 300.0,
                "cijena_po_km": 1.0,
                "broj_dostupnih": broj_kupaca,
                "zahtijeva_pristup_sleper": 0
            }
        ])
        sacuvaj_instancu(naziv, marketa, vozila, dist, vrij)

#glavni blok
if __name__ == "__main__":
    napravi_sve_benchmarke()