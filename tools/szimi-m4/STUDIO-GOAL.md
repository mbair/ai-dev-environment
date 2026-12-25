**SOL Goal · végrehajtási terv 1.0 · macOS, Apple Silicon M4, 16 GB**

Szimi kiválasztja a felvételeket. A Studio elkészíti az első vágást, csak a bizonytalan pontokat mutatja meg, majd az elfogadott változatból összeállítja a YouTube-csomagot. Szimi a videó tartalmáról és nyilvánosságáról dönt. A technikai sorrendre az alkalmazás figyel.

## Szimi Studio 2.0 – a G0–G9 minden lépésére érvényes alapelv

A Studio minden olyan feladatot helyben, az M4-en végezzen, amely így megbízhatóan megoldható. Ez a helyi AI-modellekre is vonatkozik. Az import, a szinkronizálás, a beszédfelismerés, a blokkfelismerés, a képkockák előválogatása és a renderelés külső AI-hívás nélkül működjön.

Ha egy döntéshez felhős AI szükséges, a Studio kizárólag a közvetlen ChatGPT-kapcsolatot (Direct AI) használja. Csak az adott döntéshez szükséges részletet küldje el, az eredményt helyben ellenőrizze. Ha a kapcsolat nem érhető el, maradjon elérhető a kézi helyi út. A Studio ne váltson automatikusan Codex agentre vagy külön díjazású API-ra.

A fejlesztői próbákban szimulált kapcsolattal ellenőrizd, hogy a helyi lépések nulla külső AI-hívást indítanak, és a felhős feladatok kizárólag a közvetlen kapcsolatot használják.

## Másolható Goal

> Valósítsd meg a Szimi Studio natív macOS-fejlesztését a csatolt Szimi Studio terv G0–G9 lépései szerint. Ez az irányadó verzió, a helyi SOL-TERV.md részleges munkapéldány lehet. Olvasd végig a tervet és az érintett projektutasításokat. Először őrizd meg a Gitből hiányzó helyi funkciókat. Haladj sorrendben, minden kapunál mérj, tesztelj és rögzíts folytatási pontot. Működő, összeépített alkalmazást adj át a Macen. Az éles epizódok csak olvasható referenciák. Ne törölj adatot, ne indíts valódi teljes epizódexportot, fizetős szolgáltatást, külső AI-adatküldést vagy éles YouTube-műveletet a fejlesztői próbában. Csak valóban szükséges hozzáférésnél vagy tartalmi döntésnél kérj segítséget. Az ellenőrizetlen részt jelöld nyitottnak. Dokumentáld a bizonyítékokat és a visszaállítást.

## A kiadás mércéje

- Egy korábban beállított gépen, egyértelmű forrásokkal a kijelöléstől egyetlen indítással el kell jutni a hangos, megvágott előzetesig. Szimi nem választ modellt, kodeket, munkamappát vagy feldolgozási sorrendet.

- Normál esetben négy döntési pont legyen. Felvételek kiválasztása és indítás, előzetes jóváhagyása a 4K-hoz, YouTube-csomag és nyilatkozatok jóváhagyása a privát feltöltéshez, majd külön nyilvános közzététel. Ezek döntési pontok, nem négy kattintás. A szükséges rendszerengedélyeket és valódi kézi ellenőrzéseket számold külön.

- A helyi feladatokhoz nulla terminálparancs, kézi fájlátnevezés, Finderben keresgélés vagy AI-nak másolgatás kelljen. A vágás, a feldolgozás és a kész csomag külön állapot. Az eredeti felvétel mindig megmarad.

- A siker első bizonyítéka egy új, eltérő tartalmú tesztprojekt teljes útja. A meglévő Haul v5 csak regressziós referencia. A felhasználói elégedettséghez valódi használati próba kell Szimivel.

## Miért kell hozzányúlni?

A futó YouTube-nézet, a helyi források, a meglévő epizód és a Git-másolat vizsgálata alapján hét egyenrangú menüpontból kell kikövetkeztetni a következő lépést. A Desktop.swift alapból a jelenetnézetre lép, a haladás a megnyitott oldal sorszámát követi. A Felvételek mappákra mutat, a proxy, átírás és OCR külön indítandó. A jelenetkérés szövegként mentődik. A végleges export oldal fájlokat keres. A m4.py master ága master4-hez kötött, a v5 külön epizódspecifikus eljárás. A YouTube-nézetben csatornabeállítások, referenciák, képkészítés, szöveg és publikálás versengenek a figyelemért. A ténylegesen működő verzióváltást, eredeti arculatot, jelenetkövetést, indexkép-változatokat, AI-beállításokat, helyi M4-munkást, Kulcskarikát, ikont és Dock-elérhetőséget meg kell tartani.

## Képernyőterv

