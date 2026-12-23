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

A felirat a vágott idővonalra kerül, külön UTF-8 SRT-ként. A Mac/cta.py a vágási manifestet és opcionálisan az SRT-t fogadja. A duration és a ctaFrames képkockában értendő, a spokenSeconds az átnézett szóbeli felhívások ideje másodpercben. Az SRT kulcsszavas találatai ellenőrzési javaslatok. Vizsgáld meg a hangot is. A quality.py a kész Remotion-manifestet ellenőrzi. Az előzetes önálló manifestje a cta.py segítségével vizsgálható. Az eredeti hatmásodperces CTA kattintása 2, csilingelése 3,4 másodpercnél szól. Legalább két külön megjelenés, 30 perctől három, minden szóbeli feliratkozási és csengőfelhíváskor látható gombbal. A rövid formátumban is kövesd a szóbeli felhívást. Ellenőrizd a kész videó képét és hangját. A teljes export külön jóváhagyáshoz kötött.

## M4 16 GB • két helyi próba

Azonos SDR iPhone-felvételen 12 s 720p30 H.264 előkészítés CPU-n 3,65–3,80 s, CPU és VT kódolással 3,30–3,49 s, teljes VT úton 5,82–5,92 s. Ezért a proxy hibrid. Az 5 s 4K60 HEVC 45 Mbit/s próba CPU-n 31,82–32,02 s és VT kódolással 5,62–5,66 s. Ez nem teljes epizódra vonatkozó mérés. A 30 s magyar hang large-v3 GPU átirata 12,31–14,10 s a modellhívásban. Vision nyolc képen 2,03–27,54 s. A helyi Chromium 300 képkockás alfa renderje 23,28–23,74 s, GPU-raszterizáció külön nem igazolt. A böngészős részt csak az animált szakaszokra használd. Eredeti videóra kompozitálj, régi előzetest ne méretezz fel.
