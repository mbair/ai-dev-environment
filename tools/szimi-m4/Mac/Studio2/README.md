# Szimi Studio 2 — fejlesztői mérföldkő

Ez párhuzamos, natív SwiftUI alkalmazás és Python munkás, nem az éles Studio cseréje. Az eredeti alkalmazás és a régi projektek megmaradnak. A fejlesztői build külön CFBundleIdentifier-t és saját projektgyökeret kap. A technikai próbák helyben futnak. A korábbi, végleges Haul-csomagokhoz külön Google-ellenőrzés és két jóváhagyáshoz kötött éles művelet érhető el. Automatikus forrástörlés nincs.

## Beüzemelés fejlesztőnek
A telepített Studio gyökeréből, ellenőrzött arm64 környezetben:
```sh
bash Mac/Studio2/verify-studio.sh
bash Mac/Studio2/build.sh "$PWD/Meres/Studio2/dev"
```
A build kiírja a külön alkalmazás helyét. Finderből nyitható meg. A natív app alatt futó caffeinate gyermekfolyamat a helyi modell- és videómotort indítja. A sandboxolt Codex shell nem fér feltétlenül hozzá a Metalhoz; ne értékeld sikertelen shell-próbát natív GPU-hibaként. A készülék fedelének lezárását a caffeinate nem akadályozza meg.

## Kipróbálás
- **Új üres projekt**: adj nevet, válassz helyi médiafájlt vagy mappát; az egyszerű forrásnál import után a technikai próba elindul. Több kameránál a szinkronhangok összevetése készül, a képi/főhang-döntés még manuális.
- **Feldolgozás**: az aktuális munka valódi státusza. Fájlmásolás megköveteli a tartalomlenyomatot, videóeleje/vége dekódolását és szabad helyet. Ismételt tartalom nem duplikálódik. Az importált forrás az eredetivel nem keveredik.
- **Előzetes**: egykamerás technikai vágás, nyers MLX magyar SRT és kattintható mondatok; egy mondat új változatba kivágható, régi változat visszaválasztható. A megmaradt rész feliratszegmensei újraidőzítettek. A részben átvágott mondat szövege nem kerül automatikusan vissza; korrektúra szükséges.
- A **YouTube-adatlap** és a **Közzététel** lapról közös szerkesztő nyitható a korábbi Haul-változatokhoz. A vN eredeti fájljai érintetlenek maradnak.
- A **Közzététel** lapon az új technikai projektek helyi szimulációt használnak. A kész Haul-változatnál a kép és a fejezetek a végleges videót nyitják meg a hozzá tartozó felirattal. A **Csatorna és csomag ellenőrzése** a Google-kapcsolatot és a helyi fájlokat vizsgálja. A privát feltöltés és a nyilvános közzététel itt valós művelet, külön megerősítéssel.
- A **Beállítások → Haladó** lapon rövid, nem publikálható 4K60 VideoToolbox-próba indítható megfelelő tesztprojekttel.

## Állapot és biztosítékok
- `projects/<id>/state.json` séma 1; egyetlen fájlíró zárral és atomi cserével. Előző állapot: `state.previous.json`. Hibás séma esetén nincs automatikus felülírás. Új dátum + rövid véletlen azonosító. Külön forrás-, munka- és verziókönyvtár.
- A dolgozó nem fogad shell-kódot. A könyvtárbejutást és a symlinkeket ellenőrzi. Önálló log a fejlesztői könyvtárban; nem kerül a megosztott repóba. A nagy modellekhez elkülönített zár.
- Az első előzetes **technikai** jelölésű; nem kész arculati Haul. Az editorial.py tiszta validátor (nem automatikus termékfelismerő, és még nincs bekötve a teljes render-/feltöltési kapuba). A hosszú Haul típusa kötelező eleji–középső–záró CTA-t követel, ellenőrzött termékárat, valódi felülnézetet és tartalmi átnézést.
- Ismeretlen vagy gyenge hangegyezésnél nem talál ki mikrofont vagy képváltást. A multicam modul három ponton jelölt eltolódást és sodródást mér; a vizuális ellenőrzést nem helyettesíti.
- HEVC 4K60 mini benchmark max. 5 másodperc, `-allow_sw 0`; teljes dekódolás és formátumellenőrzés. Nem tartalmaz teljes Remotion arculatot, ezért nem extrapolálható közvetlenül egy teljes Haulra.

## Kiadás előtt nyitott (nem kész)
ImageCaptureCore valódi feloldott iPhone import; többkamerás képi idővonal és független jóváhagyott főhang; új termékek és blokkárak tényleges tartalmi párosítása; teljes Remotion grafika+zene a forrásvideón; feliratkorrektúra és jelenetleképezés teljes regressziós mátrixa; általános arculatos 4K master a már próbált technikai szakaszcache-sel; teljes YouTube-csomag és privát/nyilvános jóváhagyási kapu éles adapterének bekötése; alkalmazásbezárás- és újraindítás-próba; sérült szakasz helyreállítása; Szimi valódi használati próbája. E részfeladatok az irányadó STUDIO-GOAL.md G0–G9 kapui szerint folytatandók. Nem szabad az éles alkalmazást felülírni amíg ezek a kapuk nem teljesülnek.