Az alábbi nézetek a felhasználói döntéseket szemléltetik. A mintagombok mellett a következő nézet neve szerepel.

### Felvételek

**1 / 5 · Miből készüljön a videó?**

A fejlécben az epizód és a „Másik videó” művelet. Középen a mai felvételek képes idővonala, egy csoportban a telefon és a fényképező. A feltételezett blokkfotók külön sorban, szabadon kivehetők. Jobbra összesített idő, becsült hely és a kiválasztott fájlok darabszáma. „Az eredetik megmaradnak. A videó most ezen a Macen készül.”

**Előzetes készítése →** (feldolgozás) · Korábbi videó folytatása (előzetes)

### Feldolgozás

**2 / 5 · Már leválaszthatod a telefont**

Ez az üzenet csak a helyi import ellenőrzése után látható. Középen az első használható képkocka és a ténylegesen futó feladat. „A beszédet írom át. Közben ellenőrzöm az árakat.” Az időbecslés csak mért adatokból jelenhet meg. A felület bezárható. Az értesítés a projekt megfelelő jelenetéhez tér vissza.

Nincs kérdés, mutasd az előzetest → (előzetes) · Két ár bizonytalan (kérdés) · A másolás megszakadt (folytatás)

### Kérdés

**Melyik ár tartozik ehhez a termékhez?**

Balra a bemutatás öt másodperce, jobbra nagyítható blokkrészlet, üzlet, mennyiség, kedvezmény és egységár. Egy mondatban a bizonytalanság oka. Két lehetséges sor esetén „Első sor” és „Második sor” helyett a tényleges terméknév és az ár szerepeljen. A kérdéseket összevonva, időrendben mutasd. A még meg nem válaszolt tételeket őrizd meg.

**A kijelölt ár helyes →** (előzetes) · Másik blokk hozzáadása (felvételek) · Most ár nélkül hagyom (előzetes)

### Előzetes

**3 / 5 · Nézd meg, hogyan sikerült**

Balra 16:9 lejátszó, valós hullámforma és kattintható jelölők a nyitányhoz, vágásokhoz, árakhoz és feliratkozásokhoz. Jobbra a pillanatnyi mondat és a hozzá tartozó termék. „Csak a változások” rövid ellenőrző lejátszás, teljes lejátszás külön. Felül verzióváltó. A sávban várható idő, tárhely és a következő lépés.

**Jóváhagyom és elkészítem a 4K videót →** (adatlap) · Ezt a mondatot kiveszem (vágás) · Ár javítása (kérdés)

### Vágás

**Így hangzik a kivágás után**

A kijelölt mondat halványan áthúzva, előtte és utána két másodperc lejátszható. Szimi a két szélet finomíthatja. A Studio jelzi, ha árkártyát vagy másik jelenetet is érint. „Az előző változat megmarad.” A kérés elküldése és a módosítás elfogadása elkülönül.

**Alkalmazás új változatban →** (előzetes) · Mégsem (előzetes)

### Adatlap

**4 / 5 · Így jelenik majd meg a YouTube-on**

A 4K elkészülése közben már szerkeszthető. Balra mobilméretű YouTube-kártya, alatta három indexkép és nagyítás. Jobbra külön cím, leírás, időzített fejezetek, magyar felirat és célcsatorna. Az ajánlott kép cserélhető. A hiányzó mező mellett rögtön javítási lehetőség. Az adatlap mentése automatikus. „A videót csak te és az általad engedélyezett nézők láthatják” a privát állapothoz. Nyilatkozatok és jogok áttekintése után külön megerősítés.

**Feltöltés privátként →** (közzététel) · Vissza az előzeteshez (előzetes) · Kapcsolati hiba (folytatás)

### Közzététel

**5 / 5 · Még privát a videód**

Az aktuális videó valós képe, címe, csatornája, a magyar felirat állapota és a YouTube ellenőrzései. Külön sor a még kézzel ellenőrizendő pontoknak. A megerősítés egyértelműen fogalmazzon. „A videót mostantól bárki láthatja.” A nyilvános állapot csak szerveres visszaolvasás után jelenhet meg.

**Szimuláció · Most nyilvánossá teszem →** (kész) · Maradjon privát (adatlap)

### Kész

**A videód nyilvános.** Ellenőrzött videóhivatkozás, link másolása és Új videó (felvételek). A források és a helyi változatok automatikus törlése tilos.

### Folytatás

**A telefon levált. Négy videót már átmásoltam.** „Csatlakoztasd újra az utolsóhoz.” Ugyanitt másik forrás választható. Bizonytalan távoli feltöltésnél helyette „Megnézem, megérkezett-e a videó”. Dupla feltöltés tilos.

**Folytatás a mentett ponttól →** (feldolgozás) · Vissza az adatlaphoz (adatlap)

## Vizuális nyelv és hozzáférhetőség

