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
ImageCaptureCore valódi feloldott iPhone import; többkamerás képi idővonal és független jóváhagyott főhang; új termékek és blokkárak tényleges tartalmi párosítása; teljes Remotion grafika+zene; feliratkorrektúra; általános, folytatható 4K master és szakaszcache; új YouTube-csomag és privát/nyilvános jóváhagyási kapu bekötése; alkalmazásbezárás- és újraindítás-próba; sérült szakasz helyreállítása; Szimi valódi használati próbája. E részfeladatok az irányadó STUDIO-GOAL.md G0–G9 kapui szerint folytatandók. Nem szabad az éles alkalmazást felülírni amíg ezek a kapuk nem teljesülnek.

A régi AI/indexkép modulok az eredeti alkalmazásban megmaradtak. A fejlesztői build nem indít külső AI-hívást. A shared repóba csak a forrás, a fiktív tesztek és e leírás kerülhet; egyetlen valódi média, OCR, átirat, tesztlog vagy hitelesítő adat sem.

## Natív próbamérések és kameraválasztás
- A kamerák összevetése után minden importált kamera felvétele közvetlenül meghallgatható a Feldolgozás képernyőn. Az explicit kiválasztás csak egykamerás technikai próbát készít a kiválasztott kamerán lévő képpel és hanggal; a választást a projekt rögzíti. Nem állítja, hogy a két felvétel igazoltan szinkronban van.
- A külön animációs katalógus az 5 jóváhagyott Remotion komponenst importálja; a natív 6 másodperces CTA-próba 360 képkockát állított elő 31,446 mp alatt, 720p60-ban. Kép és hangsáv dekódolva; vizuálisan ellenőrzött feliratkozási képkocka, -12,3 dB csúcshang. A teljes 23 másodperces katalógus fiktív árat mutat és nem kész epizód. Felülnézetet a mintában szándékosan nem mutatunk.
