# Szimi Studio 2 — tartós vizuális követelmény

Balázs 2026-12-24-i jóváhagyott preferenciája: őrizd meg a korábbi Szimi Studio barátságos, világos krémfehér–bordó megjelenését minden későbbi UI-fejlesztésnél. Ne kövesd automatikusan a macOS sötét módját.

- A régi Desktop.swift hiteles színértékei: mély bordó/mályva RGB (0.63, 0.21, 0.32); meleg törtfehér RGB (0.975, 0.96, 0.95); fehér felületek. A Studio.swift központi StudioPalette értékeit használd.
- A felhasználó 2026-12-24-i pontosítása szerint kerüld a vakító, nagy tiszta fehér felületeket: meleg krémszínű kártyák és fejléc, melegebb bézs háttér (RGB 0.937, 0.902, 0.886) és finom púderrózsaszín másodlagos navigációs/alsó sávok (RGB 0.949, 0.898, 0.902). Bordó főgombok és aktív állomás fehér felirattal; fehér csak kis, indokolt felületeken. A videó és a képek színe változatlan. Meglévő talpas márkafelirat, jól olvasható rendszerbetű és egyértelmű állapotjelzések.
- A világos megjelenés alapértelmezett a rendszerbeállítástól függetlenül. Sötét téma csak külön felhasználói kérésre vagy kifejezett, opcionális választásként, a világos alapértelmezés megtartásával.
- A színválasztás nem módosíthat projektadatot, videót, jóváhagyást, feltöltési logikát vagy a meglévő éles alkalmazást. Kiadás előtt ellenőrizd a kontrasztot, natív ablakot, párbeszédablakokat és aktív/inaktív/letiltott állapotokat.
- A bal felső márkafejlécben jelenjen meg a jóváhagyott bordó-arany S alkalmazáslogó, a csomag meglévő SzimiStudio.icns erőforrásából (azonos az alkalmazás ikonjával), a Beauty by Szimi felirat mellett. Ne generálj új logót.

## Fejlesztői példányok kezelése

Balázs 2026-12-24-i kérése: egyszerre csak a ténylegesen használt Studio-ablak maradjon nyitva. Új build indítása előtt ellenőrizd a korábbi fejlesztői példányokat; a mentett, tétlen példányokat szabályosan léptesd ki, szükség esetén előbb zárd be a beragadt modális ablakot. Az új build megnyitása után ellenőrizd, hogy egyetlen fejlesztői példány fut. Ne szakíts meg futó render/import/feltöltési feladatot, ne törölj adatot vagy korábbi buildet; a háttérfeldolgozó maradjon működőképes. Az eredeti Studio telepítését őrizd meg, inaktív ablakát ne hagyd feleslegesen nyitva.

Az eredeti SzimiStudio.icns legyen a közös forrás a fejlécben, a Beállításokban és a futó alkalmazás Dock-ikonján. Indításkor állítsd be közvetlenül az applicationIconImage értékét. Ne adj hozzá keretet, háttérlapot vagy belső margót.