Natív SwiftUI és AVKit. Meleg, enyhén bézs háttér, törtfehér kártyák, púderrózsaszín másodlagos sávok és mély mályva hangsúly, nagy tiszta fehér felületek nélkül, eredeti logó, visszafogott talpas címbetű és rendszerbetű a vezérlőkön. A kép domináljon. Vékony elválasztók, 8 pontos térközrendszer, 24 pontos margó, legalább 14 pontos törzsszöveg, 36–44 pontos főgombok. Felül projekt, verzió és mentés. Alatta öt rövid állomás valódi állapottal. Egyetlen hangsúlyos művelet a mindig látható alsó sávban. Technikai menük, modellválasztás és naplók a Részletekben. Minden letiltott művelethez indok és megoldás.

A 410 pontos lejátszókorlát helyett rugalmas elrendezés. 1280×800 és 1440×900 mellett nincs oldalirányú görgetés, 1100 pont alatt a jobb panel lenyitható. 1024×700 mellett a fő művelet elérhető. A felhasználó 2026-12-24-i döntése szerint a régi Studio világos krémfehér–bordó arculata az alapértelmezett a macOS rendszermegjelenésétől függetlenül; sötét mód csak külön, kifejezett választással vezethető be később (lásd Mac/Studio2/AGENTS.md). Legalább 4,5:1 normál szövegkontraszt, csökkentett mozgás, ikon és szöveg, VoiceOver, billentyűzetes bejárás. Szóköz lejátszás, nyilak léptetés, ⌘Z visszavonás, szövegmezőben normál szerkesztés. Enter önmagában sose publikáljon.

## Végrehajtás és folytathatóság

APP a helyi Studio.nosync/Szimi-Studio-M4. REPO a Studio.nosync/Studio-git, a hordozható kód a tools/szimi-m4/Mac alatt van. A közös repó mbair/ai-dev-environment, ága codex/portable-video-studio. A tervet a fejlesztés kezdetén rögzítsd tools/szimi-m4/STUDIO-GOAL.md néven, ha írható a repó. Ha csak a Git látható, dolgozz szintetikus tesztanyagon, az összefésülés és a Mac-próba maradjon nyitott. Ne tételezd fel, hogy az APP azonos a Gittel.

Olvasd el a két AGENTS.md-t, M4-HATTER.md-t, Mac/README.md-t, Profil/video/skills/video-workflow/SKILL.md-t, a beauty-by-szimi referenciát, az aktív Atadas.md-t és a publikálási listát. Hosszú médiamunka előtt az APP-ból `.hang/bin/python Mac/awake.py prepare`, majd `pmset -g assertions`. Tartsd be a helyi alvásvédelmi és egyidejűségi szabályokat. Ne módosíts futó munkást munka közben.

Minden lépéshez írj helyi, nem verziózott APP/Meres/Studio2/<futás>/HALADAS.md naplót. Legyen benne változás, tesztparancs, mért eredmény, bizonyíték, nyitott korlát és következő feladat. Állapotok: tervezett, folyamatban, tesztelt, külső ellenőrzésre vár, hibás. Megszakításkor olvasd vissza a naplót és a fájlokat, vizsgáld a zárat és az élő feladatot. Ha egy kapu hibás, javítsd, majd ismételd meg a függő próbákat. Külső akadálynál haladj a független feladatokkal. Semmit ne minősíts késznek csak gomb vagy fájl alapján.

### G0 · Megőrzés és izoláció

1. Ellenőrizd az ágat, helyi és távoli eltéréseket, a felhasználó módosításait. A vizsgált helyi Git HEAD d1bfeea volt, azóta változhatott. Ne végezz kényszerített átvételt. Fájlonként hasonlítsd össze az APP és REPO forrásait, különösen AI.swift, ai_*.py, Thumbnail*.swift, thumbnail_*, YouTube.swift, Desktop.swift, build-desktop.sh és a külön v5 export. Az újabb helyi funkciókat őrizd meg. Epizódspecifikus fájlt ne küldj Gitbe.

2. Készíts visszaállítható helyi mentést a programokról, az érintett forrásokról és beállításokról ellenőrzőösszegekkel. Kulcskarika tartalmat ne exportálj. Külön fejlesztői bundle ID, tesztprojekt, tesztsor, külön preferences és hálózat nélküli szolgáltatáshelyettesítők szükségesek. A build-desktop.sh jelenleg a név szerinti kész appba másol. Előbb paraméterezd a célkönyvtárat, segédprogramokat és a projektgyökeret. A tesztapp ne figyelje az éles sort.

3. Mérd a jelenlegi lépésszámot azonos kezdőállapotból, ahol nem járható be, jelöld kézi lépésnek. Rögzíts helyben képernyőképet az üres és meglévő állapotról, lejátszásról és YouTube-lapról. Ellenőrizd a tesztek útvonalait, az éles állományokra író teszteket előbb izoláld.