A régi AI/indexkép modulok az eredeti alkalmazásban megmaradtak. A fejlesztői build nem indít külső AI-hívást. A shared repóba csak a forrás, a fiktív tesztek és e leírás kerülhet; egyetlen valódi média, OCR, átirat, tesztlog vagy hitelesítő adat sem.

## Natív próbamérések és kameraválasztás
- A kamerák összevetése után minden importált kamera felvétele közvetlenül meghallgatható a Feldolgozás képernyőn. Az explicit kiválasztás csak egykamerás technikai próbát készít a kiválasztott kamerán lévő képpel és hanggal; a választást a projekt rögzíti. Nem állítja, hogy a két felvétel igazoltan szinkronban van.
- A külön animációs katalógus az 5 jóváhagyott Remotion komponenst importálja; a natív 6 másodperces CTA-próba 360 képkockát állított elő 31,446 mp alatt, 720p60-ban. Kép és hangsáv dekódolva; vizuálisan ellenőrzött feliratkozási képkocka, -12,3 dB csúcshang. A teljes 23 másodperces katalógus fiktív árat mutat és nem kész epizód. Felülnézetet a mintában szándékosan nem mutatunk.

## 2026-12-23 folytatás — új funkciók
- USB-katalógus (ImageCaptureCore): explicit eszköz- és fájlválasztás, helyi egyedi ideiglenes mappa, szabadhely- és méretellenőrzés, eredetik törlése és felülírása kikapcsolva. A telefon nem állt rendelkezésre; a valós letöltési kapu nyitott. A Macre másolt fájlok a szokásos ellenőrzött importon mennek át; a telefon forráshashét nem ismerjük.
- Feliratkorrektúra: a forrásszegmenshez rögzített javítás új változatot és SRT-t készít a képfájl újrakódolása nélkül; későbbi vágásnál a javított átiratot használja. Az eredeti SRT és a kép megmarad. Az új technikai változatok között forrásidő-alapú pozícióváltás, azonos kameránál.
- Blokkárak: Vision OCR nyers, koordinátás visszaolvasás és nagyítható eredeti fotó; külön ellenőrzött termék, kupon, betétdíj, visszaváltás. Tesco nyomtatott sorokból óvatos javaslat, nem igazolt fizetett ár; az ember ellenőrzi a kedvezményeket és árakat. Több fotó átfedésének teljes deduplikációja és termék-jelenet párosítás nincs kész.
- Technikai 4K export: 1–90 s korlát, 5 mp szakaszok, ellenőrzött forráshash + tartomány + profil szerinti cache, 60 fps HEVC hvc1 VideoToolbox szoftveres visszaesés nélkül, egybefűzött forráshang normalizálása. 544 képkocka: első futás 14,725 mp, ismétlés 2,492 mp (3/3 szakasz újrahasználva), A/V eltérés 33,33 ms. A teljes produkciós render és grafika még nem integrált.
- 23 s arculati katalógus: 105,3 mp renderidő, 1380 képkocka, 720p60, hang és teljes dekódolás sikeres; nyitókártya, fiktív ár, feliratkozás és zárókártya képkockái vizuálisan ellenőrizve. Nincs felülnézeti jelenet vagy éles média.
- Új verzióhoz helyi YouTube-piszkozat: három változatlan videóképkocka, cím/leírás/fejezetek, kiválasztott kép; a technikai csomag nem feltölthető. A képek még nem márkázott professzionális indexképek. A szerkesztett adatlap nem indít 4K-t.
- A delivery_trial.py kizárólag helyi mock API próbára való. Jóváhagyás, csatorna, csomagváltozás, bizonytalan videó- vagy feliratlétrehozás, távoli eredmény és külön nyilvános jóváhagyás egységtesztje; nincs Google-kliens vagy éles hálózati hívás. A régi Studio éles YouTube-folyamata érintetlen.

