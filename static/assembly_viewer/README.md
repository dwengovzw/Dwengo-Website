# Grip-IT bouwinstructies – 3D-stappenviewer

Interactieve, LEGO-achtige bouwhandleiding voor de Grip-IT-grijpers (Parallellogramgrijper en Rotatiegrijper) en de bajonetkoppeling.
Leerlingen klikken stap voor stap door de montage. De onderdelen van de huidige stap vliegen in en lichten op. Eerdere stappen worden vervaagd weergegeven. Het model is vrij te draaien, te zoomen en te verschuiven.

Pure HTML, CSS en JavaScript: geen build-stap, geen externe CDN. three.js 0.187 zit in `vendor/` (MIT, zie `vendor/THREE_LICENSE.txt`).

Publicatie-URL: https://dwengo.org/static/assembly_viewer/ (in de Dwengo-Website-repository: `static/assembly_viewer/`).

De CAD-bronbestanden en `Kit_v1.1` staan in de projectmap `VLAIO25` (niet in deze repository). In de commando's hieronder staat `$VLAIO` voor die map, bv. `$VLAIO = 'C:\Users\tomne\Documents\work\projecten\VLAIO25'`.

## Gebruik

De viewer laadt modellen met `fetch()`. Daarom werkt hij niet vanaf `file://` en heb je een (lokale) webserver nodig:

```powershell
cd static\assembly_viewer
python -m http.server 8765
# open http://127.0.0.1:8765/
```

Op de website wordt de map mee gepubliceerd met de rest van `static/`. Alle paden zijn relatief; de map mag overal staan.

### Rechtstreekse links naar een stap

| Link | Toont |
|---|---|
| `#linkage/1` … `#linkage/12` | Parallellogramgrijper, stap N |
| `#rotational/1` … `#rotational/11` | Rotatiegrijper, stap N |
| `#bayonet/1` … `#bayonet/7` | Bajonetkoppeling (pols), stap N |
| `#linkage/12/3`, `#rotational/11/3` | Zelfde stap, met 3 vingers (120°) in plaats van 2 (180°) |

Voorbeeld: `https://dwengo.org/static/assembly_viewer/#linkage/7`. De hash wordt bijgewerkt terwijl je door de stappen klikt.

### Bediening

- **Vorige/Volgende**, de schuifbalk of de pijltjestoetsen ← → om van stap te wisselen.
- Klik op of beweeg over een onderdeel in de lijst "Nieuw in deze stap" om het in 3D te laten oplichten.
- Beweeg over het model voor een tooltip met naam en stapnummer.
- **Richt op nieuw**: camera inzoomen op de onderdelen van deze stap.
- **Alles in beeld**: alle reeds gebouwde onderdelen in beeld.
- **Aantal vingers**: kies 2 vingers (180° uit elkaar) of 3 vingers (120° uit elkaar). De extra vingers zijn kopieën van de eerste vinger, gedraaid rond de as van de connectieplaat (`finger.center`/`finger.axis` in `steps/<id>.json`). Ze verschijnen in de laatste stap "Overige vingers".
- Schroefdraadinzetstukken zitten al in de geprinte onderdelen. Ze verschijnen samen met hun onderdeel en staan niet in de lijst "Nieuw in deze stap" (`"pre": true` in de catalogus).

## Mappen

```
index.html, styles.css, app.js   viewer
vendor/                          three.js (module + OrbitControls)
steps/<id>.json                  stappen, teksten, onderdelencatalogus (GEGENEREERD)
models/<id>/instances.json       per onderdeel: naam, geometrie, 4x4-matrix (kolomvolgorde)
models/<id>/*.glb                één mesh per unieke geometrie (mm)
tools/                           Python-scripts om models/ en steps/ te genereren
```

De kleuren zijn de printkleuren van de kit (zoals op de renders in de fiches): groen (plaat, vingerbasis), paars (stangen en tandwiel parallellogramgrijper), roze (rotatiearm, tandwielen, afstandhouder), oranje (vingertop, zwaluwstaart), bordeauxrood (sensorbehuizing), zwart TPU (kapje). Ze staan in `CATEGORIES` bovenaan `app.js` en in `COL` in `tools/render_parts.py`; houd beide gelijk.