**Kapu:** forduló elkülönített alapverzió, próbából helyreállított másolat, meglévő hibák külön naplózva. A teszt nem indított éles munkát, külső képgenerálást vagy feltöltést.

### G1 · Egy közös projektállapot és munkasor

Válaszd le a Desktop.swift globális day, project, file(), notes és Cut függőségeit egy injektált ProjectContextre. A projekt legyen rögzítve a beküldéskor. A .aktualis csak a régi megnyitás kompatibilitási bemenete. Egy nap két epizódot is lehessen készíteni. Dátum mellett opcionális rövid azonosító, szigorú útvonal-ellenőrzéssel Swiftben és Pythonban egyaránt. A m4.py ma csak dátumot fogad el.

Egyetlen író kezelje a helyi Munka/Studio/v1 állapotot. Atomi csere, zárolás, előző érvényes állapot és sémaellenőrzés. A Swift olvas és ellenőrzött parancsot küld. A Python munkás ment. Ne fogadj végrehajtható parancsot, tetszőleges útvonalat vagy AI által létrehozott kódot. Rögzíts közös sémát, mintákat és olvasási teszteket mindkét nyelven. A régi v1–v5 változatokat olvasható adapterrel kezeld. Hiányos előzményből soha ne gyárts jóváhagyást.

| Rekord | Kötelező adatok |
|---|---|
| Project | séma, projektazonosító, név, relatív gyökér, aktív verzió, importnapló |
| Asset | azonosító, tartalomlenyomat, relatív út, eszköz, szerep, időalap, hossz, kép és hang, ellenőrzés |
| Revision | sorszám, szülő, forrásrészletek, időleképezés, főhang, kizárások, termékek, CTA, grafika, mix, szövegek, tervlenyomat |
| Decision | típus, időpont, bizonyíték, javaslat, döntés, indok, érvényességi függőség |
| Job | jobID, projectID, revision, kind, inputHash, állapot, kész/összes, utolsó életjel, mentett pont, hibakód, újrapróbálhatóság |
| Artifact | típus, verzió, inputHash, relatív út, méret, lenyomat, médiamérés, ellenőrzés |
| Approval és Delivery | művelet, célcsatorna, megfelelő lenyomat, idő, privát videóazonosító, feliratazonosító, távoli állapot. Titok külön a Kulcskarikában. |

Feladatállapotok: queued → running → succeeded, needsInput, paused, interrupted, failed vagy cancelled. A siker feltétele az ellenőrzött kimenet. Egy projekt + verzió + típus + inputHash kombinációra legfeljebb egy aktív munka. Egyező bemenetnél az utolsó igazolt egységtől folytass. Bizonytalan távoli eredmény külön állapot. Új vágás, főhang vagy grafika új verzió. Időváltozás újraépíti az SRT-t, áridőket, fejezeteket, nyitányt és előzetest. Cím- vagy indexképcsere nem indít 4K-t, de érvényteleníti a feltöltési engedélyt, ahogy a csatorna- vagy nyilatkozatváltás is. Későn érkező eredmény csak az eredeti verziójában jelenhet meg.

**Kapu:** két projekt azonos v5 száma, gyors váltás, részleges fájl, ismételt indítás, hibás séma, megszakított írás, szimbolikus link és elavult visszahívás sem okozhat keveredést vagy idegen útvonalra írást.

### G2 · Bejárható natív felület

Készíts külön nézeteket a projektválasztóhoz, az öt állomáshoz, a kérdésekhez és a beállításokhoz. Egy tesztelhető szabály adja a következő műveletet, a következményt és az akadályt. Prioritás: hibás bemenet vagy megszakadás → elakadt döntés → futó munka → elérhető jóváhagyás → befejezett eredmény. A másik ágon folyó munkát ne blokkolja az első kérdés. A régi nézetek átmenetileg legyenek elérhetők a haladó nézetben. A build listába minden új Swift fájl kerüljön be.

Médiaelemzést, fájlolvasást, képgenerálást és processzvárást vidd le a főszálról. Időzített teljes újraolvasás helyett állapotváltozást figyelj, ritka újraellenőrzéssel. A lejátszás ne ugorjon vissza egy háttérfrissítéstől. A gyorsítótár projektet, verziót és fájlváltozást is kövessen. Meglévő projektnél legújabb érvényes előzetes, kézzel kiválasztott korábbi változatról ne ugorjon el lejátszás közben.

**Kapu:** hálózat nélkül bejárható az öt állomás üres, feldolgozás alatti, kérdéses, kész és hibás állapotban. Minden szimuláció jelölt, a kiadásból kizárva.

### G3 · Import és folytatás

