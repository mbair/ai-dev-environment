# Szimi M4 – helyi videós feldolgozó

A forrás a hordozható Studio kiegészítése. A repo tools/szimi-m4 könyvtárának tartalmát az ellenőrzött helyi stúdió gyökeréhez viszonyítva használd. A meglévő fájlokat előbb hasonlítsd össze. A Mac könyvtár és a Szimi M4.app/Contents/Info.plist egymás mellett található a telepítésben. A build előtt hozd létre az üres Szimi M4.app/Contents/MacOS, Meres és M4-sor mappákat. Az app legyen az adott felhasználó által kezelt helyi könyvtárban. A menü és a feldolgozó helyi jogosultsággal fut, csak ellenőrzött kódot és helyi feladatsort használj. A feladatsort ne oszd meg a hálózaton.

Szükséges a natív arm64 Swift, helyi .hang/bin/python (3.12, numpy, scipy, mlx-whisper), a .local/model large-v3 készlet, a .local/bin alatt FFmpeg VideoToolbox támogatással, ffprobe, node, valamint a stúdió rögzített Remotion projektje (4.0.548, Meres kompozíció) és a telepített Google Chrome. A CPU tartalékhoz torch és openai-whisper, az OCR tartalékhoz RapidOCR és pillow-heif kell. A médiát, a modelleket és a futtatókörnyezetet külön kell biztosítani. Az app menüje nem igényel terminálparancsokat a használat során.

Fejlesztői beüzemelés a stúdió gyökerében

```bash
mkdir -p 'Szimi M4.app/Contents/MacOS' M4-sor Meres
swiftc -O Mac/ocr.swift -o .local/bin/vision-ocr
bash Mac/build-menu.sh
.hang/bin/python Mac/test_cta.py
.hang/bin/python -I Mac/test_service.py
```

A .aktualis fájl tartalma Videok/ÉÉÉÉ-HH-NN tényleges dátummal. A 01-Szembol és 01-Olympus mappák azonos irányú kamerákat is tartalmazhatnak. Csak igazolt felülnézethez használj Camera02 keretet és hangot. USB-import után tartsd meg az eredetiket. A Munka/fohang.txt projekten belüli relatív útvonalát újra válaszd ki minden forgatásnál. A RØDE bármelyik kamerán lehet. A sync.py után a hangproba.py a kapott JSON útvonalával hasonlítja össze a hangot. A hangerő önmagában nem minőségmérő. Azonos hangerőn hallgasd vissza a beszédet, zajt, torzítást és visszhangot. A kiválasztott beszéd a képváltások alatt is maradjon folytonos.

Indítsd el az appot Finderből. A bejelentkezési regisztrációt ellenőrizd a menüben. A Codex a .hang/bin/python -I Mac/m4.py submit bench paranccsal kérhet mérést. További típusok proxy, asr, ocr, animation. A status csak az utolsó állapotot adja. Az M4-sor feladatonkénti result.json és a report.py mutatja a befejezést. Hibás lépést ne számolj gyorsításnak. A Vision nyers sorait ellenőrizd a 03-Blokkok eredetijeivel, az átfedéseket szűrd ki. Az általános kupon, betétdíj és utalvány külön tétel. Appban látott ár ne legyen pénztári árként feltüntetve.

## Vágási ellenőrzés

A felirat a vágott idővonalra kerül, külön UTF-8 SRT-ként. A Mac/cta.py a vágási manifestet és opcionálisan az SRT-t fogadja. A duration és a ctaFrames képkockában értendő, a spokenSeconds az átnézett szóbeli felhívások ideje másodpercben. Az SRT kulcsszavas találatai ellenőrzési javaslatok. Vizsgáld meg a hangot is. A quality.py a kész Remotion-manifestet ellenőrzi. Az előzetes önálló manifestje a cta.py segítségével vizsgálható. Az eredeti hatmásodperces CTA kattintása 2, csilingelése 3,4 másodpercnél szól. A hosszú Haul videóban az elején, a közepe táján és a végén jelenjen meg a jóváhagyott hatmásodperces feliratkozási animáció. Egy összefüggő kéréshez egyetlen megjelenés tartozik, az ismétlés és a csengő említése nem indítja újra. Önálló új felhívást külön kövess. A középső emlékeztető természetes szünetre essen, ne takarja a terméket és ne ütközzön az árral. A hanghatásokat együtt mozgasd a képpel. Ellenőrizd a kész kép és hang időzítését. A rövid formátumban is kövesd a szóbeli felhívást. Ellenőrizd a kész videó képét és hangját. A teljes export külön jóváhagyáshoz kötött.

