# Jóváhagyott termékár-címke

Ez a Beauty by Szimi videók állandó, Remotion-alapú árcímke-animációja. A `PriceTag.tsx` a jóváhagyott mintából kiemelt, újrahasználható komponens; az epizódok a termék nevét, ellenőrzött árát, kiszerelését és jelenethez igazított időzítését adják át neki.

## Megjelenés

- Felülről lelógó, fizikailag könnyű címke a kép jobb felső, biztonságos területén.
- 1920×1080-as képen a címke 450 px széles, jobb széle 100 px-re van a képszéltől. 4K-n azonos arányban, kétszeres méretben skálázódik.
- Rövid függesztőszár és középső akasztópont; krémszínű, enyhén törtfehér lap, vékony halványrózsaszín keret, lekerekített sarkok és lágy vetett árnyék.
- A terméknév sötét színnel, középre zárva jelenik meg; a fizetett ár nagy, vastag rózsaszín szöveg; a kiszerelés vagy csomagár kisebb, visszafogott sor.
- Színkódok: szöveg `#463238`; papír `#fffaf7`; keret `#e6c6d0`; szár `#bf8797`; akasztópont `#d9aab8`; ár `#ad506c`; részlet `#755963`.

## Mozgás

- A kártya a termékbemutatás kezdetekor lépjen be: 0,6 másodperc alatt felülről ereszkedik a helyére.
- A belépés közben egyszer könnyedén kileng: `−9° → +6° → −3° → +1,5° → 0°`, nagyjából 1,5 másodperc alatt.
- Maradjon nyugalomban, amíg az ár olvasható; a jelenet végén 0,4 másodperc alatt finoman felfelé mozdulva tűnjön el.
- A komponens a Remotion-szekvencia hosszából számolja a nyugalmi időt. A szekvenciát a termék bemutatásához kell igazítani; ne kerüljön minden kártyára egyetlen videóból kimásolt rögzített időpont.
- Ne helyettesítsd általános fade/slide animációval, nagy statikus dobozzal vagy más kártyastílussal. A terméknév hosszához igazítsd a tördelést úgy, hogy az ár és a teljes szöveg biztonságos területen maradjon és mobilon is olvasható legyen.
- A `PriceTag` komponens lehetővé teszi a terméknév, ár és részletsor betűméretének külön finomhangolását. Hosszabb árnál vagy névnél még az előnézetben állítsd a `priceFontSize`, `productFontSize` vagy `detailFontSize` értékét; ne hagyd, hogy a szöveg kilógjon a kártyából, vagy a címke rátakarjon Szimi arcára/kezére vagy a termékre.

## Használat és tartalmi pontosság

- Ezt a komponenst használd kiindulásként minden termékár-kártyánál. A jóváhagyott megjelenés nem helyettesíti a jelenetenkénti méret-, pozíció- és olvashatóság-ellenőrzést.
- Elsődleges árforrás az adott vásárlás blokkja vagy rendelési bizonylata; a termékspecifikus akciókat és mennyiségeket mindig számold bele.
- Ha a pontos Tesco-termék biztosan azonosítható, de a bizonylat nem tartalmazza az árát, a felhasználó által engedélyezett nyilvános Tesco-termékoldal ára használható. A kártyán ezt „Tesco-oldal szerinti ár”-ként jelöld, és ne állítsd blokkárnak.
- Ismeretlen termék vagy nem ellenőrzött ár esetén ne becsülj, és ne hagyd el csendben a kártyát: állítsd meg a render előkészítését, kérdezz rá, majd rögzítsd a választ az árjegyzékben.
- Teljes render csak akkor indulhat, ha a bemutatott termékek lefedettségi táblájában nincs hiányzó ár, és az árcímke-idővonal soronként egyezik vele.
- A minta 1920×1080, 30 fps és 12 másodperc volt; a címke a 4,4. másodpercnél ereszkedett be, 6 másodpercig volt látható, majd elhalványult. Valós videón a belépést és tartást a termékbemutatáshoz kell kötni, nem a mintavideó másodpercéhez.
- Rövid, tényleges felvétel fölötti, az aktuális Remotion-komponenst használó előnézeten ellenőrizd az árcímkét a teljes epizód renderje előtt. A komponens vizuális referenciája önmagában nem bizonyítja, hogy az epizód renderje is azt használja.
- A kártya be- és kilépését a jóváhagyott jelenethez illő, halk hangeffekt kísérheti; csak akkor maradjon néma, ha az adott epizód jóváhagyott hangterve ezt mondja ki.
