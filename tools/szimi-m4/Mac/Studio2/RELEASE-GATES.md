# Studio 2 — kiadási ellenőrzőlista

A STUDIO-GOAL.md az irányadó. Ez a rövid ellenőrzőlista nem jelenti a teljes terv lezárását. Az új program külön fejlesztői alkalmazás. A korábbi Studio, a meglévő epizódok és az éles YouTube-kapcsolat megmaradnak. A Dock ellenőrzését az adott telepítésnél külön dokumentáljuk. Minden média és tesztbizonyíték helyben marad.

| Kapu | Igazolt rész | Nyitott kiadási feltétel |
|---|---|---|
| G0 | Mentési és elkülönített build; ellenőrzött visszamásolt bundle | Teljes kiadás előtti új mentés és helyreállítási próba |
| G1 | Projektazonosító, atomi állapot, leválasztott zárt munkasor | Újraindítás utáni automatikus helyreállás és teljes hibamátrix |
| G2 | Natív ötállomásos felület, régi v5 olvasása, verziók | Teljes felbontás/hozzáférhetőség és felhasználói teszt |
| G3 | Helyi fájlimport, Vision OCR, képi/hang szinkronjavaslat | Valódi USB iPhone/SD átvitel és két tényleges kamera végponttól végpontig |
| G4 | Natív MLX magyar átírás, VideoToolbox előzetes, szerkesztett idővonal | Új teljes epizód automatikus tartalmi vágása és minőségi kontrollja |
| G5 | Ár-, CTA- és arculati validátorok, eredeti sablonok; alpha audit szükséges | Valódi felső nézet és árkártyák, stabil képi/hang egyezés; új epizód |
| G6 | Revíziózott kivágás és feliratjavítás; forrásidő és AAC ellenőrzés | Összetett montázskizárás, minden helyi módosítás, ellenőrzött AI-javaslat |
| G7 | Natív rövid HEVC 4K60, cache/packet-grid ellenőrzés, explicit jóváhagyás | Azonos ellenőrzött grafika az előzetesben és masterben; megszakítási próba |
| G8 | Helyi adatlap és három indexkép, tartós mock privát/public állapot | Teljes ellenőrzött csomag, adapter-integráció; éles feltöltés külön döntés |
| G9 | Offline tesztek, izolált natív részpróbák, régi v5 regresszió | Minden A–I eset, eltérő új anyag, Szimi kezelési próba, visszaállítható kiadás |

## Grafikai egyezés
Az arculati előzetes csak alpha-audittal kerül az aktuális elfogadható jelöltek közé. A sparse grafikai ProRes-alpha cache profilját és a klipfájlok SHA256 lenyomatait rögzítjük. A 720p és 4K ugyanazt a képkocka-idővonalat és grafikai fájlokat használja; a 4K az eredeti forrásból készült testet, az előzetes AAC csomagjait és feliratát kapja. Régi auditálatlan master, eltérő vagy sérült grafika, illetve másik előzeteshez készült master nem lehet készre jelölt csomag. A mock sem tekinti ezeket teljes arculati próbának. Az alpha-minimum ellenőrzése nem helyettesíti a vizuális auditot vagy a feliratkorrektúrát.

## Kiadás előtt
1. Az offline ellenőrzőszkript és a külön aláírt build sikeres.
2. Új, eltérő tartalmú 60–90 s felvétel, valódi magyar beszéd és ellenőrzött blokk; az összes A–I eset bizonyítéka.
3. Felhasználói próba, mérve; fizikai eszközbehozatal és felső nézet ellenőrzése.
4. Üres munkasor; ellenőrzött helyi mentés; egyező ikon, bundle ID és Dock-hivatkozás; sikeres hidegindítás.
5. Csak külön éles döntéssel privát feltöltés, utána külön közzététel. A fejlesztői próbában egyik sem történik meg.

A meghibásodott teszt és a hiányzó fizikai eszköz nem sikeres kapu.

### Első új alpha-próba
A natív Chromium SWANGLE, egyetlen renderfolyamat és 1080p60 ProRes 4444 profillal az OpeningCard (300 képkocka) és SubscribeOverlay (360 képkocka) külön klipje átment a minimum-láthatósági és hash-ellenőrzésen. A korábbi CTA 14 hiányzó képkockájával szemben az új stabil láthatósági tartományban nem volt hiányzó képkocka. A végső kompozit és vizuális audit külön ellenőrzés.

### Natív M4 arculati integrációs mérés
- 720p60 ellenőrzött előzetes: 4015 képkocka, 66,916667 s, H.264 VideoToolbox; 261,525 s munkafutás (a korábban elkészült referenciakeverés alapképe cache-ből). Három ellenőrzött grafika, 0,667 ms A/V eltérés, teljes dekódolás. A három CTA mintaképe, nyitókártya és zárókártya ellenőrizve.
- 4K60 arculatos rövid próba: 4015 képkocka, 3840×2160 HEVC hvc1 VideoToolbox (allow_sw=0), 136,739 s; mindhárom grafikai cache egyező SHA256, változatlan AAC csomaghash és SRT SHA256, 0,667 ms A/V eltérés, pontos packet-grid és teljes dekódolás. Hat azonos időpontú 720p/4K mintakép vizuálisan egyező grafika és tartalom, eltérő fejlesztői vízjel.
- A 4K próba **720p izolált forrásból** készült, így nem a teljes eredeti 4K epizód minőségi vagy sebességmérése. A próbában kamera-előkészítés is maradt, az árjelenet nulla; ezek tartalmi ellenőrzések, nem kész Haul. Az új profil eredménye nem jogosít éles kiadásra.
- A mock arculati kiadási kapu megköveteli a pontos mentett adatlapot, fejezeteket és kiválasztott indexképfájlt — a generikus fiktív teszt ettől elkülönül. A privát és public műveletek hálózat nélküli szimulációk.

### Pontos helyi csomagpróba
A fenti ellenőrzött 4K masterrel három eredeti képkocka és három 1280×720 arculati indexkép készült; a választott képet és a fejezeteket mentettük. A mentés nélküli privát szimuláció hibát adott és nem hozott létre rekordot. Mentés után két azonos privát kérés eredménye pontosan [video, thumbnail, caption]; külön public megerősítés után [video, thumbnail, caption, public]. Valódi hálózati művelet nulla. A grafikák és a thumbnail vizuális audit során nem tekinthetők kész éles epizódnak.

### Megszakítási/import regresszió és vágás (2026-12-24)
- A leválasztott munkás globális zárja alatt a megszakadt dispatch- és projektjobok állapota helyreállítható. A friss queued feladat nem tekinthető elhagyottnak; megszakadt kérést nem játszunk újra, korábbi sikert nem következtetünk. Valós külön tesztprocessz kényszerített leállítása, zárolás felszabadulása, helyi recover és duplikálásmentes megszakadt státusz sikeres. A natív app kiválasztott projektnél egyszer megkísérli az elhagyott job helyreállítását. Rendszer-újraindítás teljes mátrixa még nyitott.
- Ismételt importnál a már regisztrált helyi fájl méretét és SHA256-ját is ellenőrizzük; sérült másolatot nem fogadunk el és nem írunk felül. Szimbolikus munkaszárfájl elutasítva.
- Konzervatív, köszöntés előtti kamerabeállítás-jelölt: legalább két technikai beszédrészlet, korai üdvözlés és nincs előzetes termék/ár kontextus. A javaslat külön megtekinthető, 350 ms felvezetést tart meg, csak külön megerősítésre születik új revízió.
- Valódi izolált felvételen 25,970 s kivágási javaslat, natív UI seek és jóváhagyási próba. Első render 83,333 ms A/V eltérés miatt helyesen elutasítva. Közös 48 kHz hanggrafikon: az eredeti szegmensek hangja egy kódolással, normalizálás utáni képkockaszámhoz kötött mintakorlát és folytonos PTS, nincs hiányzó hang pótlása. Változatlan, jóváhagyott AAC packet streamet kameraváltásnál továbbra sem kódoljuk újra.
- Ismételt natív 720p60 próba 1591 képkocka, 26,516667 s, AAC 26,510000 s, 6,667 ms eltérés, 6,28 s feldolgozás. Első felirat 350 ms-nál kezdődik a köszöntéssel; teljes dekódolás és packet-grid sikeres. Eredeti és korábbi v2 fájllenyomatok egyeznek. Nem teljes epizód, arculati 49–79 s próbára a rövid revízió nem jogosult.
- Natív v3 4K60 HEVC technikai regresszió külön UI-jóváhagyással: 1591 képkocka, 3840×2160, 60fps, 26,516667 s; 8,538 s futás 6/6 már ellenőrzött képszakasz cache-találattal (nem nyers kódolási benchmark). 6,667 ms A/V eltérés, teljes dekódolás és packet-grid sikeres; 720p és 4K AAC csomaghash és SRT SHA256 egyezik.
- Sérült, de manifest-hash szerint egyező cache-videó és szimbolikus manifest elutasítva; a fájlokat megőrizzük. Duplikált dispatch nem írja felül az élő futás állapotát. Célzott regressziós tesztek sikeresek.

### Eredeti 4K60 forrás regresszió
- Ugyanazon korábbi Haul egy elkülönített, 75,054 s kép / 75,017 s hang hosszú, eredeti 3840×2160 60fps SDR HEVC forrásrészlete; nem új felvétel, nem teljes epizód. Helyi import; natív Apple M4 MLX GPU large-v3, 35,533 s ASR, 3 879 094 574 bájt modell-csúcsmemória; 38 nyers beszédszegmens.
- Az első 720p próba az utolsó 54 ms különálló seek-jénél videósáv nélküli kimenetet és üres hibajelzést kapott. Az azonos folytonos forráson belüli <500 ms maradék az előző képszakaszhoz kerül, külön kameraváltást/kivágást nem von össze. Üres kivétel értelmes magyar hibajelzést kap. Sikertelen kimenetek megmaradtak, aktív revízió nem jött létre.
- Ismételt natív futás: 4503 képkocka, 75,050 s 720p60 VideoToolbox, 75,017 s AAC, 33 ms A/V eltérés, 42,23 s render és ellenőrzés; teljes dekódolás és packet-grid sikeres; külön SRT. Szöveges korrektúra, termékár és arculat még nincs jóváhagyva.
- Az állapotfelület külön mutatja a forrást, az átiratot, a blokk beolvasását, az arculati előzetest és az arculati 4K próbát. Már importált egykamerás új projektnél közvetlen feldolgozás indítható. Új külön aláírt arm64 build és teljes offline verify sikeres; az új UI tényleges bejárása még külön próba.

## G9 A–I elfogadási mátrix (2026-12-24)
A „részpróba” nem lezárt kiadási kapu; a felsorolt fizikai vagy tartalmi feltételeket nem lehet tesztfixture-rel kiváltani.

