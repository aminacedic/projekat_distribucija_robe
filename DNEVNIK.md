## 16. 11. 2026.
1. KORAK: Prikupljanje i generisanje stvarnih podataka (1 manja 1 veca instanca) (3. tacka) (*File: prikupi_lokacije.py)

**Razmatrano:** Ne koristimo rucno kopiranje s Google Mapsa vec Overpass API (OpenStreetMap) jer je to besplatni servis gdje za 10 sekundi dobijemo 100% stvarne i tacne lokacije marketa u BiH gdje kada bi rucno ovo radili oduzelo bi nam cijeli dan i postoji vjerovatnoca da bismo napravili gresku dakle ovo je samo "precica".

**Sta je probano, a nije radilo?**
1. **Izostanak `User-Agent` zaglavlja:** Prvi HTTP zahtjev prema Overpass API-ju odbijen je greškom `406 Client Error: Not Acceptable` jer server blokira upite bez identifikacije klijenta.

2. **Pretraga po nazivu administrativne oblasti:** Upit `area["name"="Kanton Sarajevo"]` vratio je `0` rezultata zbog drugačijeg načina označavanja administrativnih granica u OpenStreetMap bazi.

3. **Teški prostorni upiti (poligoni zgrada `way` + državni poligon `ISO3166-1="BA"`):** Pretraga cijele BiH po državnom poligonu i obrisima zgrada preopterećivala je javni server i dovodila do pucanja konekcije.

4. **Preopterećenost glavnog Overpass servera i mirrora (`ReadTimeout` i `504 Gateway Time-out`):** Čak i nakon prelaska na prostorni radijus (`around:15000`) i pretragu samo po tačkama (`node`), glavni server `overpass-api.de` je prekidao vezu nakon 60 sekundi (`Read timed out`), a zamjenski server `maps.mail.ru` je vraćao `504 Gateway Time-out`.

 **Konačno rješenje i odluka:** Umjesto direktnog Overpass QL upita, prešlo se na **Photon API (`photon.komoot.io`)** koji pretražuje indeksiranu OpenStreetMap bazu po nazivima trgovačkih lanaca (Bingo, Konzum, Amko, Robot, Mercator, Tropic) uz filtriranje po kodu države (`BA`) i koordinatnom okviru. Uklonjeni su duplikati zaokruživanjem koordinata na 4 decimale, a dobijeni podaci su spremljeni u `data/bih_mala/lokacije.csv` i `data/bih_velika/lokacije.csv`.

## 30.11.2026. 
2. KORAK: Generisanje HVRPTW parametara i matrica udaljenosti (`pripremi_podatke.py`)

**Cilj:** Obogaćivanje prikupljenih lokacija stvarnim logističkim ograničenjima (potražnja u kg, vremenski prozori prijema robe, trajanje istovara i ograničenje pristupa za velike kamione), definisanje heterogene flote vozila (`vozila.csv`), te proračun matrica udaljenosti (km) i vremena vožnje (min) za obje instance.

**Šta je probano, a nije radilo:**
**Vanjski OSRM API za cestovne matrice i složena podjela u blokove:** Prvobitno je razmatrano korištenje javnog OSRM servisa uz dijeljenje velike matrice (111x111) u manje blokove zbog ograničenja dužine URL-a. Međutim, zbog prethodnih problema sa nestabilnošću i timeoutima javnih servera (Overpass), kao i nepotrebne složenosti koda, odustalo se od oslanjanja na vanjski mrežni servis u fazi pripreme podataka.

**Konačno rješenje i odluka:** Implementirana je jednostavna i brza skripta `src/utils/pripremi_podatke.py` sa fiksnim generatorom slučajnih brojeva (`seed = 42` za Sarajevo, `seed = 100` za BiH). Za proračun matrica udaljenosti (`udaljenosti_km.npy`) i vremena vožnje (`vremena_min.npy`) odabrana je Haversine formula pomnožena sa realnim cestovnim faktorom krivudavosti `1.3` za puteve u BiH i prosječnom brzinom dostavnog vozila od `50 km/h`. Definisana su dva tipa vozila (dostavni kamion 3.5t i šleper 12t) i generisani kompletni podaci (`marketi_hvrptw.csv`, `vozila.csv`) za manju instancu (25.693 kg) i veću instancu (164.383 kg).

