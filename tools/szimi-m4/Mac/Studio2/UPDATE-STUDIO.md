# Szimi Studio 2 fejlesztői frissítés és helyreállítás

A frissítést a helyi Macen dolgozó fejlesztő vagy Codex végzi. Sziminek nem kell parancsot futtatnia. A Studio 1 tartalék marad. A frissítő a Studio 2 már telepített fejlesztői példányát kezeli. Nem indít alkalmazást, nem módosítja a Dockot és nem érinti a videókat, a fiókokat vagy a projektállapotot.

## Előkészületek a Macen

1. A munkakönyvtár a telepített StudioConfig.plist szerinti alkalmazásgyökér legyen. A `dev` a hozzá tartozó helyi fejlesztői könyvtár a `projects` mappával és a két Dock-archívummal. Kizárólag helyben készült, ismert eredetű csomagokat használj. Az ad hoc aláírás önmagában nem igazolja az eredetet.
2. Ellenőrizd a nyitott ablakokat, a mentetlen munkát, a háttérfolyamatot és a várólistákat. Várd meg a futó munkát. Mentsd a piszkozatokat, majd normál módon zárd be a Studiót. A zárolásokat ne töröld. A frissítő a háttérfolyamattal közös zárolást használ, és a csere előtt ismét ellenőrzi a folyamatokat.
3. Ellenőrizd és mentsd külön a jelenlegi alkalmazás archívumát, a forrásokat és a kompatibilis konfigurációt. A csomag a mellette lévő Python-kódot is használja. Hasonlítsd össze a helyi változtatásokat a közös ág revíziójával. Csak az összeegyeztetett változtatásokat vedd át. A helyi beállításokat, médiát és naplókat tartsd a gépen.
4. Állítsd be a korábbi v5 projekt és az eredeti ellenőrzőlista elérési útját a helyi referencia alapján. Futtasd a teljes natív tesztet. Hibánál állj meg a csere előtt. A következő parancsokban a változók a helyi munkamenetből származnak.

```bash
bash Mac/verify-studio.sh --legacy-v5 "$reference_project" "$reference_manifest"
```

A korábbi próba eredménye nem igazolja a frissített kódot. Új, üres munkakönyvtárban készíts aláírt, ellenőrzött csomagot.

```bash
stage="$(mktemp -d)"
bash Mac/Studio2/build.sh "$dev" "$stage" dock
version="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleVersion' "$stage/Szimi Studio 2.app/Contents/Info.plist")"
py="$PWD/.hang/bin/python"
"$py" Mac/Studio2/update_studio.py "$dev" "$version"
```

## Csere és próba

Az előellenőrzés a telepített példányt a saját archívumához hasonlítja, a célarchívum szerkezetét, épségét és verzióját vizsgálja. Rögzítsd a kiírt régi verziót. A csere csak sikeres ellenőrzés és üres munkasor után indulhat. A frissítő a kibontott csomag aláírását, öt fájlját és a projektútvonalat is ellenőrzi. Azonos köteten egyetlen fájlrendszer-művelet cseréli meg a két példányt.

```bash
"$py" Mac/Studio2/update_studio.py "$dev" "$version" --install
"$py" Mac/Studio2/verify_dock.py "$dev"
```

- Jegyezd fel a megőrzött alkalmazás teljes útvonalát. Újabb futtatás azonos kiadásnál nem cserél újra.
- A Dock-ellenőrzés 2-es kódja eltérő vagy több rögzített ikonra utal. Ellenőrizd a tényleges hivatkozást. A Studio 1 alkalmazást tartsd meg. Az 1-es kódnál vizsgáld ki az ellenőrzési hibát.
- Indíts a Dockból, ellenőrizd a futó példány helyét, a buildszámot és az egyetlen főablakot. Zárd be, majd nyisd meg újra. Válts gyorsan fület és projektet. Ellenőrizd a v5 fájljait olvasásra, a megfelelő előzetest és a változatváltást.
- Külön tesztprojektben ellenőrizd a hozzáadást, a kihagyást és a visszavételt, a megszakadt import folytatását és a gyorsbillentyűket. Próbáld ki a nézetet 1024, 1280 és 1440 pont szélességen. A helyi eredményeket és a fennmaradó feladatokat a futás saját HALADAS.md fájljában rögzítsd. Tilos az éles és a privát próba-feltöltés.

## Visszaállítás

Közvetlenül a csere utáni ellenőrzési hibánál a frissítő automatikusan visszacseréli a két azonosított példányt. Ha közben másik program módosította a helyüket, állj meg és ellenőrizd a két megőrzött példányt.

Ha az első indítás vagy a használati próba hibázik, mentsd el az új munkát külön. Zárd be az alkalmazást, ellenőrizd az üres munkasort. Az előellenőrzéskor feljegyzett régi verziót és a telepítéskor kiírt mentett alkalmazást add meg. A frissítő csak az adott verziópárhoz tartozó, ellenőrzött mentést fogadja el.

```bash
"$py" Mac/Studio2/update_studio.py "$dev" "$old_version" --restore-from "$saved_app"
```

A visszacsere megőrzi az új példányt is. Állítsd vissza a korábban ellenőrzött kompatibilis forrásokat és konfigurációt a külön mentésből, majd ismételd meg a helyi próbát. A Dock-ellenőrző alapértelmezésben a legfrissebb archívumot keresi, így szándékos visszaváltás után verzióeltérést jelezhet. A visszaállító mindkét csomagot a saját verziója szerint ellenőrzi.

## Hordozható teszt Linuxon

A `bash Mac/verify-studio.sh --portable` parancshoz Python 3.11 vagy újabb, NumPy, SciPy, Pillow, FFmpeg és FFprobe szükséges. A tesztprogram ideiglenes felhasználói mappát használ. A tesztképek méretét Pillow olvassa, a Google-kapcsolatot és a Kulcskarikát helyettesítők fedik le. A kódolási hibapróbák tesztadatokkal futnak. A Swift, a hardveres kódolás, a fizikai import, az SDK és a grafikus felület a külön Mac-próbához tartozik.

A kiadási feltételeket és az eredményeket a [tesztjegyzék](RELEASE-GATES.md) tartalmazza.