| Eset | Ellenőrzött bizonyíték | Kiadáshoz fennmaradó |
|---|---|---|
| A | Valós egyetlen magyar kamera, helyi fájlimport és natív 75 s eredeti 4K forrásból ellenőrzött hangos 720p/SRT; nincs második kamera kényszer. | Teljesen új epizód egy indítással, tartalmi és arculati jóváhagyás, USB. |
| B | Két valódi 4K frontkamera 65 s izolált részlet, 14 erős jelölt, 0,132 ms modellmaradék, MLX magyar SRT, natív 720p60 független iPhone főhang, képi váltásnál AAC/SRT hash egyezik. | Új felvétel, valóban Olympusra kötött mikrofon, szubjektív hang- és teljes szájmozgás ellenőrzés, új állókép-fallback natív integráció. |
| C | Felsőnézet nélküli valós próbákon nem jelent meg Camera02; validátor tiltja a nem igazolt felsőnézetet. | Igazi felsőnézet külön felvételből, időzített keret és mindkét hanghatás. |
| D | Natív HEIC Vision OCR és ellenőrző űrlap; helyi unit: átfedő blokkfotó, kupon/betétdíj és bolt-eltérés kizárása, óvatos beszéd–ár javaslat. | Két tényleges bolt és releváns termékek végponttól végpontig, kártyával és felhasználói ellenőrzéssel. |
| E | Natív kijelölt mondat és kamerabeállítás-kivágás, új revízió, SRT/időzítés, eredeti megőrzése; feliratkorrekciónál videó byte-egyezés. | Ismétlődő montázs összes előfordulása, visszavonás teljes tartalmi regressziója. |
| F | Valós külön tesztprocessz leállítása, zárolás és recover; leválasztott worker beküldő elvesztése után kész; sérült cache/import, elégtelen GPU és rossz revízió elutasítása. | Fizikai USB lekapcsolás, kevés hely valódi következmények nélkül, alkalmazásbezárás/rendszerrestart teljes mátrixa és AI-kiesés integrációja. |
| G | Helyi exact-package mock, idempotens privát video/thumbnail/caption, külön public, adapter offline hibateszt. | Valódi Studio-adapter integrációs dry-run még hiányzik; valódi feltöltés kizárva ebből a célból. |
| H | Korábbi v5: eredeti 64950 képkocka, 1082,5 s, 3840×2160/60, 378 SRT blokk; read-only jelenetkeresés és verzió regresszió. | Kiadás előtti ismételt SHA és hidegindítás. |
| I | Ugyanazon epizódból izolált 66,917 s arculatos valódi beszéd, 3 CTA és meglévő helyi arculati elemek, egyező előzetes/4K, helyi adatlap és mock; külön 75 s eredeti forrás regresszió. | Teljesen új 60–90 s felvétel, tartalmilag igazolt blokk és árak, zene/hang/tartalmi vágás, teljes együttes út. |

A használati próba Szimivel, fizikai eszközök és a végső rollback/telepítés kapuja nyitott. Az eredeti telepítést nem cseréljük le.

### Eredeti 4K forrás, hideg technikai export és modellteszt
- A fenti 75,050 s technikai előzeteshez natív HEVC 4K60 próba: 4503 képkocka, 138,134 s, 32,6 fps, 0/15 cache-találat, szoftveres fallback tiltva; AAC 75,017 s és 33 ms A/V eltérés. Teljes dekódolás, pontos packet-grid, AAC csomaghash és SRT SHA egyezik az előzetessel. A haladó technikai export jóváhagyott masterként nem regisztrálódott, nem publikálható. Eredeti 4K forrás, de csak egy rövid, grafika nélküli részlet.
- A közös Scenes.swift modell önálló, szintetikus és izolált Swift tesztje az offline verifier része. Pontos és kivágott forrásjelenet, montázs ismétlődő képkocka, hibás méret és hibás span ellenőrzése sikeres. A régi Desktop AVPlayer-integráció és külön hardveres test_worker nem része az offline sikernek; a verifier ezt explicit jelzi.

### Két üzlet tényleges Vision OCR-bizonyítéka
- Az eredeti 4K rövid próbaprojektben 5 HEIC és 3 PNG bizonylatkép külön ellenőrzött importja, a v1 előzetes megmaradt. Az új aláírt UI tényleges natív indítása sikerült; a pontosított állapotjelzések megjelentek.
- Natív Apple Vision 8/8 képen, 301 felismert sor (203 HEIC + 98 PNG). A három dm alkalmazás-képernyőképet az új osztályozó külön felismerte; a nyomtatott Tesco-fejléccel rendelkező két oldalt Tesco jelöltként, a három fejléc nélküli részképet bizonytalanként hagyta. Nyomtatott összegekhez 11 óvatos javaslat, dm appból nulla fizetettár-javaslat. A dátumozott appnézet listázott ára nem bizonyít nettó fizetést: külön figyelmeztetés, kézi ellenőrzés és bizonyítéktípus a mentésben. A teszt nem hagyott jóvá valódi fizetett termékárat, ezért a G9 D/I árkártyakapuk nyitottak.

### Ellenőrzött újrahasználat és megszakítás utáni folytatás
- Az ASR ellenőrzőpont a forrás, a large-v3 modellfájlok, a futtató és függőségek pontos azonosságához kötött. Csak teljes, érvényes GPU-átirat (nyers JSON, mérési adatok és ellenőrzőösszegek) használható újra; javított felirat vagy részleges fájl nem. A 720p kép helyi szakaszcache-e forrás-hash, időintervallum, képkockaszám, szinkron, pontos filter és FFmpeg profil alapján működik. Szükséges a pontos packet-grid és formátum; a frissen előállított szakasz és teljes előzetes dekódolása kötelező. Sérült részeket nem írunk felül.
- Izolált valódi 12 mp magyar felvétel, natív MLX/VideoToolbox: első ASR 10,637 s, 0/3 cache, kép+hang render/ellenőrzés 3,44 s. Azonos forrású v2: ASR 1,34 s, 3/3 cache, render 0,80 s; teljes új draft-folyamat 2,227 s. MP4 és SRT SHA256 egyeznek v1-gyel.
- Külön tesztprojektben a szándékosan hibás, egyező manifest-hashű képszakasz nem jutott át: 2/3 találat, egy újrakódolás; ASR 1,231 s, render 1,31 s. A teljes dekódolt kép SSIM 1,000000 (Y/U/V), AAC csomaghash és SRT egyezik az első próbával. Az MP4 konténer hash eltér. A forrás és korábbi checkpointok megmaradtak. Nem rendszerrestart és nem teljes epizód benchmark.
- A közvetlen tesztworker élő projektzárja mellett a felület korábban téves recover-kísérletet tett. A globális és projektzár ellenőrzése most egyaránt kötelező; foglalt projekt esetén magyar üzenet és 75-ös kilépés, az élő job állapota megmarad. A felület a sikerült átirat/képszakasz újrahasználatát jelzi és az egykamerás megszakadt draftnál folytatás gombot kínál. A teljes offline regresszió és külön aláírt build ellenőrzése szükséges; a teljes újraindítási mátrix továbbra is nyitott.

### G8/G9 G – meglévő YouTube SDK adapter offline próbája
- A fejlesztői `youtube_adapter_dry_run.py` az eredeti `youtube_studio.deliver` műveleteit a telepített Google SDK statikus discovery kérésépítőjével ellenőrzi. Megtagadó HTTP transport, nincs OAuth, Kulcskarika, hálózati végrehajtás vagy éles állapotírás. A művelet a temporary helyi naplóból ismételve is pontosan [video, thumbnail, caption]; a privát státusz és magyar felirat JSON-ja ellenőrzött.
- A SHA-val ellenőrzött korábbi arculatos 66,916667 s 3840×2160/60 technikai próba valódi MP4/SRT/indexkép fájljaival futtatva. Az eredeti fejezet nélküli adatlap szabályosan elutasítva; három külön, kizárólag technikai tesztszöveggel megadott fejezettel 20 SRT blokk, három kérés felépítése, nulla hálózati kérés, nulla public módosítás. A teszt nem mentette rá a példafejezeteket az epizódra. A korábbi, másik aktív revízióhoz tartozó csomagot nem teszi újra aktuálissá.
- A valódi fájlokra kötött fejlesztői szimuláció most már megköveteli a meglévő feltöltő fejezet- és cím/leírás ellenőrzéseit; hiányzó fejezeteknél a natív UI a szerkesztéshez vezet. A tisztán fiktív gyakorló mód elkülönül. Négy új SDK offline teszt és a meglévő állapotgép regresszió. Az SDK-próba **nem** hálózati integráció, nem oldja meg önmagában a régi helper bizonytalan caption-create állapotát; az új állapotgép éles adapterének integrációja még nyitott. Nincs valódi feltöltés vagy monetizációs próba.

### G8/G9 G – SDK kérésépítés és új állapotgép együtt, hibamátrix
- A Studio 2 új állapotgépe a külön `SDKStateMachineMock` adapterrel a ténylegesen telepített Google SDK helyi kérésépítőjét használja; a transport minden hálózati végrehajtást megtagad. Nincs valódi hitelesítés, fájlfeltöltés vagy publikáció. A public művelet is csak kérésépítés és fiktív állapot, nem hívunk execute-ot.
- A korábbi ellenőrzött 66,916667 s 4K rövid teszt MP4/SRT/indexkép fájljaival, külön tesztfejezetekkel: videó-, thumbnail-, caption- és public-válaszkiesés külön futásban. Helyi állapot és távoli fiktív napló sorosítása, új adapter példány, egyeztetés és folytatás után mindegyikben pontosan 1 videó, 1 felirat és 1 fiktív public. Az azonos thumbnail átállítás a thumbnail-válaszkieséskor kétszer történt (azonos, idempotens művelet). A többi esetben 1 thumbnail. Eredeti média hash változatlan. Nulla hálózat.
- Külön egységteszt: lejárt engedély még az első mentés előtt, hibás jóváhagyás, fájlváltozás, csatornaeltérés, bizonytalan public nem indíthat új videót, hibás felirat/csomag. A korábbi szimuláció projekt+revízió+adatlap+arculati master azonosítójához kötött; módosításkor és régi, nem kötött rekordnál a UI nem mutat kész állapotot. Új szimuláció archiválja a régit, nem törli. A munkás a fájlokat továbbra is újra ellenőrzi.
- 10 célzott delivery-trial, 4 persistent mock, 6 SDK egységteszt és teljes offline verify sikeres; külön 10:07:55 aláírt build. A tényleges OAuth/Google API hívás, valódi távoli feldolgozás és éles közzététel továbbra is kizárt a Goal próbájából. A fejlesztői adapter nem éles integráció.