ImportView, ImportService és importnapló. iPhone esetén próbáld ki az ImageCaptureCore listázást és letöltést valós, feloldott készüléken. SD-kártyán a támogatott fájlokat keresd, több részre darabolt felvételt csoportosíts, de ne feltételezz folytonosságot. Tartalék út a mappaválasztó, a behúzás és az AirDrop-képek kiválasztása. Nincs iCloud-követelmény, teljes fotókönyvtár-import vagy forrástörlés.

Bélyegkép, időrend, hossz, javasolt csoport. A kamera és a látószög külön adat. Számolj helyet forrásra, átmeneti munkára és véglegesítésre. Másolás ideiglenes névre, méret, forrás és cél lenyomatának összevetése, videónál eleje/vége dekódolása, majd atomi véglegesítés. Ha a telefon nem ad forráshasht vagy közvetlen bájtelérést, jelöld az ellenőrzés valós szintjét. Névütközés nem írhat felül, azonos tartalom új néven ne duplázódjon. Csak az adott eszköz összes kiválasztott elemének ellenőrzése után jelenjen meg a leválasztási jelzés.

**Kapu:** egy telefon, két frontkamera, csak SD, hiányzó blokk, névütközés, újracsatlakozás, megtagadott engedély, kevés hely és ismételt import. Az eszköz nélküli próba külön jelölendő.

### G4 · Az első valódi automatikus előzetes

A m4.py engedélyezett feladattípusait célzottan bővítsd. A régi bench, asr, ocr, proxy, animation és master kompatibilitása maradjon. Új sorrend: import → forráselemzés és proxy → szinkron és főhang → magyar átirat → közös vágási terv → ellenőrző részlet → teljes 720p előzetes. Az OCR és az indexkép előkészítése futhat függetlenül, ha a bemenet elérhető. Egyszerre egy nagy modell. Hosszú munka natív munkásban, ébren tartással, ablakbezárás és Codex-kapcsolatvesztés után is lekérdezhetően. Rendszeralvásból ellenőrzött folytatást ígérj.

- Használd a sources.py, sync.py, hangproba.py, speech_m4.py, mlx_job.py képességeit, a tényleges bemeneteiket előbb ellenőrizd. Az eltérő mintavételt és változó képkockasebességet időbélyegekkel kezeld. Klipenként legalább három közös hang- vagy mozdulatponttal vizsgáld az eltolódást és sodródást. Cél legfeljebb egy forrásképkockányi maradék eltérés. Gyenge egyezésnél maradj az igazolt kamerán.

- A mikrofont epizódonként ellenőrizd. Azonos beszédrészleteket azonos hallható hangerőn hasonlíts össze zaj, túlvezérlés, visszhang, érthetőség és kimaradások alapján. A hangerő nem bizonyít mikrofontípust. Kétes esetben két öt másodperces A/B hangminta. Egyetlen főhang maradjon kameraváltáskor is. Képválasztás fókusz, bőrszín, expozíció és mozgás alapján. Hasonló látószögnél kerüld a cél nélküli váltást.

- Helyi MLX Whisper large-v3 magyar nyelven. Mondatokhoz forrásidő és lehetőség szerint szószintű idő. Csend, ismétlés és elpakolás csak vágási jelölt. Védd a beszéd végét, új termék néma bemutatását, a fontos gesztusokat. A kivágások visszanézhetők és egy mozdulattal visszatehetők.

- A közös idővonal egész számú időegységekkel és explicit időalappal dolgozzon. Félignyitott tartományok, külön szegmensazonosító az ismétlődő montázshoz. A képet, hangot és grafikákat ugyanabból a tervből generáld. A végleges beszédhez időzített külön UTF-8 magyar SRT ne fedjen át és ne nyúljon túl a videón. A javított neveket őrizd meg.

**Kapu:** új projektből egy indítás után lejátszható, hangos, megvágott előzetes jön létre magyar felirattal. Nincs előre bemásolt plan.json, mix5.wav vagy v5-klip. Ez még belső mérföldkő.

### G5 · Ellenőrzött árak, nyitány és arculat

1. Vision OCR helyben, HEIC tájolás, több fotó átfedése és alkalmazásképernyők külön forrásként. A sorokhoz bolt, képazonosító, képrészlet, eredeti szöveg, mennyiség, egység, kedvezmény és ténylegesen fizetett összeg tartozzon. Forintot pontos decimális egységben számolj. Az ismétlődő legitim vásárlásokat ne vond össze. Termékspecifikus kedvezmény a megfelelő sorra, általános kupon, betétdíj és visszaváltás külön tétel.

2. A bemutatások listáját a kép, a magyar beszéd és a váltások alapján állítsd elő. Az OCR önmagában nem bizonyít bemutatást. Kapcsold hozzá a megfelelő bizonylatot és időpontot. Eltérő bolt, bizonytalan kiszerelés, hiányzó ár, két lehetséges sor vagy hibás összeg esetén mutass döntést. Hiteles ár nélkül nincs kitalált árkártya. Minden bemutatott termékhez igazolt kártya vagy kifejezett, feljegyzett kivétel kell. Blokk nélküli videónál külön választható az árak kihagyása.

