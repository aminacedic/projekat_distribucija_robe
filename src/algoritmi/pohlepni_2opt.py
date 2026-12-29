import random
from evaluator import ucitaj_instancu, ocijeni_rjesenje

#Pomoćna funkcija koja provjerava može li trenutno vozilo kao sljedeći korak obići određeni market bez kršenja pravila. Vraća tuple (True/False, novo_vrijeme_zavrsetka)
def moze_dodati_na_rutu(trenutni_cvor, trenutno_vrijeme, trenutni_teret, market_id, info_vozila, marketi, matrica_min, kraj_dana):
    m = marketi.loc[market_id] #uzima red sa podacima tog marketa

    # 1. Provjera pristupa za veliki kamion; ako vozilo zahtijeva pristup za šleper (1), a market nema pristup (0), vraća (False, None)
    if info_vozila["zahtijeva_pristup_sleper"] == 1 and int(m["pristup_sleper"]) == 0:
        return False, None

    # 2. Provjera kapaciteta vozila; ako bi dodavanje potražnje tog marketa prešlo kapacitet vozila, vraća (False, None)
    if trenutni_teret + int(m["potraznja_kg"]) > info_vozila["kapacitet_kg"]:
        return False, None

    # 3. Provjera vremenskog prozora marketa i povratka u skladiste
    voznja_do = float(matrica_min[trenutni_cvor, market_id])
    dolazak = trenutno_vrijeme + voznja_do
    pocetak_istovara = max(dolazak, float(m["tw_od_min"]))

    if pocetak_istovara > float(m["tw_do_min"]):
        return False, None

    zavrsetak_istovara = pocetak_istovara + float(m["servis_min"])
    povratak_u_depot = zavrsetak_istovara + float(matrica_min[market_id, 0])

    if povratak_u_depot > kraj_dana:
        return False, None

    return True, zavrsetak_istovara #ako su sve provjere prosle ovo vraca

#Uzima jednu već napravljenu rutu i pokušava je skratiti obrćanjem redoslijeda pod-dijela rute
def poboljsaj_2opt(ruta, marketi, vozila, matrica_km, matrica_min): #Ako ruta ima manje od 3 marketa, nema smisla obrtati segmente pa je odmah vraća
    marketi_rute = ruta["marketi"]
    if len(marketi_rute) < 3:
        return ruta

    najbolja_lista = list(marketi_rute)
    poboljsano = True

    while poboljsano:
        poboljsano = False
        for i in range(len(najbolja_lista) - 1):
            for j in range(i + 2, len(najbolja_lista) + 1):
                # Okrecemo segment izmedju i i j
                kandidat_lista = najbolja_lista[:i] + najbolja_lista[i:j][::-1] + najbolja_lista[j:]

                # Provjeravamo da li je skracena ruta i dalje dopustiva i jeftinija
                stara_ruta = [{"tip_vozila": ruta["tip_vozila"], "marketi": najbolja_lista}]
                nova_ruta = [{"tip_vozila": ruta["tip_vozila"], "marketi": kandidat_lista}]

                # Ovdje gledamo samo trosak i dopustivost same rute (ignorisuci neobiđene markete)
                ocjena_stara = ocijeni_pojedinacnu_rutu(stara_ruta[0], marketi, vozila, matrica_km, matrica_min)
                ocjena_nova = ocijeni_pojedinacnu_rutu(nova_ruta[0], marketi, vozila, matrica_km, matrica_min)

                if ocjena_nova is not None and ocjena_nova < ocjena_stara:
                    najbolja_lista = kandidat_lista
                    poboljsano = True

    return {"tip_vozila": ruta["tip_vozila"], "marketi": najbolja_lista}

#Slična je funkciji ocijeni_rjesenje iz evaluatora, ali radi samo za jednu rutu (ignoriše ostale markete i broj vozila)
def ocijeni_pojedinacnu_rutu(ruta, marketi, vozila, matrica_km, matrica_min):
    mapa_vozila = vozila.set_index("tip_vozila").to_dict("index")
    info = mapa_vozila[ruta["tip_vozila"]]
    kraj_dana = float(marketi.loc[0, "tw_do_min"])

    cvor = 0
    vrijeme = 0.0
    teret = 0
    trosak = float(info["fiksni_trosak_km"])

    for m_id in ruta["marketi"]:
        ok, novo_vrijeme = moze_dodati_na_rutu(cvor, vrijeme, teret, m_id, info, marketi, matrica_min, kraj_dana)
        if not ok:
            return None
        teret += int(marketi.loc[m_id, "potraznja_kg"])
        trosak += float(matrica_km[cvor, m_id]) * float(info["cijena_po_km"])
        vrijeme = novo_vrijeme
        cvor = m_id

    trosak += float(matrica_km[cvor, 0]) * float(info["cijena_po_km"])
    return round(trosak, 2)