### G3/G9 F – teljes kijelölés tárhely-ellenőrzése és visszatérő USB import
- A munkás az első másolat előtt ellenőrzi a teljes kijelölést, az egyedi új források hash-ét és a becsült feldolgozási tárhelyet: másolat, háromszoros 5/45 Mbps munkabecslés az összes új videóidőre, minimum az import mérete, plusz 2 GB. Ez óvatos becslés, nem foglalás vagy garantált végleges méret. Másolás előtt újabb forráslenyomat és per-fájl helyellenőrzés; visszatérő, már ellenőrzött fájl nem igényel új tárhelyet. A felület mutatja a becslést.
- Helyi külön projektben valódi 12 s videó + HEIC, két új eszközfájl 14 402 322 B, becslés 2 239 402 322 B; mindkét másolat SHA egyezik. Ismételt import nulla új bájt, 2 asset maradt. Eredeti hash változatlan. Szimulált kevés hely az egész kijelölésre: egyetlen új forrásmásolat sem készül; sérült duplikátum és megváltozott forrás elutasítva. 16 engine teszt.
- USB letöltésenként egyedi attempt könyvtár; leváláskor a sikeresen letöltött részek külön importálhatók a szokásos helyi ellenőrzéssel, az eredeti és a félbeszakadt másolatok megmaradnak. Fizikai iPhone nélkül ez csak fordítási és kódellenőrzés, nem igazolt USB végponti teszt.
- Teljes offline verifier és 10:10:34 aláírt natív build sikeres. Nem történt szabad hely mesterséges megtöltése, törlés vagy éles render.

### G6/G9 E – ismétlődő mondat minden előfordulásának törlése a vágásból
- A kijelölt output-időszakot először forrásintervallumokra képezzük, összevonjuk az átfedéseket, és minden ismétlődő forrásszakaszból kivonjuk. A minimum 1 s megmaradó tartalmat a tényleges összes eltávolítás után ellenőrizzük. A régi vágás és média nem változik. A közös idővonal Swift új SourceTimeline modellje az előfordulási sorszámot is figyeli, ha az azonos forrásidő többször szerepel; hiányzó előfordulásnál a legközelebbi megtartott rész és jelzés.
- Valódi 12 mp magyar forrásból külön 16 mp, ismétlődő nyitányt modellező CPU-fixture (nem arculatos kész epizód). Natív fejlesztői UI-ban az első 2,160–3,160 s mondat kivágása jóváhagyva. Új hardveres VideoToolbox próbaverzió 3,56 s, 840 képkocka, 14,000 s kép és hang, 60/1, teljes dekódolás. Az eredeti forrás kizárási tartománya szabályosan mindkét előfordulásból kimarad; a régi SRT két egyezése az újban nulla. Korábbi 16 s v1 (CPU fixture 960 képkocka, változó időbélyeg) visszakapcsolható, majd újra v2. Forrás, korábbi v1 és v2 fájl lenyomata egyezik a saját manifestjével.
- 18 engine teszt (ismétlődő szakasz, minimum hossz), Swift önálló előfordulásos modellteszt (azonos, eltolódó, hiányzó ismétlés, hibás idő). 10:13:09 aláírt build. A tényleges renderpróba az új Python munkással a 10:02-es UI-példányból futott; az új Swift map önálló modelltesztje sikeres. Teljes új arculatos, kétkamerás, grafika/hang/metadata kivágási integráció még nyitott. Semmi nem lett publikálva.

### G5/G7 – a kész AAC visszamérése
- `audio_qc.py` a kész, dekódolt AAC-sávot méri (nem a normalizálás becslését): integrált LUFS cél -16 ±1,5, true peak legfeljebb -1 dBTP; nem véges, néma vagy hiányzó mérés hibás. A már meglévő jóváhagyott helyi zene/hanghatások változatlanok. Arculatos előzetes és arculatos 4K rövid próba csak sikeres visszaméréssel regisztrál új ellenőrzött kimenetet; sikertelen fájl és audit megmarad. A UI az új rekord mért adatát mutatja, korábbi rekordhoz nem gyárt mérési eredményt.
- A meglévő, hash-ellenőrzött 66,916667 s 720p és 4K arculati próbafájlokon read-only valódi mérés: mindkettő -16,38 LUFS, -1,34 dBTP, 7,80 LU range; 1,19 és 1,214 s. Azonos hangmérés, fájllenyomatok megmaradtak. A hangerőkapu nem garantálja a beszéd szubjektív érthetőségét vagy a zene megfelelő arányát; külön meghallgatás továbbra is szükséges.
- Három célzott teszt (valós mérési adat, túl hangos/halk vagy magas csúcs, nem véges/hiányzó adat), teljes offline verifier és 10:17:04 aláírt build. Új arculatos teljes próbarender nem indult.

### G4/G6/G9 B – valódi két frontkamera és képi váltás
- A korábbi Haul két eredeti, egyidejű, nem felülnézeti 4K forrásából (Olympus ~29,97 fps, iPhone ~60 fps) elkülönített 65 s stream-copy fixture, eredeti fájlok módosítása nélkül. Korábbi algoritmus gyenge fix pontnál elutasított; új 3-as algoritmus 5/5/4 erős jelölt, 14 összesen, 35,517 ms offset, −79,435 ppm drift, 0,132 ms maximális modellmaradék. Három reprezentatív pont (0,549/0,474/0,436 korreláció). Nincs önálló automatizált mikrofonazonosítás; felhasználó korábban az iPhone RØDE forrást igazolta.
- Két SHA-ellenőrzött új helyi asset, 1/1 erős pár, nincs egyértelmű expozíciós képelőny. A/B egy jelenet nyers csúcsa/RMS: Olympus −19,14/−36,76 dB; iPhone −13,25/−31,17 dB; 0% túlvezérelt minta mindkettőn. Azonos meghallgatási hangerőre készült minták. Ez nem szubjektív halláspróba: a tool hangbemenete nem támogatott, a jóváhagyási kapu csak elkülönített technikai tesztként kapcsolva.
- Natív MLX 33,129 s, 14/14 új képszakasz, 27,43 s 720p60 VideoToolbox render és ellenőrzés. 3931 képkocka, 65,516667 s kép, AAC 65,516000 s, külön magyar SRT. Kép Olympus, iPhone főhang, igazolt átfedés 36–65558 ms.
- V2: a 6680–8620 ms forrástartomány iPhone-képre vált; tényleges páros képkockák FFmpeg PNG mintáján ugyanaz a gesztus és jelenet látható, az eredeti kamerajelenet megmaradt. Natív 22,95 s render és ellenőrzés, ugyanannyi képkocka és időtartam; AAC packet hash és SRT SHA pontosan egyeznek v1-gyel, minden projektforrás és mindkét revízió saját lenyomatával egyezik.
- A régi AVPlayer állóképnézet az iPhone stream-copy HEVC képnél fekete maradt, az új AVAssetImageGenerator explicit hibát mutatott és a megerősítést letiltotta (natív igazolás, 10:31:34 build). A helyi FFmpeg PNG fallback parancs mindkét tényleges képen sikeres (960×540, vizuálisan ellenőrzött). Az ezt tartalmazó 10:45:03 natív build aláírása sikeres; a fallback teljes natív UI újrapróbája még szükséges. A v2 render a korábbi UI-ból, a külön dekódolt tényleges képek ellenőrzése után indult.
- Célzott 6 multicam és 4 audio_sync teszt (csendes fix pont, periodikus többértelműség, megszakadó eltolás, nem véges mérés), teljes offline verifier. Physikai fordított mikrofon, új epizód, arculatos kétkamerás master továbbra is nyitott. Nem történt éles render vagy publikáció.

### G6 – valós kétkamerás kivágás és visszaállítás
- A fenti v2 képi váltásban kijelölt 6644–8584 ms output-mondat az eredeti 6680–8620 ms forrástartományból kikerült; natív v3 4,63 s render, 3815 képkocka, 63,583333 s kép, AAC 63,582 s. A mondat a magyar SRT-ből is kimaradt; a képkompilátor az alternatív kamerát sem érinti a kivágott intervallumon. Az első v3 tervben ugyanakkor megmaradt üres hatású alternatív bejegyzés. A javítás az új vágás megtartott forrásintervallumain kívüli kameraváltási döntéseket a tervből is eltávolítja, a részben megmaradtakat metszi; az előző revízió változatlan.
- Natív UI-ban v2-re visszaváltás: a mondat ismét látszik, lejátszás az előző kivágási határnál marad. Ugyanazon kivágás új v4 revízióban (4,49 s), a kép- és SRT-fájl SHA byte-pontosan egyezik az első v3-mal; pictureSwitches üres, excluded és spans helyesen megmaradt. Mind a négy revízió, két eredeti forrás és a felirat SHA ellenőrzése sikeres. A natív UI jelzést ad, ha a kiválasztott jelenet már nincs az új változatban. Célzott 9 kép-idővonal, 18 engine teszt.
- A próba nem arculatos, ismétlődő montázs és két valódi kamera együttes integrációját, illetve indexkép/fejezet tartalmi ellenőrzését még nem zárja le.

### G3 – darabolt felvétel csoportjavaslat
- A forrásból explicit időzónás eszközidőt és médiaformátumot olvasunk, helyadatot nem másolunk a katalógusba. Azonos fájlnévminta, szomszédos sorszám, azonos technikai formátum és modellcímke, legfeljebb 2 másodperc körüli időrés szükséges. A duplikált sorszám, hiányzó idő, eltérő formátum vagy modell nem vonható össze. Csoport csak javaslat, nem bizonyít folytonosságot vagy közös órát; importált fájlok maradnak külön.
- A tényleges korábbi Olympus SD-kártyás négy eredeti klip read-only ffprobe adatai: PC220061–64, 1181,680 s összes kliphossz, három −0,320 s metaadat-időrés. Négy klip egyetlen ellenőrzendő csoport; a tényleges iPhone 13 mini modellcímkével rendelkező eredeti felvétel nincs benne. A kamerák közötti óraeltérés miatt nincs globális időszinkron a metaadatból.
- 3 célzott teszt (időzóna, ismert sorrend, eltérés/duplikáció elutasítása), 18 engine teszt. Külön 10:51:32 aláírt natív build. A valódi teljes darabolt klipcsoport automatikus, tartalmilag igazolt idővonal-összefűzése még nincs kész; fizikai SD és USB próba nyitott.