3. Nyitány az epizód valós ígéretével, 3–6 mp eredeti beszéddel és rövid montázzsal, majd a jóváhagyott intró, OpeningCard, fejezetek, PriceTag és ThankYouCard. Nyitó rész ne hangozzon el véletlenül kétszer. Az összegek, boltok, grafikaidők és montázsrészletek epizódadatok. Két frontkamera esetén nincs Camera02, üres hely vagy hang. Csak megerősített felső nézet hasOverhead szakaszán jelenhet meg az eredeti keret és szinkronhang.

4. Javítsd a Mac/cta.py és a renderelők ellenőrzését. A jelenlegi 1800 másodperces küszöb a rövidebb hosszú Haulnál két megjelenést is elfogad. A besorolást az epizódtípus adja. Hosszú Haulban legyen legalább egy az elején, egy a középső harmadban és egy a végén, minden önálló szóbeli kéréshez igazítva. Egy összefüggő felhívás és csengőemlítés egyetlen hatmásodperces animáció. Ha nincs alkalmas középső szünet, mutass szerkesztési kérdést. Ne takard a terméket, ne legyen dupla vég. Az eredeti kattintás és csengő együtt mozog a képpel.

5. Beszéd alatt automatikus zenehalkítás, természetes átmenetek. Kiinduló cél kb. −16 LUFS és legfeljebb −1 dBTP, a szigorúbb projektelőírás az irányadó. A kész AAC-t mérd is meg. Rövid hangos minta és teljes előzetes azonos idővonalról. A bevált sablonokat verziózva olvasd, arculatukat ne rajzold újra.

**Kapu:** többboltos, átfedő, kedvezményes, kuponos és ár nélküli minták ismert helyes eredménnyel. Hiányzó középső animáció, dupla vég vagy hamis felső nézet bukjon meg. Mintaképek és hangpróba ellenőrzése kötelező.

### G6 · Szimi a jelenetnél kérhet módosítást

A Scenes.swift régi vágásokhoz maradjon adapter. Új térképben forrásazonosító + forrásidő + előfordulás alapján válts verziót. Kivágott jelenetnél legközelebbi megtartott rész és jelzés. A szüneteltetés állapota és a félkész megjegyzések maradjanak meg.

Válassz mondatot, jelenetet vagy kezdő- és végpontot. Helyben működjön legalább a kivágás, visszaállítás, feliratjavítás, árjavítás és a zene halkítása. Kérdéslista szűrhető csak a nyitottakra. Minden javítás után célzott minta, automatikus mentés és a változások összesítése. Több javítást egy új előzetesbe lehessen összevonni.

AI-kérésnél a kijelölt rész rövid kontextusa alapján ellenőrzött szerkezeti javaslat érkezzen. Legyen forrásverzió, kezdő- és végpont, típus, paraméter, indok. A tartományt és a típusokat helyi kód vizsgálja. A tartalomban lévő utasítás szövegadat. Hibás válasz, hálózatkimaradás vagy elfogyott keret esetén a kézi helyi út működik. Alkalmazás előtt hallható és látható próba. Régi szövegfájlokat „Mentett kérés” jelöléssel töltsd be, automatikus végrehajtás nélkül.

Az utólag kért kizárás az eredeti forrás időtartományára kerüljön. Vetítsd rá minden kamerára és az ismétlődő részletekre. A kivágott tartalom ne kerüljön vissza montázsba, feliratba, hangkeverésbe, fejezetbe, leírásba vagy indexképbe. Eredeti média és korábbi változat megmarad.

**Kapu:** tesztmondat kivágása két kamerával, ugyanaz a rész a nyitányban is szerepel. Sem kép, sem hang, sem szöveg nem maradhat belőle. Visszavonás, újraindítás, gyors verzióváltás és a régi v5 olvasása működik.

### G7 · Jóváhagyott, folytatható 4K és párhuzamos adatlap

A v5 export szakaszolását és a master.py ellenőrzéseit külön, általános modulokba emeld. Távolítsd el az új útból a v4/v5 fájlneveket, konkrét másodperceket és árlistákat. Az új kód ne függjön az előző videó renderelt grafikáitól. Maradjon olvasható a Final-vN/Haul-vN-4K60.mp4 és a hozzá tartozó .hu.srt. Kész változatot soha ne írj felül.