## 2026-12-24 — szinkronhang, árjelenetek és összetett arculati próba
- A független főhang explicit kép- és hangforrást, biztos hárompontos egyezést, azonos jelenet hangmintáinak meghallgatását és jóváhagyást igényel. A főhangot a kép időalapjára illesztett PCM, forráslenyomat és lefedettség alapján használja az átírás, a technikai előzetes, vágás és export. Mesterséges 450 ms eltolásból -450 ms visszamérése, három >0,9999 korreláció, nulla maradék; az A/B hangminták elkészültek. A natív, független főhanggal készített teljes technikai előzetes még tesztelendő.
- A PriceLinkView egy ellenőrzött blokkterméket az adott változat jelenetéhez kapcsol, minimum 5 s, egzakt egységár, átfedés kizárása és forrásérvényesség. A tesztelt árkapcsolat még nem vezérli a produkciós renderelést; a hasonlósági javaslat nem jóváhagyás.
- A rövid összetett arculati fejlesztői próba 3811 képkocka, 63,5167 s, 720p60; valódi elkülönített forrás, demonstrációs 4 s nyitány, eredeti 5 s intró, OpeningCard, fiktív ár, három CTA, eredeti zárókártya és meglévő zene halkítva. Első képverzió kb. 4 perc 55 s; egy 83 ms A/V eltérés helyesen elutasítva. Explicit hangvágás és lenyomat-ellenőrzött képi cache után 4,63 s teljes futás, A/V eltérés 0,667 ms, -15,31 LUFS, -1,48 dBTP; egy átvágott felirat korrektúrára vár. TECHNIKAI TESZT, nem kész epizód; a nyitány időpontja nem szerkesztői döntés.
- A navigáció és kiválasztott projekt/verzió helyi munkamenetben megmarad; a próbarender külön nyitható meg. Az új kód teljes offline tesztindítója sikeres, a natív SwiftUI build aláírva. A legújabb UI megnyitása során a távoli kapcsolat megszakadt; a tényleges GUI-regressziót még el kell végezni. Éles alkalmazás, projektek és YouTube-hitelesítés nem módosult.

### Kijelölt rövid 4K-próba jóváhagyása
A YouTube-adatlapon a kiválasztott 1–90 s technikai előzeteshez külön jóváhagyással kérhető 4K60 próba. A munkás a projekt, verzió, forrás, szerkesztési terv, illesztett főhang, előzetes és felirat lenyomatát, valamint az exportprofilt ellenőrzi. Az eredmény verzióhoz kötve elérhető marad, de nem válik publikálhatóvá. Valós izolált v3 próba: 544 képkocka, 2,658 s (3/3 korábban ellenőrzött VideoToolbox-szakasz), A/V 33,33 ms, kép és felirat hash visszaellenőrizve. A diagnosztikai próba továbbra is elkülönített. A valódi produkciós master nem kész.

## 2026-12-24 07:12 — leválasztott munkás, arculati javaslat és helyi indexképek
- `dispatch.py`: a natív UI a szigorúan engedélyezett engine-parancsokhoz tartós, privát helyi kérést ír, külön munkamenetben caffeinate-tel felügyel, és a globális worker-zárat az engine gyermek is örökli. Második feladat nem indul a futó mellett. A valódi elkülönített 544 képkockás, cache-elt jóváhagyott 4K60 próba a beküldő folyamat SIGTERM leállítása után is elkészült 2,643 mp alatt; mindkét kimenet a verzióhoz mentődött. Ez nem igazolja a teljes rendszer-újraindítás utáni automatikus folytatást vagy a fedél lezárását. Az UI a tényleges zárat olvassa.
- `review_brand.py`: ellenőrzött ár-jelenet kapcsolatokból és magyar SRT-ből számolt nyitányhatár, árkártyák, három CTA-jelölt, felülnézet csak megerősített forrás esetén (ebben a fejlesztői útban nincs ilyen). Ár nélküli anyagból nem talál ki árat; CTA-jelölt nem szóbeli bizonyíték. A valós 52,5 mp testprojektből 4,3833 mp nyitány, 3811 képkockás terv, három CTA, nulla ár; a terv natív UI-ra bekötve. Render a sandboxolt Chromium SIGABRT hibáján megállt. Az előző natív arculati katalógus és demó nem azonos e tervvel; új teljes natív render még nyitott. A 49–79 mp korlát változatlan. Az ár/receipt módosítás elavulttá teszi a tervet.
- `metadata_suggest.py`: helyi, igazolt termékjelenetekből rövid címjavaslat, leírás és megfelelő időzítésű fejezetek; ha nincs ellenőrzött adat, nem talál ki terméket. Meglévő kézi szöveg nem íródik felül.
- `ThumbnailLayout.swift`: három helyi 1280×720 JPEG natív arculat, teljes eredeti képkocka arányos méretezése, nem generált és nem retusált arc. A valós teszt v3 hat képe visszaellenőrizve, a három új 152–156 kB, eredeti három és kézi szöveg megmaradt. A képkocka manuálisan a lejátszás adott pontjáról is kiválasztható; 2,000 mp pozíció sikeres valós próba. Az automatikus arckifejezés-rangsorolás még nem része az új helyi útvonalnak; a régi AI modul megmaradt. Új arculat külön gomb, és minden új vizuális változat csak piszkozat.
- A fenti modulok teljes offline tesztindítója sikeres, arm64 SwiftUI app fordítása és codesign ellenőrzése sikeres. A natív app UI-próba és a produkciós master/éles YouTube integráció még nyitott; nem frissítjük az eredeti alkalmazást.
- 07:15: a kijelölt média egyetlen `prepare` feladata automatikusan megpróbálja az új blokkfotók Vision OCR-jét (a videótól függetlenül). Csak fotónál nem indít kameraelemzést/MLX-et. A valódi izolált HEIC másolat hash-e egyezik; a sandboxolt Vision ismét hibát adott, amely a projektben külön sikertelen OCR-jobként megmaradt. Az eredeti másolata ellenőrzött; natív újraolvasás szükséges. A bizonylatsor azonosítója stabil ugyanazon forrásképen új projekt-szkennelés után, korábbi azonosítók migrációs megtartásával. Külön fotón gyanúsan azonos név/üzlet/ár/mennyiség/egység esetén külön vásárlás bizonyítása szükséges; nem automatikus összevonás. Rescan és átfedő blokkfotó szintetikus teszt sikeres. A normál footer az elérhető arculati terv, próbarender és indexképek irányába vezet.