### G4 – teljes eredeti hangok lefedettsége (read-only, nincs epizódrender)
- A korábbi iPhone eredeti és az Olympus négy eredeti klipjének teljes 4 kHz korrelációs hangja, 54 erős jelölt összesen, mind a négy pár erős; 0,317 / 0,833 / 0,747 / 2,264 ms maximális maradék. Teljes elemzés 3,121 s, videó nem készült. A becsült iPhone referenciaidőn a négy tartomány: 13720–334065, 334066–654410, 654411–974755, 974756–1195493 ms; a három 1 ms határhézag a felfelé/lefelé kerekített egész ms határokon, kisebb mint a 60fps képkocka 16,667 ms. Ez közös hangbecslés, nem igazolt fizikailag hézagmentes videó, az első és utolsó iPhone-részhez nincs Olympus-tartomány.
- source_catalog.coverage és 4-es elemzési algoritmusazonosító: referencia és csoport klipenkénti igazolt átfedés, hiányzó elem, sorrend és legnagyobb határeltérés. A UI külön jelzi a 4/4 erős klipet és becsült határt; nem ígér automatikus teljes epizódot, nem tölti ki a hézagot. Célzott teszt 0, 500 ms és hiányzó pár; tényleges öt forrásból read-only lefedettség ellenőrizve. Külön 10:53:22 aláírt build. Új UI-n éles csoport megjelenítés és összetett főhang/többklipes render nyitott.

### G0/G9 – helyi aláírás és visszacsomagolási ellenőrzés
- A 10:53:22 build a fordításkor aláírás-ellenőrzött volt, de későbbi szigorú ellenőrzése elbukott: a Dokumentumok File Provider utólag com.apple.FinderInfo és fileprovider metadata-t adott a csomaghoz. A programfájlt nem módosítottuk és nem távolítottuk el. A késői signed check ezért külön kiadási feltétel.
- A build.sh második, opcionális könyvtárparamétere az alkalmazáscsomagot a projekt/cache-től elkülöníti. Elkülönített /tmp helyi build 10:55:37, arm64, ad-hoc codesign, strict/deep ellenőrzés azonnal és ismételve sikeres. A fejlesztői mappában új ZIP mentés (3 184 075 bájt), ditto no-resource-fork, külön új temp mappába visszacsomagolva a szigorú aláírás is sikeres. A ZIP csak fejlesztői csomag, helyi konfigurációval, nem terjesztési/notarizált kiadás. Az éles alkalmazást nem cseréltük le, a korábbi csomagok megmaradtak.

### G2/G4/G6 – javított natív fallback UI visszapróbája
- A 10:55:37 helyi aláírt app ténylegesen elindult. A valós kétkamerás izolált v4-ben a három szinkronpontra 1/3, 2/3, 3/3 betöltött képpár látható; mindkét tényleges kamerakép sikeresen betöltött. A szinkron-jóváhagyási jelölő az első két ponton tiltott, a harmadik után aktív, de a render továbbra is tiltott megerősítés nélkül. A jelenetenkénti külön kameraablakban is mindkét tényleges kép megjelent, a módosítás tiltva maradt megerősítés nélkül; a Mégsem nem változtatott v4-en. A korábbi fekete/hibás HEVC állókép regresszió ezzel natív UI-szinten igazoltan javítva. Eredeti világos bordó arculat és eredeti alkalmazáslogó tényleges képernyőn ellenőrizve. Nem történt újabb render/publikáció.

### G9 H – v5 hideg új build, csak olvasás
- A 10:55:37 új helyi appban a korábbi Haul automatikusan v5 legfrissebbet mutat, „4K60 is elkészült” jelzéssel. A v5 44,2667 s pontjáról v4-re váltás 42,2667 s, vissza v5 pontosan 44,2667 s; lejátszás szüneteltetve maradt. Ugyanott 4K nézet, majd előzetesre vissza. A régi projekt csak olvasható.
- Read-only ffprobe: 64950 képkocka, 1082,5 s kép és hang, 3840×2160 HEVC 60/1, 378 magyar SRT blokk, az előző dokumentált értékekkel egyezik. Négy meglévő fájl (v5 előzetes és végleges MP4/SRT) SHA256 és mtime mérés az UI regresszió előtt és után: mind egyeznek; helyi baseline napló megőrizve. Ez a jelen mérés alatti azonosságot igazolja, nem állítja, hogy a Goal kezdete előtt rögzített alaplenyomat volt. G9 H tényleges kompatibilitási próba sikeres.

### 2026-12-24 · Meleg, kényelmesebb világos paletta
- A felhasználó kérésére a nagy fehér felületeket meleg bézs háttérre, eredeti krém kártyákra, púderrózsaszín navigációra és alsó sávra cseréltük. A logó, bordó főkiemelés, videó és képek változatlanok. A bordó kontrasztja a három háttéren 5,43–6,14:1, fehér aktív felirattal 6,67:1 (sRGB/WCAG).
- A 11:06:39 natív, aláírt arm64 build és a visszaellenőrzött ZIP elkészült. Valós Haul v5 Előzetes és YouTube-adatlap nézet megnyitva és képernyőn ellenőrizve. Offline ellenőrzés sikeres (133 számlált teszt, SRT és verzió-illesztés). Nincs éles feltöltés, az eredeti alkalmazás érintetlen.

### 2026-12-24 · G1/G2/G3/G6/G9 állapot és visszaállítás

A b65e109 változat 11:14:23-as arm64 buildje hidegen megnyitotta a Haul v5-öt. A kétkamerás v4 próba 0:03 mondatánál két egymást követő kameraablak tartalommal jelent meg. Ellenőrzés nélkül az alkalmazás gomb tiltott maradt. Escape és Mégsem után a v4 és a mondat megmaradt. Egy fejlesztői példány futott. Visszaváltás után a v5 legfrissebbként, kész 4K60 jelzéssel jelent meg. A korábbi üres ablak eredeti kiváltó oka nincs bizonyítva.

Az eredeti és a fejlesztői alkalmazás archívumát külön célba bontottuk. Mindkét visszaállított aláírás megfelelt a codesign --verify --deep --strict ellenőrzésnek. A kétkamerás projekt állapota és 10 külön forrás- és revíziófájl (1 359 270 097 bájt) két másolási lépés után egyezett. A verify_restore.py két azonos nevű, külön projektkönyvtárat vár. Ellenőrzi a state.json tartalmát, az assets és revisions.artifacts méretét és SHA-256 értékét. A gyorsítótár, a kiegészítő adatlapok és a gép beállításai külön ellenőrzést igényelnek. A próbát elkülönített célon kell futtatni, az eredeti felülírása nélkül.

Mac/verify-studio.sh sikeres, 137 számlált teszt, SRT, Swift jelenet- és ablakteszt. A négy új próba önálló másolatot, azonos méretű sérülést, hard linket és eltérő projektállapotot vizsgál. A valódi USB-átvitel, felső kamera, eltérő új epizód és Szimi önálló kezelésének mérése továbbra is nyitott. Nem történt YouTube-feltöltés.

### G7 / G9 F · Megszakított technikai 4K-próba, 2026-12-24

Az a73d6a2 fejlesztői változatban a Feldolgozás képernyő a megszakított vagy hibás technikai exporthoz felajánlja a „4K-próba folytatása” műveletet, ha a feladat már tartalmazza a verziót és a kérés lenyomatát. A munkás újból ellenőrzi a projektet, a legutóbbi feladatot, a bemeneteket, a profilt és jóváhagyáshoz kötött próbánál a jogosító lenyomatot. Új kimeneti könyvtár készül. A régi, lenyomat nélküli próbákhoz új indítás szükséges.

Az explicit test_resume_native.py prepare teszt elkülönített fejlesztői gyökérben egy már gyorsítótárazott, egykamerás technikai projekt másolatával dolgozik. A tesztfolyamat a második szakasz ellenőrzése után egy csonka fájlra irányítja a másolat jegyzékét és 73-as kóddal kilép. A teszthám a zár felszabadulásakor megszakítottként jelöli a munkát. Az eredeti szakaszok megmaradnak. A valódi natív munkás két teljes próbán 2/3 találattal fejezte be az exportot. A Részletek felől 9,044 mp, az új gombbal 8,993 mp, 544 képkocka, 3840×2160 HEVC 60 fps, 6,667 ms hosszeltérés, teljes dekódolás. A közvetlen parancssori VideoToolbox munkamenet -12903 hibát adott. A natív app szoftveres visszaesés nélkül sikeres volt. A második próba után a v5 újra megnyílt, egyetlen fejlesztői példány futott.

138 offline teszt, SRT és két Swift-ellenőrzés sikeres. Ez rövid technikai próba. A teljes arculatos epizód, a folyamat közbeni gépújraindítás és a tényleges eszközleválasztás külön próbát igényel. Feltöltés nem történt.

### G7 / G9 F · Arculatos próba folytatása a kódolás után

A 11:51:43-as fejlesztői csomag lefordult és az archívum aláírása ellenőrzött. Az arculatos próba ugyanazon feladat, projekt, verzió, jóváhagyás, grafikai források, videó, hangot tartalmazó előzetes, SRT, profil és szűrőlánc esetén folytatható. A teljes dekódolás és a hangazonosság ellenőrzése után rögzített fájl csak egyező SHA-256, képkockaszám és időbélyegek mellett használható újra. A megszakított végső kódolás elölről indul, a hiteles grafikai elemek külön újrahasználhatók. A korábbi állapot és kimenet megmarad.

Valódi média, szimulált kódolási lépés. Az eredeti projekt újabb terve nem egyezett a korábbi előzetessel, ezt a munkás elutasította. Elkülönített másolatban a történeti v2 tervet és hozzá tartozó előzetest párosítottuk. A kódolást korábbi vízjeles 4K-fájl másolása helyettesítette. A tesztfolyamat a hangminőség mérése előtt 73-as kóddal kilépett. Folytatáskor bármilyen új render hibát okozott volna. A tényleges újraellenőrzés 21,603 mp, 4015 képkocka, 366756398 bájt, 3/3 grafikai találat, 20 feliratblokk, 0,667 ms hosszeltérés. Az új videó és felirat lenyomata egyezett az eredeti próbáéval. Ez ellenőrzési idő, nem kódolási sebesség. 140 offline teszt, SRT és két Swift-próba sikeres. A natív arculatos folytatásgomb és az új teljes epizód végponttól végpontig tartó próbája nyitott.

### G7 / G9 F · Arculatos szakaszok és natív folytatás · 2585a8b

Az elkülönített történeti próbapéldányban szimulált leállás után az Arculatos 4K-próba folytatása gomb indította a valódi VideoToolbox-kódolást. A 11:56:02 tesztbuild 4015 képkockát hét részben kódolt, 218,39 mp alatt az ellenőrzésekkel együtt (18,38 fps, 367894397 bájt). Három ellenőrzött grafika, 20 feliratblokk, 0,667 ms hosszeltérés. Közben külön próba négy elkészült részt hitelesített, az első hiányzónál megállt. A teljes ismételt összeállítás 7/7 részt újrahasznált, a 60 fps időrács és a másolt hangsáv lenyomata egyezett. A 720p szűrőlánc mind a 4015 nyers képkockája azonos volt egyben és részenként, beleértve a grafikai határokat. Ez nem igazol bitazonos képet két külön HEVC-kódolás között.

