# Szimi Studio 2 • A felvételtől a rövid videóig

2026. 12. 25. • A megvalósítás előtt rögzített terv • Kiindulás d3fd2ac

## Szimi feladata

A hosszú videót egyszer készítse el. Utána néhány erős részlet közül választhasson, hallgassa meg a vágást, ellenőrizze a képet és a feliratot, majd egy gombbal kapjon egy telefonra másolható álló videót. Az app helyben dolgozzon, előfizetés és automatikus megosztás nélkül. A kreatív és árazási döntés Sziminél maradjon.

## Összehasonlítás és döntés

| Hivatalos leírás | Miben segít | Döntés a Studio számára |
|---|---|---|
| [Descript Underlord](https://help.descript.com/getting-started/underlord-overview) | Kérésre rövid részleteket keres, álló képre alakít és feliratot készít. | Első megnyitáskor legfeljebb három, magyar mondatokból álló helyi javaslat. A szöveg és az időhatár ellenőrizhető. Nincs felhős videóküldés vagy népszerűségi pontszám. |
| [Final Cut Pro Smart Conform](https://support.apple.com/en-mide/guide/final-cut-pro/ver26664d93f/mac) | Az arcot és fontos részleteket figyelembe véve igazítja az eltérő képarányt. | A Haulban a termék, az arc és a széli árkártya egyszerre fontos. Alapból a teljes eredeti kép látszik lágy háttér előtt. A kitöltő középkivágás választható, ellenőrizhető. Automatikus arckövetés csak külön bemért minőség esetén indokolt. |
| [Adobe Premiere szöveges vágás](https://helpx.adobe.com/premiere/desktop/edit-projects/edit-video-using-text-based-editing/detect-and-delete-pauses-in-transcripts.html) | Az átiratból szüneteket, töltelékszavakat lehet kijelölni és kivágni. | A hosszú vágás feliratkeresését és szünetjavaslatait megtartjuk. A rövid részleteknél mondathatár, szünet és lejátszható ki- és belépés vezesse a döntést. Nem vágunk vakon egy termékmutatást csak a csend miatt. |

## Felületi felmérés és végrehajtási sorrend

A v5 projektben mind az öt nézetet végigjártuk. Az új helyi projektek alternatív útját a forráskód és az elkülönített tesztek alapján is ellenőrizzük.

1. **Felvételek.** A Hozzáadás a válogatást bővíti. Az alsó főgomb indít, a Csak importálás külön út. Szűréskor jelezzük, mennyi kijelölt elem maradt a nézeten kívül, és adjunk egykattintásos visszatérést a teljes listához. Az automatikus feldolgozás kikapcsolt állapotában a szöveg is ezt tükrözze.
2. **Projektek és tárhely.** Csak a találati listában szereplő projektnek lehessen részlete és művelete. Üres kereséshez visszaút, másik projektre automatikus veszélyes művelet nélkül. Tömeges kijelölésnél maradjon a szűrő védelme.
3. **Feldolgozás.** Az OCR és árellenőrzés maradjon opcionális, a kedvezményhez és bizonytalan egyezéshez kell emberi döntés. A néma klipeket külön jelezzük. Ne ajánljunk lehetetlen meghallgatást. Ellenőrizzük a ténylegesen használható kép-hang párokat, a mikrofon nincs eszközhöz kötve.
4. **Előzetes.** A verzió, a jelenet és a magyar felirat együtt marad. A fejlécből elérhető Reels külön eszköz. A lejátszó ne szóljon két helyen egyszerre. Ha még nincs vágott forrás megfelelő felirattal, magyarázzuk el a következő lépést.
5. **YouTube-adatlap és közzététel.** Megmarad a címszerkesztés, a fejezetek, az indexkép, a privát állapot és az összes jóváhagyási feltétel. A helyi próba legyen megkülönböztethető. A Reels soha nem használja a feltöltési útvonalat, a csatorna adatait vagy jóváhagyásait.
6. **Beállítások, segítség és visszajelzés.** Az eddigi világos, meleg színek, kompakt vezérlők, magyar dátumok, olvasható állapot és egyértelmű főművelet az új nézetben is. Ne legyen szükség terminálra. A hosszú művelet külön folyamatban fusson, jelezze az állapotot, ne engedjen párhuzamos dupla indítást.

## A Reels működése

- A kiválasztott projekt pontos verziójához tartozó végleges film + magyar SRT a legjobb forrás. Ha csak előzetes pár van, jelölt próba készülhet. Hiányzó, sérült, idegen vagy megváltozott forrásnál álljunk meg biztonságosan. A kész videóból kivágott jelenet ne kerülhessen vissza a nyersanyagból.
- A helyi szabályok a magyar feliratból keresnek összefüggő, különböző részleteket, figyelve a szünetekre, lezárt gondolatokra és megszólításokra. Kevés bizonyítéknál kézzel is kijelölhető részlet. A cím és a kísérőszöveg az elhangzottakból indul. Kézi időhatárok és saját cím támogatottak.
- Az első megnyitáskor szerkeszthető lista fogadja Szimit. Új részlet, másolat vagy külön kézi vágás, visszakereshető mentett változat, elrejtés és visszaállítás legyen lehetséges törlés nélkül. Az exportok önálló példányok. Az újabb szerkesztés ne mutassa késznek az előző fájlt.
- Lejátszható részlet a pontos időhatárok között. Választható teljes kép vagy középkivágás, magyar felirat beégetése vagy csak külön SRT. A tényleges kimenet közvetlenül ellenőrizhető és a Finderben megmutatható.
- 9:16, 1080 × 1920, 30 kép/mp, H.264 + AAC. Elsőként VideoToolbox, elérhetetlenség esetén szoftveres kódolás. Az eredeti hangsávot használjuk. Új zenét vagy új árat nem adunk hozzá. Külön időzített magyar SRT és szerkesztett szöveg a videó mellett. Csak ellenőrzött csomag jelenjen meg késznek.
- A helyi könyvtár a projektmappák mellett, projektenként és változatonként különül el. Mentés atomikusan, eredeti fájlok felülírása nélkül. A projekt Kukába helyezése nem törölheti a kész rövid videót.

## Kiadási ellenőrzés

1. Magyar felirat, hibás és átfedő időpontok, szűk vágás, rövid anyag, ismétlődés, javaslat nélküli eset, kézi változtatás. Szűrt projektek, rejtett kijelölés, néma forrás.
2. Projektek és verziók elkülönítése, újranyitás, archiválás, hiányzó fájlok és félbeszakadt export. Ellenőrizzük a kép- és hangfolyamot, az időtartamot és az új felirat időzítését.
3. Valódi v5-alapú részletpróba. Az eredeti v5 fájljainak változatlanságát az ismert ellenőrzőösszegekkel mérjük. Sem a teszt, sem az új modul nem publikál.
4. Teljes regressziós csomag, aláírt Mac-alkalmazás, biztonsági másolat, indítás a meglévő Dock-ikonról elérhető útvonalon. Az új felület és a mentés kézi ellenőrzése. A mérési eredményeket és a fennmaradó korlátokat a kiadási jegyzet rögzíti.

## Későbbi döntések

A mozgó arckövetést csak termék- és árkártyateszt után érdemes bevezetni. A közvetlen közösségi feltöltés, ütemezés, automatikus nyilvánosság és külső AI szolgáltatás külön engedélyezési döntés. A jelen kiadás kimenete helyi, szerkeszthető és megosztásra előkészített csomag.