### Kétkamera: képminőség (2026-12-24)
A `picture_quality.py` csak ellenőrzött hárompontos hangegyezés után mintáz három, egymásnak megfeleltetett időpontot. Expozíciós szélsőértékeket és képrészletességet mér; csak nagy eltérésnél tesz óvatos javaslatot, nem azonosít mikrofont vagy arcot, és nem vág automatikusan. A javaslat külön jelenik meg a főhangtól, a forrásválasztás továbbra is megerősítendő. Elemzési algoritmusazonosító: 3 (a régi 2-es eredmények olvashatók, az újraelemzés új eredményt készít). Valós 12 s képből mesterséges 450 ms eltolás: mindhárom mintapár 450 ms eltéréssel, egyértelmű képelőny nélkül. Valós kétkamerás, nem biztos szinkron: nem készült összehasonlító javaslat. A módszer nem helyettesíti a kompozíció/fókusz/szájmozgás ellenőrzését.

### Képi kameraváltás, a beszéd megőrzésével
A kijelölt feliratmondatnál a Másik kamerakép gomb csak erős hárompontos hangegyezésnél jelenik meg. A két nézet azonos referenciaidőhöz navigálható; a képi váltás külön megerősítése után új változat jön létre. A váltás az eredeti forrás időtengelyén tárolódik, kizárt intervallumok nem jelennek meg újra. Csak az összevetett és SHA-256-tal ellenőrzött közös tartomány engedélyezett. Tiszta képi váltáskor a korábbi AAC csomagok és SRT változatlanul kerülnek át, ellenőrzőösszeg ellenőrzéssel; a későbbi tartalmi vágás az eredeti szinkronhangot használja. A rövid 4K próba is ugyanazt a képi idővonalat és kamera-hash/eltolás/sodródás cache-kulcsot használja. Valódi, 450 ms-mal mesterségesen eltolásos izolált forrásból 9,088 mp-es próba (tesztben explicit CPU libx264, **nem** hardveres benchmark); a hangsáv packet SHA és SRT SHA egyezett. A shell VideoToolbox -12903 miatt elutasította a hardveres próbát; nincs automatikus fallback. A natív app fordítása/aláírása sikeres; a natív végponttól végpontig képi próba még szükséges. A 90 mp fejlesztői korlát és publikálási tiltás változatlan.

### Helyi termékjavaslatok
A Termékek keresése a beszédben művelet a kiválasztott változat ellenőrzött SRT-jében keres névegyezéseket, kizárólag igazolt terméksorokra. Kupon, betétdíj, bizonytalan OCR vagy hárombetűs általános szó önmagában nem alap árkártyára. A legutóbb említett üzlet csak kontextus, másik üzlet azonos termékét nem rejti el; több találat esetén nincs előválasztás. A javaslat 5–10 mp-es ellenőrzendő intervallum, nem jóváhagyott jelenet. A jelenet és pontos bizonylat egyezését a felhasználó megerősíti, módosíthatja az időt vagy a sort. Blokk- vagy árkapcsolat-változás érvényteleníti a javaslatot; új változat nem örökli azt némán. A tényleges árkártya a változatlan `price_timeline.record` kapun megy. 4 egységteszt: ragozás, dm kontextus, azonos termék két üzletben, kupon és nem igazolt sor kizárása, rövid általános szó.

### Helyi publikálási gyakorló mód
Az új technikai projektek Közzététel nézete háromállapotú próbanyilatkozatokat, külön jogi ellenőrző jelölést, privát szimulációt, majd négy külön kézi ellenőrzést és nyilvános szimulációt tartalmaz. `delivery_simulation.py` a meglévő `delivery_trial` állapotgépet **kizárólag helyi mock adapterrel** használja. A fiktív csomag lenyomata a helyi változat és adatlap állapotához kötött, de nem tekint technikai fájlt publikálhatónak. Fiktív csatorna és LOCAL-azonosító, nincs hálózat, titok, valódi videó vagy link. Minden lépés atomi állapotmentés, újranyitás után visszaolvasható. Módosított csomagnál nincs folytatás; új szimuláció archiválja a régit. A privát ismétlés nem duplikál, külön nyilvános megerősítés kell. Izolált projekt v2 CLI: private [video,thumbnail,caption], ismételt private ugyanez, public [video,thumbnail,caption,public]. Két új tartós állapotú teszt, meglévő hat távoli bizonytalansági mock teszt is fut. Az új technikai projektek éles YouTube-feltöltése és teljes arculatos 4K exportja még ellenőrzésre vár.