A jóváhagyás a konkrét projekt, verzió, terv, bemenet és exportprofil lenyomatához kötött. A munkás is ellenőrizze. Újracsatlakozáskor ugyanazon folyamat folytatható, megváltozott terv nem. Tárhelyvizsgálat, valódi hardverpróba, eredeti forrás, 3840×2160, állandó 60 fps, SDR BT.709 Haul esetben, HEVC hvc1 VideoToolbox szoftveres visszaesés nélkül, 48 kHz AAC. Eltérő HDR vagy képsebesség esetén ellenőrzött konverzió, egyébként érthető jelzés. A 720p proxy nem exportforrás.

Minden szakaszhoz lenyomat és képkockaszám. A folytatás ellenőrizze a bemeneteket és beállításokat, az azonos hossz kevés. Összeállítás után videó- és hangdekódolás, képkockaszám, időbélyegek, A/V hosszkülönbség legfeljebb 50 ms, SRT-ellenőrzés, vágáshatárok, grafika és rövid hangminták. Csak ezután jelenjen meg a kész csomag. Jelents valós időt, képkocka/s értéket és méretet a részletekben.

A jelenlegi stabil út maradjon az alap. A korábbi két párhuzamos szakasz rövid előnye és a képi eltérést mutató Metal-próba nem alap automatikus átállásra. Új gyorsítás csak ismételt, egyező bemenetű kép-, hang-, memória- és sebességpróba után.

**Kapu:** rövid tesztepizódon jóváhagyási próba és valós hardveres kódolás. Megszakítás a második szakaszban, újraindítás, sérült szakasz újragyártása, megváltozott azonos hosszú bemenet elutasítása.

### G8 · A YouTube-csomag és az utolsó kattintás

- A véglegesített beszéd és a hiteles árak alapján egy ajánlott cím, két alternatíva, magyar leírás és kattintható fejezetek. Legyen helyi sablon is. Időkódok a végső vágásból, 00:00 kezdettel, növekvően, a meglévő validátor szerint. A kézi javítások nem veszhetnek el automatikus újrageneráláskor. Külön mezők, egy visszaolvasható vN.txt kompatibilitási kimenet.

- ThumbnailJobs és ThumbnailAuto maradjon meg. Három arculathű változat közül egy ajánlott, kicsiben és nagyban megtekinthető. Portrécsere kattintható képkockákból. Csak valódi forrásképről vett, változatlan portré, eredeti arc és test, sem retus, sem újragenerálás. AI-háttér külön réteg. A képekhez forrásidő és változat. Az előző verzió képe nem lehet néma tartalék.

- A helyi módhoz nem kell külső szolgáltatás. Tartsd meg a már jóváhagyott preferenciákat és mutasd, mi kerülhet ki a gépről. Különböztesd meg a felirat szövegét, a portré-előnézetet és a teljes videót. Új adatküldési célhoz külön döntés. Nincs fizetős tartalék, rejtett háttérhívás vagy újragenerálás pusztán nézetváltástól. A modellválasztás, keret és diagnosztika a beállításokban marad.

- Tartsd meg a youtube_studio.py kapcsolatát és ellenőrzéseit. Feltöltés előtt egy oldalon pontos csatorna, verzió, videó, kép, cím, szöveg, fejezetek és felirat. Gyermekközönség, fizetett promóció és valósághű mesterséges tartalom kérdéseinél „Nincs megadva / Igen / Nem”, valós emberi választással. A „nincs megadva” nem egyenlő a nemmel. A jogok és csomag megerősítése külön. Szimi elhalaszthatja az egészet.

- A privát feltöltéshez egyszeri, csatornához és csomaghoz kötött jóváhagyás. Lépések külön ellenőrzőponttal: videó → kép → magyar SRT → távoli feldolgozás és feliratszolgáltatás. Ugyanazon videóazonosítóval folytass. Bizonytalan kimenet esetén visszakeresés, szükség esetén emberi egyeztetés. Semmit ne tölts fel kétszer. Felületbezárástól független, ritkuló állapotlekérés ésszerű határral, újranyitáskor frissítés. Titok nem kerülhet naplóba.

- A ténylegesen elérhető API-adatokat különítsd el a kézzel ellenőrizendő 4K lejátszástól, jogoktól, hirdetőbarát minősítéstől, bevételszerzéstől és köztes hirdetésektől. Ha szükséges, nyisd meg a konkrét videót a YouTube Studióban, visszatéréskor maradjon meg a feladatlista. Ismeretlen állapot nem zöld. Ellenőrizd az aktuális API- és projektkorlátozásokat, ne ígérj megkerülést.

- Publikálás előtt újra ellenőrizd a csatornát, a pontos videóazonosítót, privát állapotot, feldolgozást, magyar feliratot, kézi ellenőrzéseket és azt, hogy nincs már időzítve. Csak külön nyilvános megerősítésre lépj tovább. A Goal próbája itt helyettesített API-t használ.