A feldolgozás alapértelmezett szakasza 600 képkocka, a 30 képkockánál rövidebb végdarab az előzőhöz kapcsolódik. A sérült és hiányzó részeket a rendszer újrakódolja. A megszakítás és azonos méretű sérülés automatizált próbája helyettesített kódolót használ. A 12:00:43 fejlesztői build az újraindítás utáni állapotot és a folytatásgomb helyét is javítja. A build aláírása és 144 teszt, továbbá a Swift és SRT ellenőrzések sikeresek. A legutóbbi láblécváltozás külön natív bejárása még nyitott. A szakaszolás többletköltsége mérendő, teljes epizódra nincs mérés. A teszt vízjeles, nincs éles feltöltés.

### 2026-12-24 · G2–G4, G9 – előzetes és blokkhelyreállítás

A feldolgozásból csak az újonnan sikeres, megnyitható, feliratos technikai előzeteshez lépünk át. A lejátszás kézi. Innen elérhető az árak ellenőrzése és az újraolvasás. A háttérben ellenőrzött jelentésnek a jelenlegi fotókhoz kell tartoznia. Az automatikus feldolgozás a forrás és a mentett szöveg ellenőrzése után folytatja a beolvasást. A kézi újraolvasás minden képet újra feldolgoz. Az OCR nem igazol árat.

145 offline Python-teszt, Swift jelenet- és ablakteszt (32 navigációs kombináció), aláírt arm64 build és visszacsomagolási ellenőrzés sikerült. Nyolc másolt fotó korábban mentett Vision-szövegével 301 sor, hiányzó jelentés újraépítése 0,035 s, bájtra azonos eredmény a frissen előállított jelentéssel. A régebbi jelentéshez képest a bolt és forrástípus mezők változtak. A közvetlen Vision-futtatás HEIC képnél SIGTRAP hibával leállt. Friss natív OCR és a teljes átmenet kezelőfelületi próbája még nyitott. Visszaállítás külön munkapéldányban a c1a8a6e forrásból, az eredeti projektek módosítása nélkül.

### 2026-12-24 · G3–G4 – natív Vision és részleges hiba

A natív M4 munkasor friss Vision-futtatása 5 HEIC és 3 PNG képpel 2,266 másodperc alatt sikerült. A közvetlen korlátozott folyamatban mindkét formátummal hibázott a Vision. A natív mérés a képolvasást igazolja, nem a teljes UI-t. Az új kimenetek elkülönített visszajátszásakor a harmadik kép hibáját szimuláltuk. A másik hét feldolgozása sikerült, a folytatás csak egy felismerést kért, majd mind a 301 sor megegyezett a hibamentes feldolgozással. Három fotónál a bolt ismeretlen, automatikus árigazolás nincs.

A Kimaradt képek beolvasása az ellenőrzött részleteket újra felhasználja. Az Összes újraolvasása mindent újra kér. Képenként 100 másodperc után a következő fotóval folytatódik a munka. Az üres, megszakadt vagy időtúllépéses beolvasás hiányos eredmény marad. A kézi ellenőrzés az első olvasható fotón indul. 146 offline Python-teszt és a Swift jelenet- és ablaktesztek sikeresek. A folytatás parancsa a helyi munkasoron teljes jelentéssel is sikerült. Visszaállítás külön f69ab16 munkapéldánnyal.

### 2026-12-24 · G4/G6 – szünetek megőrzése

Az új technikai előzetes a közös időtartamon belüli szüneteket megtartja. A beszéd után 450 ms, előtte 350 ms védett, a fennmaradó legalább 2200 ms csak javaslat. A Hosszabb szünetek panelen visszanézhető, új változatba vágható. A korábbi változat választható marad. A kivágás után az érintett javaslat eltűnik, a későbbiek ideje módosul. Régi tervekbe nem írunk. Helyi feldolgozás külső AI nélkül.

148 Python-teszt és Swift ablak- és jelenettesztek sikeresek. Aláírt arm64 fejlesztői archívum visszaellenőrizve. Hét mentett átiratból egyben három jelölt. A 65 s mintán mindhármat próbából kivéve 52,48 s hang maradt (2 519 040 minta), a képterv 3149 képkocka 60 fps mellett. A 3,33 ms kerekítési különbség fél képkockán belüli. Mind a 19 időhatáron belüli feliratsor megmaradt. Ez hangdekódolás és képterv, nem új videórender. Natív kezelési és vizuális ellenőrzés még szükséges. Visszaállítás külön 016bb5c munkapéldánnyal.

### G2 – navigáció, 2026-12-24

A teljes menügomb kattintható, az új oldal a tetején nyílik. A befejezett lépés és az aktív oldal külön állapot. A mappalista frissítése és a kijelölés mentése háttérben fut. Natív teszt a csak olvasható Haul projekttel, 123337-es fejlesztői példányban. Tíz egymást követő kattintás a feliratoktól távoli gombszéleken, mind az öt nézet kétszer megnyílt. Mindig egyetlen aktív gomb és azzal egyező oldal jelent meg. Egyetlen fejlesztői példány maradt nyitva. Visszaállítás külön 19e0f84 munkapéldánnyal.

### G2 – helytakarékos munkafelület

Az öt lépés saját címe a navigációban marad. A kérdőjel a kiválasztott lépéshez ad segítséget. Az állapot, a hibák és a fő művelet maradjon közvetlenül látható. A videó és a felirat az ellenőrző eszközök előtt jelenjen meg. A 123939-es natív buildben a korábbi v5 projekt alapablakán a külső görgetőterület nem igényelt görgetést, a feliratlista külön görgethető volt. A verzió, a 4K-váltó és a lejátszás elérhető, a súgó nyílik és Esc-re bezárul. További méreteket és más projektek hosszú listáit külön kell ellenőrizni.

### G8 – végleges Haul-csomag és csatornakapcsolat

A korábbi, végleges Final-vN Haul csomaghoz a Közzététel nézet a mentett Google-kapcsolatot használja. A technikai Studio 2 projektek feltöltése továbbra is szimulált. A fejlesztői példányban a végleges Haul privát és nyilvános megerősítése már valós műveletet indítana. A két ellenőrzés az új nézetben egyetlen Csatorna és csomag ellenőrzése gombbal indítható. A próba itt véget ér. Nincs automatikus feltöltés.

2026-12-24: natív 125306 build, API-csatorna egyezik a bejelentkezett YouTube Studio csatornával. A partnerprogram, videóoldali hirdetések és köztes hirdetések alapbeállítása aktív. A v5 videó, kép, fejezetek és SRT helyi vizsgálata sikerült. Három üres nyilatkozat, kikapcsolt jogi jóváhagyás, inaktív privát gomb. Videónként külön ellenőrzés kell. Token, felvétel, csatornaazonosító és API-válasz nem kerül Gitbe.

A szimulált API teszteli a csatornaváltást, csomagváltozást, hiányzó választ, bizonytalan videófeltöltés tiltását, felirat folytatását és az időzített videó védelmét. A zárolt, eredeti YouTube-segéd ugyanazt a helyi előzményt használja. Az állapotfrissítés kézi, újranyitás után újra ellenőrizd a kapcsolatot és a csomagot, majd kérj állapotot. Azonosító nélküli megszakadásnál kézi egyeztetés szükséges. A kézi ellenőrzések újranyitáskor alaphelyzetbe kerülnek. Nyitott: tartós feladatlista, automatikus állapotfigyelés, új projektek végleges kiadása és külön engedélyezett éles próba. Visszaállítás külön c67ca32 munkapéldánnyal.

### G2 – korábbi Haul projekt fájlnézete

Felvételek → Projektfájlok. Közös források és verzióhoz kötött kimenetek külön oszlopban. Natív ellenőrzés v5 → v4 → v5. Az öt videó, öt blokkfotó és három dm-kép megjelent. A v4 hiányzó adatlapja és indexképe letiltott, a v5 megfelelő fájljai ismét elérhetők. A teljes mappa Finderben nyitható, a lista csak az ismert médiamappákat és kimeneteket jeleníti meg.

### G2 – korábbi projekt állapota

A Feldolgozás és a navigáció a kiválasztott korábbi verzió helyi fájljai alapján jelez. AVFoundation ellenőrzi a végleges kép méretét, névleges képfrekvenciáját, időtartamát és a hangsáv meglétét. A többi fájlnál a Megvan nem üres helyi fájlt jelent. Teljes csomagvizsgálat külön, a Közzététel oldalon. Natív próba v5 → v3 → v4 → v5. A v3 csak előzetes, v4 4K60 és SRT, v5 ezenfelül kép és adatlap. A távoli publikálás helyi fájlból nem következik.

### G8 – a végleges Haul áttekintése és ellenőrzése

2026-12-24, aláírt arm64 fejlesztői példány, 13:41:39. A korábbi változat forrása a 5831c53 revízióban maradt meg. A helyi fejlesztői archívum visszabontás után is átment az aláírás-ellenőrzésen.

- A bal oldalon a kiválasztott végleges videó képe, hossza, címe, leírásrészlete és kattintható fejezetei láthatók. A teljes adatlap változatlanul megnyitható. Az időpontok a végleges videóhoz és annak magyar SRT-jéhez tartoznak. A fájllista négy elemét külön meg lehet mutatni a Finderben.
- A jobb oldali ellenőrzés a csatorna lekérése után a helyi csomagot vizsgálja. A megjelenítéshez tagolt szöveg nem kerül vissza a fájlba. A fájltartalom összehasonlítása a sorvégek egységesítése előtt történik. A feltöltő által nem kezelt órás vagy behúzott időpontokra a vizsgálat hibát jelez. A vágás, a végleges videó, az SRT, az adatlap vagy a kép változása új ellenőrzést és jóváhagyást igényel.
- Korábbi feltöltést csak az egyező csatorna, projekt, változat és csomag helyi bejegyzése alapján jelez. A nyilvános jóváhagyáshoz friss távoli állapot, öt kézi ellenőrzés és külön megerősítés kell. A technikai projektek továbbra is csak helyi szimulációt használnak.
- Natív próba a MacBookon. v5 → v4 → v5. A v4 hiányzó képét és adatlapját jelzi, a feltöltés tiltott. A v5 mind a kilenc időpontja látható görgetés nélkül 1280 × 820 pontos ablakban. A teljes adatlap megnyílt a záró szöveggel. A 01:05 és 17:16 időpontot külön próbáltuk, a megjelenő felirat egyezett az SRT-vel. A csatorna és a v5 csomag ellenőrzése sikerült. A lejátszó bezárása után az ellenőrzés eredménye megmaradt, nulla megválaszolt nyilatkozattal a feltöltés tiltott.
- 154 Python-teszt, az SRT és az önálló Swift jelenet-, ablak- és adatlappróbák sikeresek. A korábbi feltöltés folytatását szimulált adatokkal vizsgáltuk. Éles feltöltés vagy nyilvános közzététel nem történt.