Natív kameraváltási ellenőrzés: UI-ból a két állókép megtekinthető, a megerősítés előtt a váltásgomb tiltott. A 9,088 mp-es izolált v3 hardveres képváltás 2,21 mp, AAC stream és SRT hash egyezik. A 4K60 út hat szakasz natív kódolása után az ellenőrzés egy utolsó packet-duration hibát elutasított. Javítás: no-reorder szabályos PTS/DTS-grid ellenőrzése minden szakaszon, szakaszhatár kis induló offsetjének ellenőrzése, pontos racionális 60fps packet-időzítés a veszteségmentes HEVC összefűzésnél, szigorú végső grid és A/V ellenőrzés. Valós 6/6 cache 3,016 mp, 544 frame, A/V 33,33 ms. A hardveres kódolást nem állítjuk CPU-ra; a cache összefűzése nem teljes első render sebessége.


### Pontos 60 fps idővonal, előzetes és arculatos 4K-próba
Az új technikai előzetes és a 4K test ugyanazt a forrásidővonalat használja: 60 fps kumulált képkockahatárok, no-reorder videócsomagok és ellenőrzött MP4 időbélyegek. A korábbi 30 fps/eltérő hosszú változatot az „Pontos 60 fps idővonal újraépítése” külön új verzióban állítja át, az SRT byte-azonos marad; a hangot egy folytonos menetben újrakódolja. Az arculati terv nem a konténer hozzávetőleges hosszából számol, és eltérő előzetes esetén biztonságosan leáll. A valódi beszédből választott teljes, releváns mondat lehet a rövid figyelemfelkeltő nyitány; megmarad a fő videóban is. Szóbeli feliratkozási említés előnyben, további középső és későbbi helyek, nem átfedve az árral vagy zárókártyával.
A rövid arculatos 4K próba külön jóváhagyást kér, kizárólag technikai és vízjeles. Az elfogadott terv, az ellenőrzött 4K-test, az arculati snapshot és az SRT egyezése kötelező. A Remotion a különálló alpha-rétegeket egyszer rendereli, ismételt CTA-nál újrafelhasználva. A 4K képet VideoToolbox kompozitálás utáni kódolással (szoftveres fallback nélkül) és a megtekintett előzetes változatlan AAC csomagjaival készítjük. A teljes dekódolás, a képkockaszám, időbélyegek és A/V hossz ellenőrzése kötelező. A teljes epizód és publikáció továbbra is letiltott. A natív alpha-kompozitáció első próbamérése még folyamatban van, nem kész kiadási funkció. Valós felülnézetre külön 4K-próba szükséges.

## Megjelenés — 2026-12-24
Az eredeti Beauty by Szimi világos, krémfehér–bordó arculat az alapértelmezés akkor is, ha a macOS sötét módot használ. A nagy felületek nem tiszta fehérek: meleg bézs háttér, eredeti krémszínű kártyák és fejléc, finom púderrózsaszín navigációs és alsó sávok, bordó kiemelések. A pontos színértékek a `StudioPalette`-ben, a következő fejlesztésekre kötelező szabályok az itteni `AGENTS.md`-ben találhatók. Ez a felhasználó jóváhagyott vizuális preferenciája; nem módosítja a videó arculatát vagy a feldolgozást.

### Feldolgozás folytatása
A fejlesztői Studio az eredeti forráson alapuló ellenőrzött nyers MLX-átiratot és az ellenőrzött 720p képszakaszokat helyi, projektbe zárt ellenőrzőpontként tárolja. Ha megszakadt a kezdeti egykamerás feldolgozás, a „Feldolgozás folytatása” új munkát indít: csak az azonos bemenetű és sértetlen részeket használja újra, nem írja felül az előző változatot. A felületen látható az átirat és a képszakaszok újrahasználata. Eltérő vagy sérült bemenet/modell/profil nem cache-találat. A hang normalizálása, végső összefűzés, teljes dekódolás és időzítés-ellenőrzés ismét lefut. A régi és félbemaradt fejlesztői fájlok automatikus törlése tiltott; a nagyobb helyigényt a kiadási tervben kezelni kell. Az újraindítás nem automatikus publikáció vagy renderjóváhagyás.

