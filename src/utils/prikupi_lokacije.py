import requests
import pandas as pd
import os
import time

#Ovaj fajl služi za prikupljanje stvarnih geografskih lokacija marketa u Sarajevu i širom Bosne i Hercegovine putem besplatnog Photon API-ja
PHOTON_URL = "https://photon.komoot.io/api/"

#Šalje listu pojmova za pretragu (npr. "Bingo Sarajevo") i vraća DataFrame sa jedinstvenim pronađenim marketima unutar zadatog geografskog okvira
def dohvati_markete_photon(upiti, opis, min_lat=42.5, max_lat=45.3, min_lon=15.7, max_lon=19.7):
    print(f"Preuzimanje podataka za: {opis}...")
    headers = {"User-Agent": "PMF-UNSA-AI-Projekat/1.0"}
    lokacije = []
    vidjene_koordinate = set()

    for pojam in upiti:
        params = {
            "q": pojam,
            "lat": 43.8563,  # fokus na Sarajevo / BiH
            "lon": 18.4131,
            "limit": 50
        }
        response = requests.get(PHOTON_URL, params=params, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()

        #petlja kroz rezultate
        for feat in data.get("features", []):
            props = feat.get("properties", {})
            coords = feat.get("geometry", {}).get("coordinates", [])
            if len(coords) < 2:
                continue

            lon, lat = coords[0], coords[1]
            drzava = props.get("countrycode", "")

            # Filtriramo da lokacija bude unutar BiH (BA) i zadanog okvira
            if drzava == "BA" and (min_lat <= lat <= max_lat) and (min_lon <= lon <= max_lon):
                naziv = props.get("name")
                if not naziv:
                    continue
                kljuc = (round(lat, 4), round(lon, 4))
                if kljuc not in vidjene_koordinate:
                    vidjene_koordinate.add(kljuc)
                    lokacije.append({
                        "naziv": naziv,
                        "lat": round(lat, 6),
                        "lon": round(lon, 6),
                        "grad": props.get("city") or props.get("county") or "Nepoznato",
                        "ulica": props.get("street", "")
                    })
        time.sleep(0.5) #čeka pola sekunde prije sljedećeg upita

    return pd.DataFrame(lokacije)

#Pravi dva skupa lokacija i snima ih u CSV fajlove
def main():
    # 1. MANJA INSTANCA: Sarajevo (25 stvarnih marketa unutar Sarajeva)
    upiti_sa = [
        "Bingo Sarajevo",
        "Konzum Sarajevo",
        "Amko Sarajevo",
        "Mercator Sarajevo",
        "Robot Sarajevo"
    ]
    df_sa = dohvati_markete_photon(
        upiti_sa,
        "Sarajevo (mala instanca)",
        min_lat=43.78, max_lat=43.92, min_lon=18.25, max_lon=18.48
    )

    df_sa_uzorak = df_sa.head(25).copy()
    depot_sa = pd.DataFrame([{
        "id": 0,
        "tip": "depot",
        "naziv": "Distributivni centar Rajlovac",
        "lat": 43.868500,
        "lon": 18.316800,
        "grad": "Sarajevo",
        "ulica": "Rajlovačka cesta"
    }])

    df_sa_uzorak.insert(0, "id", range(1, len(df_sa_uzorak) + 1))
    df_sa_uzorak.insert(1, "tip", "market")
    df_mala = pd.concat([depot_sa, df_sa_uzorak], ignore_index=True)

    os.makedirs("data/bih_mala", exist_ok=True)
    df_mala.to_csv("data/bih_mala/lokacije.csv", index=False, encoding="utf-8")
    print(f"Sacuvano {len(df_mala)-1} marketa + depot u data/bih_mala/lokacije.csv")

    # 2. VECA INSTANCA: Cijela BiH (110 stvarnih marketa sirom BiH)
    upiti_bih = [
        "Bingo", "Konzum", "Amko", "Robot", "Mercator", "Tropic",
        "Bingo Tuzla", "Bingo Mostar", "Bingo Zenica", "Bingo Banja Luka",
        "Konzum Mostar", "Konzum Tuzla", "Tropic Banja Luka", "Robot Mostar"
    ]
    df_bih = dohvati_markete_photon(upiti_bih, "Bosna i Hercegovina (velika instanca)")

    df_bih_uzorak = df_bih.head(110).copy()
    depot_bih = pd.DataFrame([{
        "id": 0,
        "tip": "depot",
        "naziv": "Centralni distributivni centar Sarajevo (Rajlovac)",
        "lat": 43.868500,
        "lon": 18.316800,
        "grad": "Sarajevo",
        "ulica": "Rajlovačka cesta"
    }])

    df_bih_uzorak.insert(0, "id", range(1, len(df_bih_uzorak) + 1))
    df_bih_uzorak.insert(1, "tip", "market")
    df_velika = pd.concat([depot_bih, df_bih_uzorak], ignore_index=True)

    os.makedirs("data/bih_velika", exist_ok=True)
    df_velika.to_csv("data/bih_velika/lokacije.csv", index=False, encoding="utf-8")
    print(f"Sacuvano {len(df_velika)-1} marketa + depot u data/bih_velika/lokacije.csv")

if __name__ == "__main__":
    main()