#Glavni algoritam koji spaja sve u kompletno rješenje
def rijesi_pohlepno_2opt(marketi, vozila, matrica_km, matrica_min, seed=42):
    random.seed(seed)
    neposjeceni = set(range(1, len(marketi)))
    kraj_dana = float(marketi.loc[0, "tw_do_min"])
    rjesenje = []

    # Pravimo listu svih pojedinacnih dostupnih vozila (prvo veca, pa manja)
    flota = []
    for _, v in vozila.sort_values(by="kapacitet_kg", ascending=False).iterrows():
        for _ in range(int(v["broj_dostupnih"])):
            flota.append(v.to_dict())

    for info_vozila in flota:
        if not neposjeceni:
            break

        trenutni_cvor = 0
        trenutno_vrijeme = 0.0
        trenutni_teret = 0
        ruta_marketi = []

        while neposjeceni:
            kandidati = []
            for m_id in neposjeceni:
                ok, novo_vrijeme = moze_dodati_na_rutu(
                    trenutni_cvor, trenutno_vrijeme, trenutni_teret,
                    m_id, info_vozila, marketi, matrica_min, kraj_dana
                )
                if ok:
                    udaljenost = float(matrica_km[trenutni_cvor, m_id])
                    kandidati.append((udaljenost, m_id, novo_vrijeme))

            if not kandidati:
                break #Ako nijedan preostali market ne može stati ili stići (not kandidati), zatvara rutu tog vozila

            # Sortiramo kandidate po udaljenosti; uzimamo jedan od 2 najbliza
            kandidati.sort(key=lambda x: x[0])
            izbor = random.choice(kandidati[:min(2, len(kandidati))])

            _, odabrani_id, novo_vrijeme = izbor
            ruta_marketi.append(odabrani_id)
            neposjeceni.remove(odabrani_id)
            trenutni_teret += int(marketi.loc[odabrani_id, "potraznja_kg"])
            trenutno_vrijeme = novo_vrijeme
            trenutni_cvor = odabrani_id #Dodaje odabrani market u rutu, uklanja ga iz neposjeceni i ažurira teret, vrijeme i trenutni čvor

        if ruta_marketi:
            ruta = {"tip_vozila": info_vozila["tip_vozila"], "marketi": ruta_marketi}
            ruta = poboljsaj_2opt(ruta, marketi, vozila, matrica_km, matrica_min)
            rjesenje.append(ruta) #Kada vozilo završi rutu (i ako ruta nije prazna), poziva poboljsaj_2opt da je pokuša skratiti i dodaje je u rjesenje

    # Ako je ostalo neposjecenih marketa (npr. ponestalo vozila), dodajemo ih na prvu rutu da ih evaluator kazni
    if neposjeceni and rjesenje:
        rjesenje[0]["marketi"].extend(list(neposjeceni))

    return rjesenje


if __name__ == "__main__": #testni blok
    for instanca in ["data/bih_mala", "data/bih_velika"]:
        marketi, vozila, m_km, m_min = ucitaj_instancu(instanca)
        rjesenje = rijesi_pohlepno_2opt(marketi, vozila, m_km, m_min, seed=42)
        ocjena = ocijeni_rjesenje(rjesenje, marketi, vozila, m_km, m_min)

        print(f"=== REZULTAT POHLEPNI + 2-OPT ({instanca}) ===")
        print("Dopustivo:", ocjena["dopustivo"])
        print("Ukupni trosak (KM):", ocjena["stvarni_trosak_km"])
        print("Ukupno kilometara:", ocjena["ukupno_km"])
        print("Iskoristena vozila:", ocjena["iskoristena_vozila"])
        if ocjena["greske"]:
            print("Greske:", ocjena["greske"])
        print()