### YouTube-feltöltő helyi adapterpróbája
A `youtube_adapter_dry_run.py` csak a külön fejlesztői ellenőrzésben fut a meglévő Google SDK-val; a transport minden hálózati kérést elutasít. A régi feltöltő privát videó, indexkép és magyar SRT kérését ellenőrzi, helyi ideiglenes feljegyzéssel. A tényleges fájlszintű szimulációhoz legalább három, 0:00-kor induló, minimum tíz másodperces fejezet szükséges, a jelenlegi feltöltővel egyezően. Az üres fejezetű helyi piszkozat megőrizhető, de nem kész feltöltési csomag. Nincs hitelesítés, hálózati művelet vagy éles publikáció.

A fejléc bal oldalán az eredeti jóváhagyott alkalmazásikon (SzimiStudio.icns) jelenik meg a márkafelirat mellett, 52 pontos méretben. A 2026-12-24-i natív próba vizuálisan ellenőrzött.

A Studio 2 szimulált jóváhagyásai a projekt, revízió, adatlap és aktuális arculati master lenyomatához kötöttek. A módosított vagy régi, nem kötött rekord nem mutathat kész állapotot; az „Új szimuláció” megőrzi a korábbi próbát, de új nyilatkozatokat kér. Az SDKStateMachineMock kizárólag helyi adapter a hibamátrixhoz; az éles API-hívásokat nem tartalmazza.

Az import előtt a teljes kiválasztott állomány becsült helyigényét ellenőrzi a program, nem csak a következő fájlt. Kevés hely esetén a forrásmásolás meg sem indul; a már pontosan ellenőrzött duplikátum nem másolódik le újra. Az USB újrapróbálkozás külön mappát használ, és megszakítás után a teljesen letöltött fájlok külön importálhatók. A telefonról semmi nem törlődik. Fizikai eszközzel a leválás és jogosultsági folyamat tesztje még szükséges.

A mondatkivágás az eredeti forrásidő alapján működik: ugyanaz a mondat a fő videóban és ismétlődő montázsban is kikerül az új változatból. A régi változat visszanézhető. A jelenetváltási modell az azonos forrásidő ismétlődő előfordulásait külön kezeli, amikor a két technikai idővonal összevethető.

Az új arculatos próbáknál a program a kész AAC visszafejtése után is megméri a hangot. Cél: -16 ±1,5 LUFS, true peak legfeljebb -1 dBTP. Hibás vagy hiányzó eredmény nem kap sikeres műszaki státuszt. A már meglévő próbákhoz nem készül automatikusan utólagos jóváhagyás; külön tényleges mérés szükséges. A hallható minőség jóváhagyása megmarad.

### Valódi két frontkamera, megbízhatóbb hangegyezés
Az új szinkronkeresés három elkülönített időszakonként legfeljebb öt 4 mp-es jelöltet vizsgál. Egyértelmű legalább 0,35-öt meghaladó normalizált korreláció és az 50 ms-on kívüli második csúcshoz viszonyított legalább 1,4-es arány szükséges. A három időszak mindegyikében kell erős jelölt; az összes erős jelölt egyetlen sodródásmodelljének maradéka <1/60 s, sodródás abszolút maximuma 0,005. Nem választunk ki csak jól illeszkedő pontokat az ellentmondó erős mérések elrejtéséhez. Az A/B minták az aktuális elemzéshez kötöttek; a régi minta új elemzéshez nem használható.
A kameraellenőrző nézet aszinkron AVAssetImageGenerator állóképet használ, helyi, egyképkockás FFmpeg PNG tartalékkal. A szinkronforrás-választáshoz mindhárom mintapárnak be kell töltődnie; kameraváltásnál a kiválasztott jelenet mindkét képe és külön megerősítés kell. Sikertelen betöltéskor a gomb tiltva marad. Ez nem igazolja automatikusan a szubjektív hangminőséget vagy az összes képkocka szájmozgását. Lásd a RELEASE-GATES.md valós kétkamerás eredményeit.


### A Haul-adatlap szerkesztése

A két belépési pont ugyanazt a szerkesztőt nyitja. A kiválasztott változat szerinti teljes szöveg és a külön mezők ugyanazt a helyi adatlapot módosítják. A nem összefüggő fejezetlistához a teljes szöveges nézet marad elérhető, így a bekezdések sorrendje megmarad.

A `MetadataStore` és az ellenőrző Python-folyamat azonos sorrendben választ fájlt.

1. Az aktív, mentett példány a `Meres/Studio2/YouTube-adatlapok/YYYY-MM-DD/vN.txt`.
2. Ha nincs helyi mentés, a forrás a `Videok/YYYY-MM-DD/YouTube/vN.txt`. A forrás csak olvasható.

A mentés a megnyitáskor olvasott tartalmat és a verziót is ellenőrzi. Az aktív fájl cseréje atomi. Korábbi helyi mentés esetén a `vN-<UUID>.previous.txt` megőrzi az előző szöveget. A visszaállítás a szerkesztőbe tölti az eredetit, a Mentés hozza létre a helyi példányát. A projektfájlok között az aktív és az eredeti adatlap külön sorban jelenhet meg.