### G8 – feltöltés előtti adatlap-szerkesztés

2026-12-24. Aláírt arm64 fejlesztői alkalmazás, 13:53:57. A visszabontott archívum és a helyi alkalmazás aláírása érvényes. A korábbi változat elkülönítve a 32c457f forrásából állítható elő.

- A YouTube-adatlap és a Közzététel nézet ugyanazt a helyi szerkesztőt nyitja. A külön mezők és a teljes szöveg együtt tartalmazzák a címet, leírást, fejezeteket, elköszönést és hashtageket. Minden epizód és változat külön másolatot kap. Az eredeti epizód érintetlen marad.
- A natív próbában az eredeti adatlap másolatát elkülönített, feltöltő nélküli projektben nyitottuk meg. Mind a kilenc fejezet elfért. A 00:03-as második fejezetnél a mentés tiltott volt. A kijavított 01:06-os időpont, a módosított cím és fejezetnév a teljes szövegben, a mentés után a Közzététel lapon és újranyitás után is megjelent.
- A mentés nélküli bezárást meg lehetett szakítani. A visszaállított szöveg bájtra egyezett az eredetivel, a módosított próbaszöveg külön előzményben megmaradt. Az üres tizedik sor hibajelzést adott, eltávolítása után visszaállt az eredeti kilenc sor.
- Az offline ellenőrzésben 159 Python-teszt, az SRT-ellenőrzés és a Swift jelenet-, ablak-, adatlap-, szerkesztő- és tárolási próbák sikerültek. Szimulált API-val a mentett cím és leírás került a privát kérésbe. A megváltozott csomaghoz a korábbi jóváhagyás nem használható. A másik csomaghoz tartozó helyi feltöltési előzmény nem jogosít újabb feltöltésre.
- A helyi Mentés nem módosít távoli YouTube-videót. Éles feltöltés és nyilvános közzététel nem történt.

### Beállítások és külön Dock-változat · 2026-12-24

A korábbi kiadási állapothoz képest külön, állandó azonosítójú Studio 2 fejlesztői változat készült. Az eredeti telepítést nem cseréli le. A Dock indítási célja ettől külön kezelhető. A G9 teljes kiadási kapuja továbbra is nyitott.

- A verify-studio.sh futásakor 159 Python-teszt, az SRT-ellenőrzés és a Swift-próbák sikerültek. Külön tesztek fedik a beállítások mentését, az ütközést, a sablonokat, a forrásszűrést, a hardverfelderítést és a régi előzetesek sorrendjét. A valódi projekt olvasási próbája öt változatot talált v5-től v1-ig.
- A helyi tesztprojekt szerkesztője csak a mentési feladat sikere után zárul be. A cím, leírás és teljes hossz Unicode-határértékeinek próbája sikerült. A korábbi Haul szerkesztője továbbra is külön piszkozatba ment.
- A beállítások ismételt megnyitása, a gyors lapváltás és a lejátszás aszinkron folytatása kiadási ellenőrzési pont. A tesztprojektekben az USB-másolás fizikai iPhone-próbája külön szükséges. A csatornaellenőrzés és a helyi beállítások nem indíthatnak feltöltést.

### Natív telepítés, beállítások és a régi Haul ellenőrzése · 2026-12-24

- Az Alkalmazások mappába került Szimi Studio 2 fejlesztői változat (15:06) aláírása érvényes. Öt ellenőrzött fájl tartalma egyezik az archivált példánnyal. A régi program megmaradt. Az eredeti tétlen alkalmazás szabályos bezárása után csak a Studio 2 futott.
- A Finderből indítva és újranyitva is a Haul v5 töltődött be. Az előzetes, a magyar feliratkereső és a végleges 4K60 elérhetősége megjelent. A hét beállítási lap kiválasztható. A tíz helyi eszköz- és mappaellenőrzés elérhetőséget jelzett. Ez nem új sebességmérés.
- A mentett 10 másodperces léptetés újranyitás után működött. A próba után az eredeti 5 másodpercet mentettük és ellenőriztük. A fogaskerék és a billentyűparancs is megnyitotta a beállításokat.
- A G9 H referencia négy fájljának mérete és SHA-256 lenyomata egyezik a korábbi helyi naplóval. A végleges HEVC videó 64 950 képkocka, 3840 × 2160, 60 fps, a hang és a kép hossza egyaránt 1082,5 másodperc. A magyar SRT 378 egymást nem átfedő, a videóba beleférő bejegyzést tartalmaz. A próba nem végzett új teljes dekódolást vagy feltöltést.
- A verify-studio.sh 168 Python-tesztje, az SRT-ellenőrzés és a Swift-próbák sikerültek. A kilenc új teszt az archívum, az aláírás és a Dock eltéréseit ellenőrzi.
- Nyitott maradt a két indítóikon és a Dockról végzett hidegindítás próbája. Az új rögzített indító célja helyes, az eredeti ikon is rögzítve maradt. A helyi ellenőrző ezt 2-es kóddal jelzi. A fizikai USB-próba és a Szimivel végzett használati próba továbbra is nyitott. Ez a fejlesztői telepítés nem zárja le a G9-et.

### Forrásválogatás és kivágás, 2026-12-24

| Terület | Ellenőrzés és eredmény | Még ellenőrizendő |
|---|---|---|
| G0–G2 | A régi indítógomb kikerült, a tartalék program és beállítások lenyomata változatlan. Az új arm64 csomag külön készül, a visszacsomagolt állomány kódaláírása érvényes. A fájlfigyelő felismerte az atomi cserét és a mappaváltást. | A telepített példány, az ablak és a Dock helyszíni próbája |
| G3 | Az öt valódi klip és nyolc kép előnézete 1,74 másodperc alatt elkészült az M4-en. A nyolc kép kihagyása és a visszavonás után az eredeti tizenhárom tétel visszaállt. Izolált tesztben a natív fájlklón módosítása nem érintette a forrást. | Fizikai telefon és SD-kártya |
| G3, G9 F | Megszakított másolás, ismételt kijelölés, idegen projekt, azonos méretű sérült fájl és ismételt import ellenőrizve. A Swift által rögzített átvételt a Python a kijelölés és a másolás közötti változásra is ellenőrzi. | Kábel tényleges leválasztása |
| G5, G9 D | Külön boltok, ismételt bizonylatsor, régi jóváhagyás, hibás egységár és két igazolt külön vásárlás szimulációja. A bizonytalan ár nem kerülhet a grafikai javaslatba. | Új epizód blokkjainak tartalmi ellenőrzése |
| G6–G7 | Valódi előzetes és 4K videó öt másodperces részéből a helyi próba egy másodpercet kivett. A négymásodperces minta két tartományának kép- és hanghatára azonos. Nem készült új epizód. Szintetikus képsor igazolta a kizárt első képkocka elleni védelmet. | Új videó teljes vágása és ismételt 4K-próbája |
| G8 | A szimulált feliratküldés előtt a Studio tartósan jelöli a műveletet. Bizonytalan kimenetelnél új indítás után sem küldi be ismét. | Az első valódi feltöltés külön döntés marad |
| G9 H | Mind a négy eredeti fájl SHA-256 lenyomata, 64 950 képkocka, 1082,5 másodperc, 3840 × 2160, 60 fps és mindkét változat 378 feliratblokkja egyezik. | Ez az ellenőrzés a referenciára korlátozódik |

Az offline ellenőrző 225 Python-tesztet és 14 Swift-tesztprogramot futtatott. A natív importpróbával és a G9 H ellenőrzésével együtt a teljes futás 89,63 másodpercig tartott. Minden ellenőrzés sikerült. A natív, eszközös, új epizóddal végzett és felhasználói teszt külön kapu marad. A fejlesztői próba sem privát feltöltést, sem közzétételt nem végzett.

A natív modell külön integrációs tesztje először megállt az új projekt létrehozása után. A befejezett létrehozási feladat foglaltsága átmenetileg megmaradt a nézetben. A javítás a tényleges zárat újra ellenőrzi a következő lépés indítása előtt. Az ismétlés három egymást követő futásban sikerült. A valódi StudioModel, a leválasztott munkás és az importáló motor futott három helyi, hang nélküli tesztklippel. Két külön projekt jött létre a várt tartalommal, az előző projekt és mindhárom forrás változatlan maradt. Ez az ellenőrzés a grafikus ablak nélkül fut.

### Félbemaradt import és kisebb ablak · 2026-12-24

A 16:11-es aláírt fejlesztői csomag külön kibontva is egyezik az archívummal. A teljes helyi ellenőrzés 93,45 másodperc alatt sikerült. Az összesen 228 Python-teszt és 15 Swift-tesztprogram mellett a G9 H referencia négy fájljának egyezését is ellenőriztük.

- A valódi öt klip és nyolc kép előnézete és a videók összideje 1,80 másodperc alatt elkészült. A kameraidők összege 2384,70 másodperc. A képernyőn kerekítve 39:45 jelenik meg. Ez a nyersanyag hossza a párhuzamos felvételekkel együtt.
- A helyi tesztben az első klip után egy hibás tesztkép miatt megszakadt az import. A Studio új modellpéldánya csak a hiányzó fájlt ajánlotta fel. Amíg a fájl hiányzott, a program nem indított importot. A helyreállított kijelölés után egy újabb, kifejezett indítás egyetlen fájlt vett át. A teszt háromszor egymás után sikerült és a teljes ellenőrzésben is lefutott.
- A korábbi projektben megmaradtak a kiválasztások. Új klip hozzáadása nem érvénytelenítheti egy már szerkesztett projekt vágását. Fordított sorrendű, másik projekthez tartozó vagy korábbi átvételi adatok nem zárhatnak le egy új importot. Két, a macOS által ugyanarra a helyre használt átmeneti útvonalat azonosként kezelünk.
- A felület 1100 pont alatt lenyitható sorba helyezi az elkészült fájlokat. A natív ablak és a gyorsbillentyűk próbája, a Dockból történő indítás, a fizikai telefon, az SD-kártya és a Szimivel végzett próba még nyitott. A modell újrapéldányosítása az ellenőrzött tesztfolyamatban történt, a grafikus alkalmazás telepítése és újranyitása külön ellenőrzés.

### Újraolvasás, folytatás és frissítés · 2026-12-24

A [frissítési és visszaállítási útmutató](UPDATE-STUDIO.md) elkészült. A hordozható teszt Linuxon 252 esetből 249-et sikeresen lefuttatott 2,413 másodperc alatt. A másolás Darwin clonefile hívással, az ébren tartott munkás és a natív alkalmazáscsere macOS-t igényel. Ez a részhalmaz önálló mérés, a korábbi Mac-futás eredményeihez nem adható hozzá.

