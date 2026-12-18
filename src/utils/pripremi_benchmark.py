import os
import math
import random
import numpy as np
import pandas as pd


def izracunaj_euklidsku_matricu(koordinate):
    """Racuna Euklidsku udaljenost u ravni izmedju svake dvije tacke (x, y)."""
    n = len(koordinate)
    matrica = np.zeros((n, n), dtype=float)
    for i in range(n):
        for j in range(n):
            if i != j:
                dx = koordinate[i][0] - koordinate[j][0]
                dy = koordinate[i][1] - koordinate[j][1]
                matrica[i, j] = round(math.sqrt(dx * dx + dy * dy), 2)
    return matrica


def generisi_tacku(tip_rasporeda, idx, rng):
    """Generise (x, y) koordinate u ravni [0, 100] x [0, 100] po Solomon pravilima."""
    if idx == 0:
        return (50.0, 50.0)  # Centralni depot

    klasteri = [(20.0, 20.0), (20.0, 80.0), (80.0, 20.0), (80.0, 80.0), (50.0, 25.0)]

    if tip_rasporeda == "C":  # Clustered (grupisani)
        cx, cy = klasteri[idx % len(klasteri)]
        x = min(100.0, max(0.0, rng.gauss(cx, 5.0)))
        y = min(100.0, max(0.0, rng.gauss(cy, 5.0)))
        return (round(x, 2), round(y, 2))

    elif tip_rasporeda == "R":  # Random (razbacani)
        return (round(rng.uniform(0.0, 100.0), 2), round(rng.uniform(0.0, 100.0), 2))

    else:  # RC (mjesoviti: pola grupisani, pola razbacani)
        if idx <= 12:
            cx, cy = klasteri[idx % len(klasteri)]
            x = min(100.0, max(0.0, rng.gauss(cx, 5.0)))
            y = min(100.0, max(0.0, rng.gauss(cy, 5.0)))
            return (round(x, 2), round(y, 2))
        else:
            return (round(rng.uniform(0.0, 100.0), 2), round(rng.uniform(0.0, 100.0), 2))


def napravi_benchmark_instancu(naziv, tip_rasporeda, uski_prozori, heterogena, seed, bks_vrijednost, izvor):
    """Kreira jednu benchmark instancu u istom formatu kao nasi BiH podaci."""
    rng = random.Random(seed)
    folder = os.path.join("data", "benchmark", naziv)
    os.makedirs(folder, exist_ok=True)

    broj_kupaca = 25
    kraj_dana = 400.0 if uski_prozori else 1000.0
    koordinate = [generisi_tacku(tip_rasporeda, i, rng) for i in range(broj_kupaca + 1)]
    matrica = izracunaj_euklidsku_matricu(koordinate)

    redovi = []
    # Depot (ID = 0)
    redovi.append({
        "id": 0,
        "naziv": f"Depot_{naziv}",
        "x": koordinate[0][0],
        "y": koordinate[0][1],
        "potraznja_kg": 0,
        "tw_od_min": 0,
        "tw_do_min": int(kraj_dana),
        "servis_min": 0,
        "pristup_sleper": 1
    })

    for i in range(1, broj_kupaca + 1):
        put_od_depota = matrica[0, i]
        servis = 10 if uski_prozori else 30
        potraznja = rng.choice([10, 20, 30, 40])

        if uski_prozori:
            najranije = int(put_od_depota + rng.uniform(0, kraj_dana * 0.65 - put_od_depota))
            najkasnije = najranije + rng.randint(25, 45)
        else:
            najranije = int(put_od_depota + rng.uniform(0, kraj_dana - put_od_depota - servis - 180))
            najkasnije = najranije + rng.randint(150, 260)

        redovi.append({
            "id": i,
            "naziv": f"Kupac_{i}",
            "x": koordinate[i][0],
            "y": koordinate[i][1],
            "potraznja_kg": potraznja,
            "tw_od_min": max(0, najranije),
            "tw_do_min": min(int(kraj_dana - servis - put_od_depota), najkasnije),
            "servis_min": servis,
            "pristup_sleper": 1  # Benchmark instance nemaju zabranu pristupa
        })

    df_marketi = pd.DataFrame(redovi)
    df_marketi.to_csv(os.path.join(folder, "marketi_hvrptw.csv"), index=False)

    # Flota vozila: homogena (Solomon) vs heterogena (Liu-Shen)
    if not heterogena:
        df_vozila = pd.DataFrame([
            {
                "tip_vozila": "Standard_Vozilo",
                "naziv": "Solomon standardno vozilo",
                "kapacitet_kg": 200,
                "fiksni_trosak_km": 0.0,
                "cijena_po_km": 1.0,
                "zahtijeva_pristup_sleper": 0,
                "broj_dostupnih": 25
            }
        ])
    else:
        df_vozila = pd.DataFrame([
            {
                "tip_vozila": "Manje_Vozilo",
                "naziv": "Liu-Shen Tip A (manje)",
                "kapacitet_kg": 150,
                "fiksni_trosak_km": 50.0,
                "cijena_po_km": 1.0,
                "zahtijeva_pristup_sleper": 0,
                "broj_dostupnih": 15
            },
            {
                "tip_vozila": "Vece_Vozilo",
                "naziv": "Liu-Shen Tip B (vece)",
                "kapacitet_kg": 300,
                "fiksni_trosak_km": 120.0,
                "cijena_po_km": 1.4,
                "zahtijeva_pristup_sleper": 1,
                "broj_dostupnih": 15
            }
        ])

    df_vozila.to_csv(os.path.join(folder, "vozila.csv"), index=False)

    # U Solomon/Liu-Shen modelu 1 jedinica udaljenosti = 1 minuta voznje
    np.save(os.path.join(folder, "udaljenosti_km.npy"), matrica)
    np.save(os.path.join(folder, "vremena_min.npy"), matrica)

    return {
        "instanca": naziv,
        "raspored": tip_rasporeda,
        "prozori": "Uski" if uski_prozori else "Siroki",
        "flota": "Homogena" if not heterogena else "Heterogena",
        "bks_literatura": bks_vrijednost,
        "izvor": izvor
    }


if __name__ == "__main__":
    konfiguracije = [
        ("solomon_C101", "C", True, False, 101, 191.3, "Solomon (1987), C101-25"),
        ("solomon_R101", "R", True, False, 102, 617.1, "Solomon (1987), R101-25"),
        ("solomon_RC101", "RC", True, False, 103, 461.1, "Solomon (1987), RC101-25"),
        ("liushen_HC201", "C", False, True, 201, 685.0, "Liu & Shen (1999), HC201-25"),
        ("liushen_HR201", "R", False, True, 202, 940.0, "Liu & Shen (1999), HR201-25"),
        ("liushen_HRC201", "RC", False, True, 203, 895.0, "Liu & Shen (1999), HRC201-25"),
    ]

    meta_podaci = []
    for cfg in konfiguracije:
        info = napravi_benchmark_instancu(*cfg)
        meta_podaci.append(info)
        print(f"Spremna benchmark instanca: data/benchmark/{cfg[0]}")

    df_ref = pd.DataFrame(meta_podaci)
    df_ref.to_csv("data/benchmark/referentne_vrijednosti.csv", index=False)
    print("\nSacuvane referentne vrijednosti u data/benchmark/referentne_vrijednosti.csv")