## M4 16 GB • két helyi próba

Azonos SDR iPhone-felvételen 12 s 720p30 H.264 előkészítés CPU-n 3,65–3,80 s, CPU és VT kódolással 3,30–3,49 s, teljes VT úton 5,82–5,92 s. Ezért a proxy hibrid. Az 5 s 4K60 HEVC 45 Mbit/s próba CPU-n 31,82–32,02 s és VT kódolással 5,62–5,66 s. Ez nem teljes epizódra vonatkozó mérés. A 30 s magyar hang large-v3 GPU átirata 12,31–14,10 s a modellhívásban. Vision nyolc képen 2,03–27,54 s. A helyi Chromium 300 képkockás alfa renderje 23,28–23,74 s, GPU-raszterizáció külön nem igazolt. A böngészős részt csak az animált szakaszokra használd. Eredeti videóra kompozitálj, régi előzetest ne méretezz fel.

## Bejelentkezés és végleges Haul-export

A stúdió mappájában hagyd a Szimi M4.app alkalmazást. Ha a menüből kért regisztráció után a program hiányzik a Rendszerbeállítások → Általános → Indítóelemek → Megnyitás bejelentkezéskor listából, a + gombbal add hozzá az eredeti alkalmazást. A háttértevékenység kapcsolója önmagában nem igazolja az indulást. Bejelentkezés után ellenőrizd a menüsávot, a worker.txt fájlban lévő PID-et és a sor állapotát.

A master.py a szemből felvett 4K SDR anyaghoz készült. A terv 30 fps időalapon, a forrás elejétől számolt, jobbról nyitott képkockatartományokkal dolgozik. Az export 60 fps. Új szerkesztési kérésnél őrizd meg a korábbi tervet, a forrást és az összes korábbi kizárást. A kivágott szöveg ne kerüljön a feliratba, fejezetekbe, előzetesbe vagy Shortsba. A metszett feliratokat kézzel ellenőrizd. Igazítsd újra az árakat, minden önálló feliratkozási kérés animációját és a hangeffekteket. Építsd újra a hangkeverést és ellenőrizd a vágást mindkét oldalról.

A Munka/master4 mappában szükséges a plan.json, mix4.wav és a négy 60 fps MOV réteg. Csak kifejezett véglegesítési kérés után írható az approved.sha256 fájlba a terv SHA-256 lenyomata. A Mac/m4.py submit master egyszer használja fel. A munkakönyvtárban az export.json a sikeres hardveres kódolás és konténerlezárás idejét tartalmazza. A sorban várakozás, az előkészítés és az utóellenőrzés külön mérendő. Újraindítás előtt várd meg a befejezést. Megszakadt exportot külön ellenőrizz, ne írj felül.

A master-v2 háttérfolyamat minden sorba állított munka idejére gátolja a tétlenség miatti alvást. A kijelző elsötétülhet. A védelem a feladat végén megszűnik, a fedél lezárását, a kézi altatást és az újraindítást nem akadályozza. Az alkalmazás következő indításakor töltődik be az új kód.

## Szimi Studio
A bash Mac/build-desktop.sh az Apple Silicon gépen a stúdió gyökerébe építi a Szimi Studio.app alkalmazást. A Szimi M4 menüalkalmazás a háttérben marad. A főablak a megnyitáskor aktív Haul v4 projektet olvassa. A Final-v4 mappában lévő videót a helyi AVPlayerView játssza le. A Jelenet megjelölése megállítja a videót. A Kérés mentése a Munka/Jelenetkeresek mappába ír. A Másolás AI-hoz csak szöveget tesz a vágólapra. Nincs automatikus feltöltés, módosítás vagy AI-hívás.

## Előkészítés és önálló előzetes
A stúdió gyökerében már a munka kezdetén futtasd a .hang/bin/python Mac/awake.py prepare parancsot. A macOS legfeljebb 30 percig gátolja a tétlenség miatti alvást. Hosszabb előkészítésnél a védelem lejárta előtt ismételd meg. A kijelző kikapcsolhat. A fedelet tartsd nyitva. A védelem nem helyettesíti az áramellátást vagy a hálózati kapcsolatot.