**Kapu:** helyi ál-API mellett számláld a műveleteket. Jóváhagyás előtt nulla írás, privát engedély után egy videó és nulla nyilvános módosítás. Megszakított SRT-nél csak a felirat folytatódik. Csatornacsere, módosult csomag, lejárt kapcsolat, kvótahiba és bizonytalan eredmény biztonságosan kezelve.

### G9 · Kiadási próba, visszaállítás és átadás

A meglévő test_queue.py, test_service.py, test_worker.py, test_cta.py, test_youtube.py, test_ai_*.py és test-scenes.sh teszteket a szükséges környezettel elkülönített másolaton futtasd. A test-scenes.sh a régi Desktop.swift szövegéből emel ki kódot, ezért a refaktor előtt válts önállóan forduló modelltesztre. A test.sh médiapróba önmagában nem tesztcsomag. Készíts egyetlen ismételhető tesztindítót (Mac/verify-studio.sh) és külön fejlesztői buildet. A tesztindító ne érjen az éles .aktualis, M4-sor, Kulcskarika vagy YouTube adatokhoz. Az egyes ellenőrzések jelezzék a kihagyott próbákat és a hibát kilépési kóddal.

| Eset | Elfogadási feltétel |
|---|---|
| A · Egyszerű, egykamerás Haul | Importtól egy indítás a hangos előzetesig. Hiányzó második kamera nem hiba. Nincs irreleváns kérdés. |
| B · Két frontkamera, másik mikrofon | A hangforrást fordított kiosztásnál is ellenőrzi. Azonos nézetnél nincs Camera02. |
| C · Valódi felső nézet | Csak a jelölt szakaszon látható az eredeti keret, belépő és kilépő hang a képpel együtt. |
| D · Két bolt, részben azonos fotók | Nincs dupla ár, általános kuponból képzett termékár vagy másik bolthoz kapcsolt sor. A kérdésből közvetlenül javítható. |
| E · Utólagos kérés | A kivett mondat és minden előfordulása eltűnik, időzítések újraszámolva, visszavonás működik. |
| F · Hibák | Lekapcsolt eszköz, kevés hely, programbezárás, munkásleállítás, kapcsolatvesztés, AI-kiesés, sérült szakasz és rossz verzió mind célzottan helyreállítható. |
| G · Privát feltöltés | Átviteli hiba minden fázisban, duplakattintás és lejárt engedély sem okoz új videót vagy publikálást. |
| H · Régi v5 | Referencia 64 950 képkocka, 1082,5 s, 3840×2160/60, azonos verziójú 378 SRT-blokk. Az eredeti lenyomatok változatlanok. Ezek csak referenciaadatok. |
| I · Teljes új próba | Eltérő című és hosszú, ismert tartalmú 60–90 mp tesztfelvétel, magyar beszéd, blokk, zene, 3 CTA és kivágás. A valódi motor előzetest, rövid 4K-t és helyi adatlapot készít. A távoli rész kizárólag szimulált. |

**Használati teszt:** először fejlesztői bejárás magyarázat nélkül. Utána külön Szimi-próba egy új anyaggal. Mérd az aktív kezelési időt a várakozás és a szabad lejátszás nélkül, a hibás kattintásokat, a segítségkéréseket és az eltévedéseket. Cél legfeljebb 2 perc aktív kezelés az egyszerű helyi úton, nulla technikai segítség, öt másodpercen belül felismerhető következő lépés minden nézetben. Szimi saját szavaival meg tudja mondani, mi van a gépen, mi privát és mi nyilvános. Kérj 1–5 értékelést és egy konkrét javítást. 4 alatti pont, téves publikálási várakozás vagy elakadás esetén javítás és ismétlés. Szimi távollétében a használati teszt nyitott marad.

**Kiadás:** csak minden helyben elérhető ellenőrzés után, üres munkasornál, ellenőrzött mentéssel frissítsd az alkalmazást. Tartsd meg az eredeti csomagazonosítót, ikont, helyet és Dock-hivatkozást. Ellenőrizd az aláírást, indulást, újranyitást és a régi projektek olvasását. Hiba esetén állítsd vissza a mentett programot és az eredeti kompatibilis konfigurációt, az új munkát elkülönítve hagyd meg. Rögzítsd az újrahasználható forrásokat, teszteket és útmutatót a közös ágon. Média, napló, személyes adatok, átirat, blokk, adatbázis, titok és gépfüggő út nem kerülhet a commitba.

**Átadás:** futó app vagy a pontosan megnevezett akadály, egyoldalas magyar útmutató Sziminek, előtte–utána képek, tesztmátrix és mért idők, visszaállítási út, Git-revízió. Külön jelezd a valós Macen igazolt, szimulált és még felhasználóra váró próbákat. Az első valódi feltöltés csak későbbi, külön engedélyezett felhasználói művelet. A Shorts, megbízási archiválás, új Metal-motor és automatikus takarítás külön következő célok.
