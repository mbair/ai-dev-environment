# Szimi Studio 2 — fejlesztői mérföldkő

Ez párhuzamos, natív SwiftUI alkalmazás és Python munkás, nem az éles Studio cseréje. Az eredeti alkalmazás és a régi projektek megmaradnak. A fejlesztői build külön CFBundleIdentifier-t és saját projektgyökeret kap. Nincs hálózati feltöltés, OAuth-hívás vagy automatikus forrástörlés.

## Beüzemelés fejlesztőnek
A telepített Studio gyökeréből, ellenőrzött arm64 környezetben:
```sh
bash Mac/Studio2/verify-studio.sh
bash Mac/Studio2/build.sh "$PWD/Meres/Studio2/dev"
```
A build kiírja a külön alkalmazás helyét. Finderből nyitható meg. A natív app alatt futó caffeinate gyermekfolyamat a helyi modell- és videómotort indítja. A sandboxolt Codex shell nem fér feltétlenül hozzá a Metalhoz; ne értékeld sikertelen shell-próbát natív GPU-hibaként. A készülék fedelének lezárását a caffeinate nem akadályozza meg.

## Kipróbálás
- **Új videó**: adj nevet, válassz helyi médiafájlt vagy mappát; az egyszerű forrásnál import után a technikai próba elindul. Több kameránál a szinkronhangok összevetése készül, a képi/főhang-döntés még manuális.
- **Feldolgozás**: az aktuális munka valódi státusza. Fájlmásolás megköveteli a tartalomlenyomatot, videóeleje/vége dekódolását és szabad helyet. Ismételt tartalom nem duplikálódik. Az importált forrás az eredetivel nem keveredik.
- **Előzetes**: egykamerás technikai vágás, nyers MLX magyar SRT és kattintható mondatok; egy mondat új változatba kivágható, régi változat visszaválasztható. A megmaradt rész feliratszegmensei újraidőzítettek. A részben átvágott mondat szövege nem kerül automatikusan vissza; korrektúra szükséges.
- **YouTube-adatlap**: régi projektek kiválasztott vN fájljai csak olvasható állapotban.
- **Közzététel**: fejlesztői változatban tiltott, a régi Studio a Részletekből elérhető.
- **Részletek**: rövid 4K60 VideoToolbox hardverpróba, nem publikálható 4K-videó.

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