A .hang/bin/python Mac/awake.py preview az aktív helyi projekt ellenőrzött Munka/v5/render.py szkriptjét önálló munkamenetben, a futás teljes hosszára védve indítja. Csak az átvizsgált helyi 720p előzeteshez használd. A fájl epizódspecifikus, nem része a hordozható csomagnak. A render.log és progress.txt alapján ellenőrizd a befejezést, majd ffprobe-bal a fájlt. A folyamat nem igényel folyamatos csevegőkapcsolatot. Ne indítsd újra az exportot pusztán a kapcsolat megszakadása miatt.

## Előzetesek váltása
A Studio megnyitáskor az aktív epizód 04-Elozetes könyvtárában található legnagyobb sorszámú, lejátszható Szimi-Haul-vN.mp4 fájlt választja. A verziószám pozitív egész szám. A lista két másodpercenként frissül. Az Előzetes menüből választhatsz, a Legfrissebb gomb visszavisz a legújabbhoz. A program új fájl érkezésekor nem szakítja meg a megtekintést. A Szimi-Haul-vN.hu.srt, Arak-vN.tsv és a jelenetkérések a kiválasztott verzióhoz tartoznak. Az el nem mentett piszkozatok csak az ablak nyitva tartása alatt maradnak meg. A Kész videó oldalon továbbra is a külön v4 export található.

## Jelenet összehasonlítása
Az Előzetes menü és a Legfrissebb gomb az eredeti felvétel képkockáját követi. A szünet megmarad, lejátszás közben a váltás után folytatódik a videó. A kivágott részhez a legközelebbi megmaradt képkocka tartozik, erről jelzés jelenik meg. Megállított képnél az eredeti változatra visszatérve a kiinduló képkocka áll vissza, ismételt bevágásoknál is.

A Scenes.swift a v1–v4 előzeteshez a Munka/v1 szerkesztési listáit, az újabbakhoz a Munka/vN/plan.json fájlt olvassa. A jelenlegi Haul séma 30 fps, 150 képkocka intró és 180 képkocka zárás. A hook az áthelyezett tartomány, a montage elemei egyenként húsz képkockás bevágások. Eltérő vágási sémánál bővítsd a leképezést. Hiányzó lista vagy eltérő hossz esetén az azonos időpontra váltásról üzenet jelenik meg. A bash Mac/test-scenes.sh a v1–v5 Haul helyi regressziós próbája, a személyes felvételek a gépen maradnak.

## YouTube
A helyi tools virtuális környezetben google-api-python-client, google-auth-oauthlib és keyring szükséges. A kiegészítők a .local/youtube mappából is betölthetők. Az offline teszt a stúdió gyökeréből a .local/tools/venv/bin/python Mac/test_youtube.py paranccsal fut. Hálózati feltöltést nem indít.

A Google Cloud projektben engedélyezd a YouTube Data API v3 szolgáltatást, állítsd be az OAuth hozzájárulást és hozz létre Desktop app típust. A letöltött JSON-t helyben válaszd ki. Ne kerüljön a kódtárba. A jogosultság youtube.force-ssl, mert a külön felirat kezeléséhez a csak feltöltési jogosultság kevés. A Google-engedélyt a macOS kulcskarikája tárolja. A Mentett csatorna gombbal olvasható vissza. Mindig ellenőrizd a csatornanevet és az azonosítót.

A YouTube/vN.txt első sora a cím, a többi a leírás perc:másodperc fejezetekkel. Váltás előtt mentsd a piszkozatot. A modul a Final-vN/Haul-vN-4K60.mp4 és a hozzá tartozó .hu.srt fájlt várja. Válassz 16:9 JPG vagy PNG képet, legfeljebb 2 MiB méretben. A nyilatkozatokat a készítő ellenőrzi. Az első feltöltés privát. A feltöltés idején maradjon nyitva a Studio. Ha bizonytalan a videó indításának eredménye, az ismétlési védelem miatt előbb nézd meg a YouTube Studiót. A feltöltési állapot a Mac helyi Application Support könyvtárába kerül. Az API feldolgozási állapota nem igazolja a hirdetési jogosultságot vagy a kész 4K felbontást. A bevételszerzést, jogokat, reklámalkalmasságot a YouTube Studióban ellenőrizd. Az állapotellenőrzés után külön jóváhagyás kell a nyilvános megjelenéshez. Éles Google-fiókkal a működés még ellenőrizendő.
