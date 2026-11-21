# Westlake Country Club: data request (2026-11-21)

The GitHub Actions fetch workflow got the OSM export, the USGS 3DEP 1 m DEM and the 3DEP
lidar (TX Central B1 2017), and NAIP 2022. All of these show the course **before** the
2022-23 renovation (reopened November 2023). The only open photo taken after it is USDA
NAIP 2024 (summer 2024, 0.6 m, public domain), which TxGIO publishes only as one
3.1 GB MrSID county mosaic: over GitHub's 2 GB release limit, and the sandbox can't read
MrSID. The USDA NAIP server refuses the runner; the USGS and TxGIO image services stop at 2022.

## Option A (recommended): a clip of NAIP 2024 from QGIS

1. Download the Travis County mosaic (3.1 GB, no sign-in):
   https://data.geographic.texas.gov/7e795b90-d89d-42a0-8bc9-4a7ef9b99e93/resources/naip24-60cm_48453_nccir-ccm.zip
2. Unzip it. Inside is a `.sid` file (and a `.sdw`/`.xml`); keep them together.
3. QGIS (the standard Windows or macOS installer reads MrSID): Layer > Add Layer >
   Add Raster Layer..., choose the `.sid`.
4. Right-click the layer > Export > Save As...
   - Output mode: Raw data. Format: GeoTIFF. File name: `westlake_naip2024.tif`.
   - CRS: EPSG:32614 - WGS 84 / UTM zone 14N.
   - Extent: North 3351414, South 3349166, East 611426, West 609690
     (in EPSG:32614; in latitude/longitude that is about 30.2690 to 30.2894 N,
     97.8597 to 97.8416 W; a little bigger is fine).
   - Resolution: horizontal 0.5, vertical 0.5.
   - OK. The file should be roughly 50-150 MB.
5. On GitHub: the repository > Releases > `data-westlake` > Edit (pencil) > drag the
   file into "Attach binaries" > Update release.

## Option B: Google or Bing screenshots (if A is not practical)

Current satellite view of the course (Google Maps satellite or Bing aerial), zoomed so a
green is about 40-60 px across: about 6 overlapping screenshots covering the area above.
For each, 4 control points: a pixel position (x, y) and its latitude/longitude, picked on
sharp features spread across the picture (bunker corners, cart path junctions, building
corners); right-click > "What's here?" in Google Maps gives the coordinates. Upload to the
same release. Features traced from them are tagged `source=google`/`bing` and never go to OSM
(CLAUDE.md 5.1).

## Optional

A photo of the printed scorecard (both sides): the handicaps on the club's site are missing,
and the only ones found (GolfPass) may be from the old card.
