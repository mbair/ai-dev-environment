# Szimi Studio 2 — tartós vizuális követelmény

Balázs 2026-12-24-i jóváhagyott preferenciája: őrizd meg a korábbi Szimi Studio barátságos, világos krémfehér–bordó megjelenését minden későbbi UI-fejlesztésnél. Ne kövesd automatikusan a macOS sötét módját.

- A régi Desktop.swift hiteles színértékei: mély bordó/mályva RGB (0.63, 0.21, 0.32); meleg törtfehér RGB (0.975, 0.96, 0.95); fehér felületek. A Studio.swift központi StudioPalette értékeit használd.
- Fehér kártyák és navigáció, krémfehér tartalom, bordó főgombok és aktív állomás fehér felirattal. Meglévő talpas márkafelirat, jól olvasható rendszerbetű és egyértelmű állapotjelzések.
- A világos megjelenés alapértelmezett a rendszerbeállítástól függetlenül. Sötét téma csak külön felhasználói kérésre vagy kifejezett, opcionális választásként, a világos alapértelmezés megtartásával.
- A színválasztás nem módosíthat projektadatot, videót, jóváhagyást, feltöltési logikát vagy a meglévő éles alkalmazást. Kiadás előtt ellenőrizd a kontrasztot, natív ablakot, párbeszédablakokat és aktív/inaktív/letiltott állapotokat.
- A bal felső márkafejlécben jelenjen meg a jóváhagyott bordó-arany S alkalmazáslogó, a csomag meglévő SzimiStudio.icns erőforrásából (azonos az alkalmazás ikonjával), a Beauty by Szimi felirat mellett. Ne generálj új logót.