| Terület | Ellenőrzött viselkedés | Nyitott próba |
|---|---|---|
| G5 és G9 D | Ugyanazon a képen egy sor az újraolvasáskor változó szöveggel és sorszámmal is azonos marad. A felismert üzlettel ütköző jóváhagyás ismét ellenőrzést kér. | Új blokkfotók valós Vision-felismeréssel |
| G7 és G9 F | Megszakított próbaexportból a sérült szakasz újrakészül. A közben kicserélt felvétel, az eltérő vagy idővonalon túlnyúló magyar felirat és az érvénytelen időtartam blokkolja az elfogadást. | Megszakítás és folytatás natív kódolóval |
| G8 és G9 G | A szimulált kérés elveszett válasza után a korábbi jóváhagyás nem használható fel újra. Eltérő csatorna, videó vagy felirat megállítja a műveletet. | Macen az SDK hálózatmentes próbája. Távoli feltöltés nem történt. |
| G9 frissítés | Ideiglenes mintákon 16 frissítési és 9 Dock-próba sikerült. Hibánál mindkét példány megmarad. Foglalt munkás és eltérő mentés esetén nincs csere. | Helyi aláírás, telepítés, Dock, indítás és újranyitás, eszközös import, G9 I és Szimi használati próbája |

### G7 és G9 F · HEVC helyreállítás valós kódolóval · 2026-12-24

A Linuxon futó FFmpeg 7.1.6 egy és 2,98 másodperces digitális csendnél hibás hangmintákat adott az AAC-kódolónak a loudnorm után. A 3, 3,01, 4, 5 és 10 másodperces kontroll sikerült. A közös előzetes- és próbaexport-hanglánc három másodperc alatt megtartja az eredeti jelszintet. A két határt a vágott hossz és a tényleges képkockaszám alapján egyaránt vizsgálja. A normál epizód hangkezelése változatlan.

- A hordozható teszt új futásában 251 sikeres és 3 kihagyott eset volt. Az új regressziós próba a három szakaszból összeállított néma AAC-t visszadekódolja, majd ellenőrzi a mintaszámot és a csendet.
- Külön próba Linuxon a Studio2 mappában a `python3 test_hevc_recovery.py` paranccsal, libx264 és libx265 támogatással. Csak az elkülönített tesztben cseréljük le a hardveres kódolót. A programban nincs szoftveres tartalék kódolás.
- A második kész rész után megszakítottuk a próbát és megrongáltuk az egyik tesztszakaszt. Újraolvasás után a rendszer egy részt felhasznált, kettőt kódolt. Az első helyreállítás 7,183 másodperc volt, mindhárom ép szakasz újrafelhasználása 1,198 másodperc. Mindkét kimenet 3840 × 2160, 60 képkocka, 1 másodperc, 0 ms sávhosszkülönbség és bájtra egyező SRT. A teszt ismert mintaképet és digitális csendet használ. Beszédszinkront és M4-teljesítményt ebből nem lehet megítélni.

### Telepített fejlesztői kiadás · 2026-12-24 22:13

A 00a9ed3 forrásból készült 20261224221314 arm64 kiadás telepítése a Finderrel történt. A parancssori telepítő a folyamatlista korlátozása miatt megállt. A 15:06-os alkalmazás és a korábbi Mac forrás külön mentése elkészült. A telepített program és a helyi archívum öt fájlja egyezik, a szigorú aláírás-ellenőrzés sikerült. A teljes offline ellenőrzés 100,09 másodpercig tartott, 270 Python-teszt és a Swift-próbák sikerültek. A négy v5 referenciafájl lenyomata változatlan.

- A Finderből indítva mind az öt nézet elérhető. Megnyitás után eleinte időtúllépést adott az automatizált felületolvasás. Előtérbe hozva, majd szabályos kilépés és újranyitás után a v5 előzetes, a 4K60 állapot, öt videó és nyolc kép betöltődött. Egy Studio-példány futott. A szüneteltetett lejátszás ugyanazt a mondatot követte a v5 65,3 s → v4 63,3 s → v5 65,3 s váltáskor.
- A csatorna és a v5 helyi csomag ellenőrzése sikerült. A három nyilatkozat megválaszolatlan maradt, a feltöltés letiltva. Sem feltöltés, sem publikálás, sem hirdetési állapot igazolása nem történt.
- A közvetlenül korlátozott folyamatban a VideoToolbox munkamenet nem indult el (−12903). A telepített alkalmazás saját háttérfolyamata elkülönített 4K tesztprojektben, szoftveres visszaesés nélkül 7,622 másodperc alatt 300 képkockát állított elő (39,36 kép/s). Független visszaolvasás igazolta a HEVC, 3840 × 2160, 60/1, 5,000 s, 300 kép értékeket és a fájl lenyomatát. Ez a mérés nem teljes epizódra vonatkozik.
- A Dock helyes Studio 2 hivatkozása mellett a régi ikon is rögzített. A Dock elérése időtúllépést adott. A közvetlen Dock-indítás, fizikai telefon és SD-kártya, új G9 I tesztanyag és Szimi használati próbája továbbra is nyitott.

### G7 és G9 F · Sérült 4K-gyorsítótár, 2026-12-25

- A folytatás csak normál fájlt olvas. A túlméretes, hibás szerkezetű vagy túl mély JSON-leíró, idegen fájlútvonal és névvel ellátott cső esetén az adott szakaszt újra kell készíteni. A régi videórészlet megmarad.
- Macen három valódi HEVC-szakasz elkülönített másolatán (300, 54 és 190 kép) mindhárom ellenőrzés sikerült. A második leíró sérülése után csak a második ellenőrzés utasította el a szakaszt.
- A helyreállítás automatikus tesztjében szimulált kódolóval egyetlen új szakasz készült, a következő menet már mindhármat újrahasználta. A natív megszakítás utáni újrakódolás külön próba marad.
- A régi Studio biztonsági tartalék. A Dockon csak a Studio 2 maradjon rögzítve. Az ellenőrzéshez futtasd a verify_dock.py programot a fejlesztői archívumok könyvtárával. A két alkalmazás aláírása érvényes, a régi ikon levétele továbbra is nyitott.

### G2 és G9 · Ikon és telepített felület, 2026-12-25

- A 20261225064026 kiadás telepített aláírása és az archívum egyezése ellenőrizve. Az eredeti ikon bájtra azonos. A Beállításokban vizuálisan ellenőrizve, a szürke keret eltűnt. A Dock egyetlen rögzített Studio-hivatkozása a Studio 2 alkalmazásra mutat. A Dock vizuális ellenőrzése időtúllépés miatt nyitott.
- 273 Python-teszt és a natív offline ellenőrzések sikeresek. A régi v5 négy lenyomata egyezik. Finderből indítva egyetlen példány futott. Mind az öt lap első kattintásra megnyílt, a privát feltöltés tiltva maradt. Visszatérés a v5 előzetesre sikerült.

### G8 · Háttérfeltöltés, 2026-12-25

- Telepített, aláírt Mac-kiadás 20261225065548. A Dock a telepített példányra mutat. A csatorna és a változat ellenőrzése sikeres. A három válasz üres maradt, a privát feltöltés gombja inaktív volt.
- 282 Python-teszt és a natív offline ellenőrzések sikeresek. A hordozható tesztfuttató Macen szándékosan a teljes helyi tesztet kéri. A v5 négy referencia-lenyomata változatlan.
- A valódi Google SDK helyi HTTP-utánzattal egyetlen POST után visszakérdezte az átvett tartományt, majd az 524288 bájtos teszt 262144. bájtpozíciójától folytatta az átvitelt. A leválasztott caffeinate folyamat a Macen az indító kilépése után is megtartotta a zárolást. Az időbecslés helyi mintája 3/5 GB, 80 Mbit/s, 60%, 3 perc 20 másodperc.
- A privát munkás nem fogad el nyilvános műveletet. A helyi állapot és az átviteli munkamenet bizalmas, nem kerülhet a projektbe vagy diagnosztikai naplóba. Automatikus újranyitáskor legfeljebb 24 órás aktív, azonos csomaghoz tartozó ismert munkamenet folytatható. Bizonytalan videóazonosító vagy felirat esetén nincs automatikus ismétlés.
- A videó és a magyar felirat állapotát legfeljebb 24 alkalommal, ritkuló ütemben olvassa vissza. A feldolgozott állapot önmagában nem igazolja a 4K-t vagy a bevételszerzést. Ezek és a jogok, minősítés, köztes hirdetések a konkrét videó YouTube Studio-oldalán ellenőrizendők.
- A Google 2026. november 2-i változása megszüntette az általános privát korlátozást. A program minden esetben explicit private értéket küld. https://developers.google.com/youtube/data/revision_history
- Nyitott az éles átvitel, a valódi hálózatkimaradás, a gép újraindítása, a futás közbeni Dock-jelzés és az engedélyezett értesítés próbája. Nem történt feltöltés vagy publikálás.

### G8 · Privát videó utóellenőrzése

A 20261225072127 kiadás Macen telepítve. Az offline tesztek között a YouTubeReview külön ellenőrzi a csatorna, csomag, videóazonosító és a lejárat szerinti elkülönítést. Az állapotfrissítés után a privát videó és a magyar felirat ellenőrzése sikerült, a kézi eredmények megmaradtak. A közvetlen hivatkozások megnyitása után az alkalmazás újbóli aktiválása csak olvasó állapotlekérést kér. Az alkalmazás nem következtet a 4K elérhetőségére vagy a hirdetési állapotra az általános feldolgozási státuszból. A nyilvános jóváhagyás nincs tárolva. Publikálási teszt nem történt.

### G8 · megszakítás és láthatóság

A vezérlés egyedi átvitelazonosítóra szól. A szünet és leállítás a kérések határán hat. A visszaszámlálás csak azonos csomagra és videóra érvényes, későn ébredő feladat nem küldhet kérést. Az időzítést UTC-ben ellenőrizzük. A visszavonás után külön lekérdezés igazolja a privát állapotot és az időzítés hiányát. Bizonytalan válasznál tilos automatikusan újraküldeni a közzétételt.

A helyi próbák szimulált YouTube-válaszokat és virtuális órát használnak. A tényleges láthatóságváltás és a megszakított hálózati feltöltés külön, erre engedélyezett tesztvideóval igazolható.

### G10 · Projekt- és tárhelykezelés

A project_storage.py a Studio konfigurációjából kapott helyi mappákat használja. Az alkalmazás csak azonosítóval és ellenőrzött pillanatképpel indíthat műveletet. A takarítás kizárólag kijelölt gyorsítótárakra és benchmark mappákra vonatkozik. A projekt lezárása külön megerősítést, a feltöltési bizonylattal egyező csomagot, azonos csatornát és feldolgozott nyilvános videót igényel. A YouTube-hozzáférés csak olvasás. Nincs automatikus törlés, nincs Kuka-ürítés.