A módosított csomaghoz új ellenőrzés és külön jóváhagyások kellenek. A meglévő távoli videó szerkesztését ez a művelet nem végzi el. A tesztcsomag a szerkesztő, a tárhely és a szimulált YouTube-kérés próbáit is futtatja. Személyes adatlapot és helyi előzményt ne adj hozzá a Githez.

## Beállítások és állandó fejlesztői alkalmazás

A fogaskerék és a ⌘, ugyanazt a panelt nyitja. A használati útmutató a hét kategóriát és az alaphelyzetbe állítást is leírja. A StudioPreferences-v1.json a fejlesztői projects könyvtár mellett van. A verziózott adatfájl nem tartalmaz csatornaazonosítót, hitelesítést vagy hozzájárulást. A felhasználó által megadott sablon helyi adat. Ne kerüljön a repóba. A fájl zárral, tartalom- és verzióellenőrzéssel, atomi cserével frissül. Az éles YouTube-folyamat előfeltételei ettől függetlenek maradnak.

A normál build a korábbiak szerint külön tesztazonosítót kap. A Dockba szánt, önálló fejlesztői alkalmazás elkészítése a Studio gyökeréből, a meglévő fejlesztői mappát használva, új átmeneti célmappába történik.

```sh
bash Mac/Studio2/verify-studio.sh
stage="$(mktemp -d)"
bash Mac/Studio2/build.sh "$dev" "$stage" dock
codesign --verify --deep --strict "$stage/Szimi Studio 2.app"
```

A dev változót a használt tesztprojekt- és gyorsítótár-gyökérre kell állítani. A dock kapcsoló állandó nevet és külön hu.beautybyszimi.desktop.preview azonosítót ad. A build nem telepít és nem ír felül korábbi példányt. A visszaellenőrzött ZIP a dev mappában marad. A csomag géphez kötött konfigurációt tartalmaz. Ne tedd Gitbe.

Csak ellenőrzött, tétlen állapotban frissíts. Az Alkalmazások mappában a Szimi Studio 2.app az állandó cél. A frissítéshez mindig ugyanezt a nevet és azonosítót használd, a korábbi változatot az ellenőrzött archívumban őrizd meg. Frissítés után ellenőrizd a telepített példány aláírását, a Dock célját, az indulást, a tényleges projektet és az újranyitást. A korábbi Szimi Studio.app külön alkalmazás marad. Ha vissza kell térni hozzá, rögzítsd újra az eredeti alkalmazást, és őrizd meg az új projektmappát. Az ideiglenes buildet soha ne rögzítsd.

### Telepítés utáni Dock-ellenőrzés

Minden Dock-frissítés után futtasd a Studio gyökeréből, a buildhez használt dev mappával.

```sh
.hang/bin/python Mac/Studio2/verify_dock.py "$dev"
```

A próba csak olvas. A legújabb dátumozott Dock-archívummal összehasonlítja a telepített verziót, a futtatható állományt, az ikont, a konfigurációt és az aláírás erőforrásait. Ellenőrzi a kódaláírást és a projektmappát. A Dock rögzített elemeiben a pontos helyet és a csomagazonosítót együtt vizsgálja. A legutóbbi alkalmazások listáját figyelmen kívül hagyja.

- 0 esetén egyetlen megfelelő Studio-indító van.
- 1 esetén a telepítés eltér vagy nem ellenőrizhető. Az eredeti alkalmazás megmarad.
- 2 esetén a csomag ellenőrzött, de külön vizsgáld meg a rögzített ikonokat. Az eredeti Studio mellett végzett párhuzamos próba is ezt az eredményt adja. A teljes kiadás előtt ezt rendezni kell.

Ezután külön indítsd el a Dockról a megőrizni kívánt változatot. A beállítások bal alsó sarkában ellenőrizd a készítési időt. Az offline teszt az ikonhibákat elkülönített tesztadatokkal vizsgálja, a Mac tényleges beállításait nem módosítja.

### Válogatás és visszavonás

A korábbi alkalmazás megmarad külön tartalékként. A Studio 2 Haladó lapjáról kikerült az indítógomb. A korábbi epizódot a Studio 2 saját Felvételek lapján lehet áttekinteni. A nyersanyag és a kiválasztott változat eredményei külön jelennek meg. A fájlok hozzáadására a Finderből történő behúzás és a fájlválasztó is használható.

A SourceSelection a nyersanyag útvonalát azonosítja, így két azonos fájlnév külön kamerán kijelölhető. A keresés és a szűrés nem módosítja a kijelölést. A csoportos művelet a látható sorokon dolgozik. Az utolsó 24 változtatás projektenként, az alkalmazás futása alatt visszavonható. A kész Haul módosított vagy teljes anyagából, illetve már importált fájlok kihagyásakor új projekt indul. A kiválasztott forrásokat veszi át, a korábbi vágást, jóváhagyást és kiadási állapotot nem. Az üres videóválogatásból nem indul új vágás.