## Aanpassen en opnieuw genereren

Vereist: Python 3.11 met `cadquery` (OCP) en `numpy`.

### Stappen of teksten aanpassen

Bewerk `tools/make_steps.py` en niet de JSON-bestanden. Voer het script uit vanuit de map `assembly_viewer`:

```powershell
python tools\make_steps.py
```

Het script controleert of elk onderdeel precies één keer gebruikt wordt. Het meldt ontbrekende (`missing`), dubbele (`dup`), ongebruikte (`unused`) en onbenoemde (`uncatalogued`) onderdelen. Alle lijsten moeten leeg zijn.

### 3D-modellen opnieuw exporteren

`tools/export_viewer_models.py` leest een SolidWorks-assemblage-STEP (met externe onderdeelreferenties). Per unieke geometrie schrijft het een GLB, en voor alle instanties schrijft het `instances.json`:

```powershell
python tools\export_viewer_models.py $VLAIO\Kit_v0.4\linkage_gripper\step_export\halberd_linkage_gripper_assembly.STEP models\linkage `
  --replace="sensor_sleeve=>$VLAIO\Kit_v1.1\06_vingertopsensor\STEP\sensor_sleeve_v4.STEP|$VLAIO\Kit_v1.1\06_vingertopsensor\STEP\sensor_sleeve_v4_tpu_cover.STEP"
```

- `--replace=oud=>a.STEP|b.STEP` vervangt een (verouderd) onderdeel door nieuwe geometrie op dezelfde positie, bv. de oude sensorbehuizing door sensorbehuizing v4 + TPU-kapje.
- `--merge=naam1,naam2` behandelt een subassemblage als één mesh.

Bron-assemblages (in `$VLAIO`):

- `Kit_v0.4\linkage_gripper\step_export\halberd_linkage_gripper_assembly.STEP`
- `Kit_v0.4\rotational\rotational_gripper\step_export\rotational_gripper_assembly.STEP`
- `Kit_v1.0\shared_parts\bayonet_connector\step_export_04-11-26\Halberd_bayonet_connector.STEP` (bajonetkoppeling, geëxporteerd met `--merge=halberd_board_with_components`; `make_steps.py` voegt de ontbrekende 4e M5-moer toe)
De rotatiegrijper is na de export nabewerkt:

- De oude Halberd-flens en het dekseltje (met M5-bouten en inzetstukken) zijn verwijderd.
- De connectieplaat van de parallellogramgrijper (met 24 M3-inzetstukken) is toegevoegd op de positie van de vingerbasis.
- Het losse sensorbordje van de pols is verwijderd.

De rotatie-CAD bevat maar één vinger. In de parallellogram-CAD is de tweede vinger verborgen; de viewer bouwt alle extra vingers zelf op als gedraaide kopie van de eerste.

### Onderdeelrenders voor het leerpad

`tools/render_parts.py` maakt de PNG-renders (480 × 480, witte achtergrond) voor de onderdelentabellen in de fiches. Het script gebruikt de GLB's uit `models/`, de STL's uit `Kit_v1.1` en procedureel gemodelleerde bouten en moeren. De CAD bevat alleen M4-vervangers voor de bevestigingsmaterialen, daarom worden die apart gemodelleerd. Je hebt `vtk`, `numpy` en `cadquery` nodig.

```powershell
python tools\render_parts.py                      # schrijft naar $VLAIO\Kit_v1.1\renders (andere kitmap: omgevingsvariabele GRIPIT_KIT)
python tools\render_parts.py C:\tmp\renders vingertop m3_borgmoer   # andere map, enkel deze onderdelen
```
## Bekende benaderingen

- In de CAD staan M4-bouten en -moeren als stand-in voor de **M3 x 4 x 18/20-pasbouten** en **M3-borgmoeren**. In de viewer dragen ze de namen uit de fiche.
- Enkele boutlengtes in de CAD verschillen van de fiche (M2 x 10 ↔ M2 x 6, M5 x 12 ↔ M5 x 10). De labels volgen de fiche.
- Volgorde en teksten van de stappen zijn afgeleid uit de CAD en de onderdelentabellen van de fiches. Laat ze nakijken door iemand die de grijper effectief bouwt.