A test_project_storage.py elkülönített könyvtárakkal, helyettesített YouTube-válaszokkal és teszt-Kukával fut a verify-studio.sh részeként. A működő NAS külön vizsgálható a NAS-próba gombbal. A teljes folyamat próbájához kizárólag kijelölt tesztprojektet használj. A tényleges másolás és a Kuka-hozzáférés külön ellenőrzendő az adott Macen.

### G2–G5 · Kijelölés, indítás és az első előzetes

A Hozzáadás a válogatást módosítja. A főgomb felirata mutatja, hogy külön projektbe vagy a megnyitott projektbe kerülnek a fájlok, és indul-e feldolgozás. A másik művelet egyetlen alkalomra felülbírálja az importbeállítást. A process feladat csak a legutóbbi sikeres import és ellenőrzött helyi fájlok után futhat. A felület függő kijelölés közben nem indítja el a régi készlet feldolgozását.

Egy felvételnél a főhangból magyar átirat, külön SRT és technikai előzetes készül. Több videónál a kamerák ellenőrzése és a főhang kiválasztása szükséges. A külön hang csak az igazolt közös időre használható. A szünetjavaslat és az OCR-találat külön megerősítést igényel. A javított blokkárhoz tartozó kártyát újra jóvá kell hagyni. A fotó fejlécének hiányában az üzletet a program nem találja ki. A nyomtatott összeg az akciók ellenőrzéséig javaslat.

#### Ellenőrzés 2026. 12. 25.

- A verify-studio.sh végigfutott. A kétkamerás próba a kézi és az automatikus indítást is ellenőrizte. Külön tesztek vizsgálták a másolást, a párhuzamos feldolgozás megelőzését, a félbeszakadt import helyreállítását és az eredeti fájlok védelmét.
- Elkülönített, natív alkalmazásból indított 12 másodperces próba az M4-en. Vision egy fotóról 39 sort olvasott be. Az új szabályokkal ugyanazokból a sorokból 16 termékjavaslat készült, automatikusan igazolt ár nélkül. MLX large-v3 a GPU-n 6,64 mp, az átírás előkészítéssel 9,16 mp, az előzetes és az ellenőrzés 3,29 mp. Ezek részidők, a rövid próbából nem becsülhető meg egy teljes epizód ideje.
- A 1280 × 720, 60 fps H.264/AAC előzetes végig dekódolható. Hat különálló, időrendben illeszkedő SRT-bejegyzés készült. A felület automatikusan az előzeteshez lépett. A nyelvi pontosság kézi ellenőrzést igényel.
- A telepített csomag egyezik az ellenőrzött archívummal, az aláírás és a Dock-hivatkozás rendben. Az indítás utáni felületlekérdezésnél előfordult időtúllépés. Az ismételt ellenőrzéskor a Felvételek és a Feldolgozás közti lapváltás működött.
- A külön futtatott G9 H referencia-ellenőrzés négy egyező fájlt talált. Nem történt éles feltöltés, közzététel vagy végleges export. A teljes többklipes vágást és a fizikai USB-importot ez a próba nem igazolja.

## 2026. 12. 25. • Reels és az import egyértelműsítése

A változtatások indoklását és a részletes, megvalósítás előtt rögzített lépéseket a [REELS-TERV.md](REELS-TERV.md) tartalmazza. A használatot a [SZIMI-UTMUTATO.md](SZIMI-UTMUTATO.md) foglalja össze.

- Az ellenőrzött Mac-kiadás azonosítója 20261225094104. Az alkalmazás és az ellenőrzött archívum tartalma egyezik. A Dock egyetlen Studio-hivatkozása a telepített példányra mutat.
- A teljes verify-studio.sh próba 359 Python-teszttel és a natív Swift-ellenőrzésekkel sikerült. Ebből a Reels modul 22 tárolási, verzió- és hibakezelési, 8 részletkeresési és 7 renderelési tesztet kapott. A Swift teszt mesterséges videóval, a tényleges Python-hídon át mentett, kódolt és újranyitott egy álló próbát. A projekt állapota bájtra változatlan.
- A forrásválasztó, a szűrt projektek kezelése, a megszakadt import helyreállítása, a hang nélküli és egyetlen hangos videóra vonatkozó következő lépés és a kétkamerás szinkron próbája is sikerült. A párok ellenőrzése a felületi újrarajzolás helyett a háttérben beolvasott, ellenőrzőösszeggel egyeztetett mérésre támaszkodik.
- Az eredeti v5 végleges és előzetes videójának, illetve mindkét magyar SRT-nek a lenyomata egyezik a megőrzött referenciával. A parancssori próbában a hardveres kódoló nem volt elérhető. A szoftveres tartalék megoldás 7,43 másodpercnyi teljes képet 3,68 mp alatt, 5,13 másodpercnyi középkivágást 2,84 mp alatt készített el. A teljes kép megőrzi a szélső grafikákat, a kivágott nézetet ellenőrizni kell.
- A végleges filmhez a vele egyező magyar SRT kell. Másik verzió vagy nyers forrás nem helyettesíti a hiányzó fájlt. A csak előzetesként elérhető anyag és az új motor technikai vágása kizárólag láthatóan jelölt próbát ad. A vázlat képkivágása és feliratképe közelítés, a Kész lapon a kódolt állomány látszik. A borítókép egy eredeti exportkocka.
- A Reels-művelet idejére a helyi folyamat gátolja az üresjárati elalvást. A Studio ablakát az export végéig hagyd nyitva. A teljes gép újraindítása után nincs automatikus folytatás. Félbemaradt vagy utólag módosított fájlt nem jelölünk késznek. Az eredeti minta sértetlen marad, a kiválasztott vázlatból újrakezdhető a munka.

### Valódi v5-próba és az ellenőrzés közben talált hibák

- A Studio saját Swift-hídja a végleges 4K videóból és a hozzá tartozó feliratból három álló videót mentett a Macen. Az egyes részletek hanghossza 22,906 mp, 27,733 mp és 27,487 mp volt. A kódolással együtt mért helyi feldolgozási idők 10,60 mp, 12,95 mp és 13,31 mp, összesen 36,86 mp. A parancssori próba libx264-et használt. A mérésből nem következtetünk a VideoToolbox sebességére.
- Az eredmény mindhárom esetben H.264, 1080 × 1920, 30 kép/mp, AAC. A külön magyar feliratokban 8, 10 és 11 blokk van. A három videó egy-egy képkockáján ellenőriztük a tájolást és a felirat helyét. A jelöltek témáját és vágási pontjait közzététel előtt a kész videó lejátszásával ellenőrizd.
- Az első visszaolvasáskor két csomag hiányosnak látszott. A macOS a szöveg mentése után módosította a fájl metaadatait. A korábbi fájlokat érintetlenül hagytuk, az ilyen kísérőszöveget a mentett címből és leírásból újra előállítva bájtonként ellenőrizzük. Új csomagban mind a négy fájlhoz lenyomat készül, a változatlan adatfájlokat nem kell minden mentéskor újraolvasni. Javítás után három aktuális és nulla hiányos eredmény jelent meg a visszaolvasási próbán.
- A macOS mintavétele alapján a korábbi fejlesztői kiadásban a beállítások mappájának megnyitása megakaszthatta a főszálat. A frissítés a helyi beállításokat és a korábbi munkamenetet a háttérben olvassa. Az első olvasás alatt nem indul párhuzamos frissítés. Ha a projektmappa nem érhető el, a rendszer újrapróbálást kínál. A hiányzó mappa, újbóli elérés és a mentett beállítások visszaolvasása közös natív tesztet kapott.

### 2026. 12. 25. • A Reels szerkesztő használati próbája és pontosításai

- Az első telepített Reels-kiadásban lejátszottuk mindhárom v5-részletet. A harmadik fájlról visszalépve az első vázlat volt kijelölve. A javítás a vázlat azonosítójához és a forrás idejéhez köti a nézetváltást. A vágáson kívülre eső időpontot a legközelebbi szélre korlátozza. A lejátszás átveszi a Studio hangerő-beállítását.
- A vázlat változása már mentés előtt is látszik az exportoknál. Az archiválás nem teszi elavulttá a videót. Túl hosszú cím vagy szöveg esetén a hibás vázlat közvetlenül elérhető. Hiányzó videó megnyitásakor visszakapjuk a vázlatot és ismét exportálhatunk.
- Az elkülönített macOS-felületpróba 32 másodperces mesterséges forrással futott. A kezdőpont 60 ms-ról 560 ms-ra állításakor megjelent a feliratsort megszakító vágás jelzése. Az Igazítás 120 ms-ra állította a kezdőpontot. A cím módosítása, mentés, export, szerkesztés utáni állapot, bezárás, újranyitás, archiválás és visszaállítás működött. Az exportjelzőn 4% és 78% is leolvasható volt. A 27,83 másodperces, 7 feliratos próbavideó feldolgozása VideoToolbox kódolóval 4,31 másodpercet vett igénybe. Ez külön mérés, nem a hosszú v5 teljesítményadata.
- Mindhárom valódi v5-részlet és a technikai próba teljes kép- és hangfolyama hibamentesen dekódolható. A hang és a kép hosszának legnagyobb különbsége 13 ms volt. A v5-részleteket nem töltöttük fel.
- Finder-metaadat módosítása esetén az első megnyitáskor készített helyi lenyomattal ellenőrizzük a filmet és a feliratot. A meglévő mappa és az eredeti azonosító marad, ha csak a metaadat módosult. Az azonos méretű és módosítási idejű, de eltérő tartalmú film külön kerül. A v5 gyűjtemény első indexelése 2,675 mp, következő betöltése 0,010 mp volt a helyi Python-feldolgozóban. A három csomag aktuális maradt, a vázlatfájl bájtonként változatlan volt.
- A rendszerbeállítások bekapcsolt Dokumentumok és hálózati kötet hozzáférést jeleztek. A Tevékenységfigyelő mintájában a projektlista első könyvtármegnyitása a háttérszálon várakozott. A főablak válaszképes maradt. Az új változat nyolc másodperc után felkínálja a konfigurált stúdiómappa kiválasztását. Az elavult olvasási eredményt elveti, és csak a pontosan egyező mappát fogadja el. A késleltetett megnyitás, rossz mappa, helyes mappa és visszaolvasás tesztje átment.
- A 20261225175609 kiadás natív ellenőrzései és 362 Python-teszt sikeresek. A G9 H próba négy eredeti lenyomatot, 64 950 képkockát és 378 feliratblokkot igazolt. Az Alkalmazások mappában a telepített program aláírása és tartalma megfelel az archívumnak, a Dock egyetlen Studio-ikonja erre mutat. Az új várakozási nézet a telepített kiadásban megjelent. A valódi mappaválasztást és a v5 legutóbbi telepítés utáni betöltését a Macen külön ellenőrizni kell.