A bélyegképek korlátozott méretű memóriatárban maradnak. A videóból az AVFoundation, sikertelen képkockaolvasás esetén a helyi FFmpeg emel ki egy állóképet. A forrásfájlt egyik sem módosítja. Importáláskor a munkás ellenőrzi a fájlok tartalmát és a szabad helyet. A saját, azonos köteten levő forrásoknál lehetőség szerint önálló APFS-klónt készít. A helybecslés továbbra is egy teljes másolattal számol. A korábbi USB-másolatot a helyi beérkezési adatokhoz ellenőrzi, és új projekthez csak a kifejezetten kiválasztott tételeket viszi tovább.

### Félbemaradt forrásátvétel

A kiválasztott klipek hosszát a Studio a bélyegképekhez is használt helyi mérésből összesíti. Részleges eredménynél csak a megmért klipek arányát mutatja. Az összeg a nyersanyagra vonatkozik. A végleges hossz vágás és szinkron után ismert. Keskeny ablakban a korábbi vágás kimeneteit lenyitható sorban találod meg.

Az import indításakor a felület az adott projekt számára saját, privát jegyzékbe menti a beküldött útvonalakat. Ez a fejlesztői mappa `.source-drafts` alkönyvtárában marad. A fájlmappa hozzáférése 0700, a mentés 0600. A munkás a projekt állapotába kizárólag a projekthez kötött útvonalazonosítót és a fájl ellenőrzött tartalomazonosítóját párosítja. A kiválasztás sorrendje és az előző import azonosítója is számít. Azonos név vagy régi sikeres feladat alapján semmit sem hagyunk ki. Sikeres import után a felület üres, lezárt rekordot ír. A puszta böngészést és a még el nem indított kijelöléseket nem mentjük lemezre.

Ha az alkalmazást bezárták, a munkás tovább dolgozhat. Az újraindítás a helyi feladatnaplót olvassa. A még hiányzó útvonalakat csak a felhasználó kérésére ellenőrzi, és az import újabb indítást igényel. A helyreállítás nem böngész teljes mappát, nem indít feldolgozást, és nem töröl forrást. Ha a privát jegyzék nem írható, a kijelölés csak az ablak munkamenetében marad meg. A telefonról érkező fájloknál továbbra is szükséges az USB-átvétel nyugtája. Egy korábbi vágással rendelkező projekt új videóforrását külön projektben kezeljük, így az előző vágás elérhető marad.

### Előzetes és vágás

A nézet figyeli a megnyitott projekt mappáit, az eseményeket összevonja. Háttérfeladat közben két, üresjáratban húsz másodpercenként ismételt ellenőrzés is fut. A kiválasztott változat megmarad, ha új változat érkezik. A fájl cseréje érvényteleníti a korábbi lejátszót és a hullámformát. Ha a 4K már nem olvasható, a megfelelő előzetesre tér vissza. A régi epizód jelenetei a saját vágási tervből és az aktuális adatlapból származnak. A még csak tervezett árak külön jelölést kapnak.

A helyi vágáspróba az ismétlődő forrástartományokat is kivonja. Az eredeti és a rövidített minta memóriában áll össze azonos kép- és hanghatárokkal. Mentéskor a kód újra ellenőrzi a projektet, a változatot és a kijelölt anyagot. A 720p és a 4K képszakaszok időalapváltás előtt lezárják a forrásidőt. Az új exportprofil száma 2. A korábbi próba megnyitható, új munkához ismételt jóváhagyás szükséges.

### Ismételhető ellenőrzés

Az alap ellenőrzés önálló Swift- és Python-próbákat, csendes helyi képmintát és a Swiftből a Python-importba vezető USB-másolási próbát is futtatja. A fizikai készüléket ez nem helyettesíti. A G9 H ellenőrzéshez külön add meg a korábbi projektet és az eredeti, változatlan helyi JSON-referenciát. A parancsot az alkalmazás forrásmappájából indítsd, abszolút útvonalakkal.

```sh
bash Mac/verify-studio.sh --legacy-v5 "$reference_project" "$reference_manifest"
```

A próba csak olvas. Mind a négy fájlt a megőrzött mérettel és SHA-256 lenyomattal ellenőrzi. Ezen túl megvizsgálja a hangsávot, a képsávot, a 4K formátumot és mindkét magyar feliratot. Nem állít elő új viszonyítási alapot.

A közös ellenőrzés a natív válogatás teljes útját is futtatja. Külön is indítható a `bash Mac/Studio2/test-source-workflow.sh` paranccsal. A teszt ugyanazt a Swift-forráslistát és munkást használja, mint az alkalmazás. A tesztindító saját ideiglenes mappát, saját beállításokat és hangtalan tesztvideókat készít. A próba nem olvassa a használatban lévő projektsort.
