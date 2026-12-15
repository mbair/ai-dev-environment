# Szimi – közös NVIDIA rendercsomag

Ez a mappa állandó, újrafelhasználható tároló. Egyik bevásárlási projektmappa meglétét sem igényli.

- `gpu_prepare.py`: önálló, paraméterezhető, Python standard könyvtárat használó videó-előfeldolgozó. A képet NVDEC-kel dekódolja, CUDA-n kicsinyíti, a csökkentett képen megtartja a jóváhagyott Hable HLG→SDR színkezelést, majd NVENC-kel kódol. Hang nélküli köztes fájlt készít; a RØDE-os főhangot a kompozíció külön, szinkronban kezeli.
- `render-profile.json`: az előkészítés és a Remotion export kiinduló beállításai. A teljes Remotion renderhez az epizód saját szerkeszthető kompozíciója szükséges; ez a csomag az általános renderbeállításokat tárolja.
- `validation/`: a rövid összehasonlítás mérési JSON-adatai; a privát kimeneti videók a helyi közös médiatárban maradnak. Ezek ellenőrzési példák; új epizódhoz az új forrásból kell előfeldolgozni.

## Használat

Python és CUDA/NVENC-kompatibilis FFmpeg kell. Az elérési út megadható a `--ffmpeg` és `--ffprobe` kapcsolóval, a `SZIMI_FFMPEG` / `SZIMI_FFPROBE` környezeti változóval, vagy a PATH-on. Nincs felhasználónévhez kötött futtatókörnyezet a programban.

Példa HLG felülnézeti képhez, **a forrás metaadata és a tényleges fizikai forgatás ellenőrzése után**:

```powershell
python gpu_prepare.py --input "D:\felvetelek\kamera02.MOV" --output "D:\munka\kamera02-sdr.mp4" --resize-width 1706 --resize-height 960 --rotation clock --crop-bottom 0.30 --hdr-hlg --fps 60 --start 100 --duration 6
```

Ez geometriai példa, nem minden kamerára alkalmazandó sablon. A kicsinyítési méret, forgatás és mosogatót eltávolító minimális kivágás minden forgatásnál külön ellenőrzendő. A `--rotation` kötelező, mert az örökölt iPhone display matrix és a tényleges képforgatás együtt könnyen megfordítja a kimenetet. A program kézi forgatás esetén az input display matrixát nullázza.

`--dry-run`: csak a forrás metaadatait olvassa és a pontos parancsot írja ki. A program alapértelmezésben nem ír felül kész kimenetet; erre a `--overwrite` kapcsoló szolgál. Futáskor `.progress`, `.log` és `.job.json` készül a kimenet mellett.

## Mért eredmény és korlátok

RTX 3070 Laptop GPU + Ryzen 7 5800H gépen, azonos 6 s-os, 60 fps-es részlettel: eredeti CPU-s kicsinyítés/Hable út 14,985 s; CUDA-s kicsinyítés, változatlan Hable színkezeléssel 9,281 s. Ez a rövid próbán 38% időcsökkenés. A futás másik munka mellett történt; nem a teljes film gyorsulásának mérése. A két kimenet SSIM-je 0,979601; a kicsinyítési sorrend miatt nem pixelazonosak. A közvetlen OpenCL Hable próba 20,047 s volt és sötétebb képet adott, ezért nem került az alapértelmezett profilba.

A megosztott előfeldolgozó az epizódban ténylegesen ellenőrzött filterlánc paraméterezett kiemelése. Ezt az önálló CLI-csomagot külön nem futtattuk le. Új gépen vagy új forrásnál először rövid részleten ellenőrizd a képet, színeket, tájolást, sebességet és kimeneti formátumot.

Remotionban a hardveres kódolás nem teszi automatikusan GPU-ssá a Chromium/JavaScript képelőállítás minden lépését. A 15 GB-os forrásfájlok első proxy-betöltése külön szakasz: a rövid alap timeout elégtelen lehet. A tényleges renderhibát azonnal hibaként kell rögzíteni, és a várakozó folytatásnak is át kell adni. Sikert csak létező és ellenőrzött kimenetre szabad jelezni.

## Disk space and resumability

Before a long render, budget temporary asset copies, encoding/mux intermediates, final output and a reserve separately per volume. Direct TEMP/TMP to a checked drive. Render and persist validated, independently decodable, synchronized chunks with exact frame ranges; stop safely before the disk fills. Recheck frame and audio continuity at every join, including AAC padding and timestamps. Preserve intermediate files until the final delivery is verified. See the skill GPU rendering reference for the full safeguards.

A `benchmark_remotion.py` eszköz a véglegeshez azonos kompozíció és képkockatartomány mellett méri a lehetséges munkásszámokat. A 2026-12-15-i 60 képkockás, kisebb proxy forrású, hang nélküli 4K próba 2/4/6 munkással 19,64/17,30/16,12 s lett. Ez előzetes jelzés: a teljes forrású és hangos epizódon hosszabb méréssel kell választani.

On the Windows creator machine call `render_environment.configure()` before launching the render; it configures process-scoped temp and caches on D:. Verify resolved paths and space per volume; binaries may still be read from C:.
