# Indicator plan — what the open global sources can and cannot give

Analysis only. **Nothing was downloaded** for this document: every figure below comes from pages and
open directory listings that were read on 2026-11-25. Where a page could not be read, or a number is my
own estimate, the text says so. Deadline: **14 December 2026**.

Updated on 26 November with the owner's decisions (§6–8). Scope of the first version: OSM, Overture buildings, GHS-POP and WorldCover. I also name GHS-BUILT (it is in the
source register and answers M03 and M04) and I mark, with `*`, the indicators that need another global
source (Landsat, ERA5-Land, Copernicus DEM, a GTFS feed). Those are listed but **not assessed**.

## 1 Summary

| Class | Count | Indicators |
|---|---|---|
| **sì** — computable in all 11 cities with these sources | 11 | G01, G02, G03, G06 (already computed); M03, M04, M05, W01, W02, W03, W07 |
| **parziale** — computable, but with completeness that differs between cities | 24 | M01, M06, M07; G04, G05; W04, W05; T01, T06; A01–A07; S03, S04, S05; R01, R02, R03, R05, R06 |
| **no\*** — needs another global source, not assessed here | 6 | C01, C02, C03, C04, C07, W06 |
| **no** — Missing for a methodological limit, or needs data outside these sources | 29 | M02, G07, C05, C06, T02–T05, T07, H01–H07, F01–F07, S01, S02, S06, S07, R04, R07 |

Four of the eleven are already done. With these sources **Housing and Affordability stay entirely Missing
(14 indicators)**, Urban Climate has nothing (its indicators need Landsat, ERA5-Land, or a simulation), and
Transit Access and Social Inclusion have only a few partial indicators. That is a result to state, not a defect
to hide. Housing and Affordability need local statistical sources (CBS for Rotterdam, Idescat, IBGE and others,
already listed in `config/sources.yml`).

## 2 The sources: licence and official page

| Source | Version to use | Licence (as read) | Official pages |
|---|---|---|---|
| ESA WorldCover | v200, 2021 (already in cache, 14 tiles, 992.8 MB) | CC BY 4.0 | https://esa-worldcover.org/en/data-access ; https://registry.opendata.aws/esa-worldcover/ |
| GHS-POP | R2023A, epoch 2020, 100 m, Mollweide (54009), V1-0 | CC BY 4.0. The folder `copyright.txt` says: "Any copyright and/or sui generis right on the dataset is licensed under the Creative Commons Attribution 4.0 International (CC BY 4.0) licence". Citation required: "the peer-reviewed reference publication of the latest GHSL release", and generic website citations are "inappropriate": Pesaresi et al. (2024), *International Journal of Digital Earth* 17(1), https://doi.org/10.1080/17538947.2024.2390454 | https://human-settlement.emergency.copernicus.eu/download.php ; https://human-settlement.emergency.copernicus.eu/GHSLhowToCite.php ; listing https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_POP_GLOBE_R2023A/ |
| GHS-BUILT-H / -S | R2023A; H is 2018 only, S is 1975-2030 | CC BY 4.0 (same GHSL terms) | https://human-settlement.emergency.copernicus.eu/ghs_buH2023.php ; https://human-settlement.emergency.copernicus.eu/ghs_buS2023.php |
| Overture buildings | release **2026-11-18.0**, schema v2.0.0 | ODbL: "the buildings theme is published under the ODbL license. This requires that any other source included in the theme also be provided under ODbL or a compatible license, such as CC BY 4.0". Attribution: "© OpenStreetMap contributors, Overture Maps Foundation" | https://docs.overturemaps.org/guides/buildings/ ; https://docs.overturemaps.org/attribution/ ; https://docs.overturemaps.org/release-calendar/ |
| OpenStreetMap | Geofabrik regional extracts, `…-latest.osm.pbf`, date recorded at download | ODbL 1.0. "If you alter or build upon our data, you may distribute the result only under the same license." Attribution and a statement that the data is under the ODbL are required | https://www.openstreetmap.org/copyright ; each Geofabrik page, e.g. https://download.geofabrik.de/europe/netherlands.html |

What I could **not** read, so these points are open:
- the GHS-POP catalogue record (rejected by the host): the **DOI of GHS-POP itself** and its product-level "how to cite" are not obtained; resolution and CRS are known only from the folder names (`54009_100` = Mollweide 100 m; `54009_1000` = 1 km; `4326_3ss`, `4326_30ss` = WGS84);
- the GHSL Data Package PDF (14.44 MB, over the reader's size limit);
- the Overture release notes URL I tried (404): the release calendar was read instead; theme licences other than buildings come from a model summary of the attribution page, so verify them before citing (we do not use those themes);
- Overture publishes **no feature counts and no completeness figures**; the buildings guide says the theme has global coverage and that ML-derived footprints are less precise, "most pronounced in the Global South".

**Correction to a common assumption.** The Microsoft GlobalMLBuildingFootprints README says "This data is licensed by Microsoft under the CDLA Permissive 2.0", not ODbL (https://github.com/microsoft/GlobalMLBuildingFootprints). Google Open Buildings is offered under CC BY 4.0 **or** ODbL 1.0 at the user's choice (https://sites.research.google/gr/open-buildings/). Overture publishes the combined theme as ODbL.

### Licence consequences for the thesis (for you to put to your supervisor)
- OSM and Overture buildings are ODbL. The OSMF guideline on Produced Works (https://osmfoundation.org/wiki/Licence/Community_Guidelines/Produced_Work_-_Guideline) states that "if you publish a produced work, the underlying database has to be published as well" (ODbL 4.6). The Substantial guideline (https://osmfoundation.org/wiki/Licence/Community_Guidelines/Substantial_-_Guideline) treats "less than 100 features" as not substantial, and "repeated small extractions" as one big extraction. A systematic extraction of a whole city is substantial. This is the question you already planned to ask.
- Our published grid cells are values computed from the data, and they are not the OSM features. Whether a grid of counts is a derivative database or a produced work is for the supervisor or a licence expert; the plan does not assume the answer. A cautious option: publish the derived cell values under ODbL-compatible terms and credit OSM and Overture on every layer.
- WorldCover and GHSL are CC BY 4.0: attribution only. GHSL needs the paper citation above.
- Nominatim (policy read: https://operations.osmfoundation.org/policies/nominatim/): maximum 1 request per second, identifying User-Agent, results cached, and "downloading all POIs in an area" is forbidden: use extracts. Overpass (https://wiki.openstreetmap.org/wiki/Overpass_API) allows 10,000 queries and 1 GB per day on the main instance, and "divide those numbers by 100" for regular use: **extracts, not Overpass**, are the right route.

## 3 Table: the 70 indicators

Legend. **P1** = GHS-POP E2020 100 m. **P2** = OSM extracts for the 11 cities. Download estimates are in §5.
`no*` = needs another global source, not assessed here. "Reason" quotes the catalogue's own limit where there is one.

| id | name | dimension | source and version | all 11 cities | reason | estimated download |
|---|---|---|---|---|---|---|
| M01 | Building coverage | 01 Morphology | Overture 2026-11-18.0 (schema v2.0.0), buildings; OSM | parziale | Footprints exist everywhere, but completeness differs a lot (see §4); Overture merges OSM with ML footprints | Overture: not stated by the source; OSM: see P2 |
| M02 | FAR (Floor Area Ratio) | 01 Morphology | none of the four | no | Floors (`num_floors`, `building:levels`) are sparse and no global source of floors exists. The height/3 m scenario is allowed only as a separate P series | — |
| M03 | Weighted mean height | 01 Morphology | GHS-BUILT-H R2023A (2018) / GHS-BUILT-S R2023A | sì | Raster estimate at 100 m, 2018 only; not the observed height of each building (catalogue rule) | GHS-BUILT-H tiles: size not read |
| M04 | Volumetric intensity | 01 Morphology | GHS-BUILT-H R2023A (2018) / GHS-BUILT-S R2023A; or footprints × GHS-BUILT-H | sì | Proxy from rasters; share of buildings with a known height is not defined for a raster | GHS-BUILT-S/H tiles: size not read |
| M05 | Median area of blocks enclosed by the network | 01 Morphology | OSM, Geofabrik extracts (date of download) | sì | Polygonise the street network; road completeness is high globally (83%, §4) but the rule for edge polygons must be versioned | P2 (OSM) |
| M06 | Building compactness | 01 Morphology | Overture 2026-11-18.0 (schema v2.0.0), buildings; OSM | parziale | Follows M01 completeness and the generalisation of the footprints | as M01 |
| M07 | Morphological diversity | 01 Morphology | Overture 2026-11-18.0 (schema v2.0.0), buildings; OSM | parziale | Needs footprint area and height classes; height is sparse, so the class system must degrade to area only where height is missing | as M01 |
| G01 | Vegetated cover | 02 Green and Blue | WorldCover v200 (2021) | sì | Computed (Proxy), 11 cities | 0 (cached, 992.8 MB) |
| G02 | Tree-class cover | 02 Green and Blue | WorldCover v200 (2021) | sì | Computed (Proxy), 11 cities | 0 (cached) |
| G03 | Water cover | 02 Green and Blue | WorldCover v200 (2021) | sì | Computed (Proxy), 11 cities | 0 (cached) |
| G04 | Residents within 300 m walking of a public green entrance | 02 Green and Blue | OSM, Geofabrik extracts (date of download); GHS-POP R2023A, E2020, 100 m, V1-0 | parziale | Park polygons are mapped; public entrances are rarely mapped, so access needs an assumption on entrances; denominator is residents, from a modelled grid | P1 + P2 |
| G05 | Public green space per inhabitant | 02 Green and Blue | OSM, Geofabrik extracts (date of download); GHS-POP R2023A, E2020, 100 m, V1-0 | parziale | Public vs private green is an OSM tagging question; city total only. Denominator is modelled population (GHS-POP), not the official one | P1 + P2 |
| G06 | Fragmentation of vegetation patches | 02 Green and Blue | WorldCover v200 (2021) | sì | Computed (Proxy), 11 cities | 0 (cached) |
| G07 | Impervious surface | 02 Green and Blue | none (WorldCover built-up is a separate proxy) | no | Missing by catalogue rule: no imperviousness layer. A separate 'built-up cover' proxy could be offered under another name | — |
| C01 | Land surface temperature (LST) | 03 Urban Climate | Landsat C2 L2 ST (not among the four families) | no* | *Feasible with another global source; not assessed here. Needs authentication and scene selection | not assessed |
| C02 | Surface anomaly | 03 Urban Climate | Landsat C2 L2 ST | no* | As C01 | not assessed |
| C03 | Air temperature | 03 Urban Climate | ERA5-Land (not among the four families) | no* | *Feasible as a coarse P at about 0.1°; not microclimate at 250 m. Not assessed here | not assessed |
| C04 | Population exposure to surface heat | 03 Urban Climate | Landsat C2 L2 ST + GHS-POP R2023A, E2020, 100 m, V1-0 | no* | *Needs LST; the population half is available (P1) | P1 + Landsat not assessed |
| C05 | Radiation and shade | 03 Urban Climate | none | no | Needs a validated simulation with 3D, trees and weather. Missing by catalogue rule | — |
| C06 | Ventilation and comfort | 03 Urban Climate | none | no | Needs a model and inputs (wind, UTCI). Missing by catalogue rule | — |
| C07 | Precipitation and flood exposure | 03 Urban Climate | ERA5-Land (rainfall branch) | no* | *Rainfall branch only, from ERA5-Land. Flood exposure stays M without a hazard map. Not assessed here | not assessed |
| W01 | Pedestrian intersection density | 04 Walkability | OSM, Geofabrik extracts (date of download) | sì | Intersections from the street network; simplification of technical nodes needed | P2 |
| W02 | Median segment length between intersections | 04 Walkability | OSM, Geofabrik extracts (date of download) | sì | Segment lengths from the network | P2 |
| W03 | Pedestrian network continuity | 04 Walkability | OSM, Geofabrik extracts (date of download) | sì | Largest connected component of the pedestrian network; depends on road/path completeness | P2 |
| W04 | Sidewalks with confirmed presence | 04 Walkability | OSM, Geofabrik extracts (date of download) | parziale | `sidewalk` tag coverage is very uneven; publish `known_fraction` and never turn unknown into 'no sidewalk' | P2 |
| W05 | Mapped crossings | 04 Walkability | OSM, Geofabrik extracts (date of download) | parziale | Crossings are partially mapped; completeness must be shown next to the value | P2 |
| W06 | Route gradient | 04 Walkability | Copernicus DEM (not among the four families) | no* | *Needs elevation; WorldCover/OSM/GHS give none. DSM is not a kerb survey. Not assessed here | not assessed |
| W07 | Detour ratio | 04 Walkability | OSM, Geofabrik extracts (date of download) | sì | Network vs Euclidean distance for defined origin-destination pairs; the pairs must be fixed first. Compute-heavy | P2 |
| T01 | Residents within 500 m walking of a stop | 05 Transit Access | OSM, Geofabrik extracts (date of download); GHS-POP R2023A, E2020, 100 m, V1-0 | parziale | Stops are mapped unevenly (Singapore and Zagreb have official feeds); proximity is not frequency | P1 + P2 |
| T02 | Service frequency | 05 Transit Access | GTFS feed (not among the four families) | no | Needs a GTFS feed with calendar; OSM has no timetable | — |
| T03 | Service span | 05 Transit Access | GTFS feed | no | As T02 | — |
| T04 | Access to the frequent network | 05 Transit Access | GTFS feed | no | As T02 | — |
| T05 | Reachable opportunities | 05 Transit Access | GTFS feed + OSM | no | Needs timetables for multimodal routing | — |
| T06 | Accessible stops and stations | 05 Transit Access | OSM, Geofabrik extracts (date of download) | parziale | `wheelchair` on stops is sparse; stays partial O and an unknown flag is not 'no' | P2 |
| T07 | Trips with accessible vehicles | 05 Transit Access | GTFS feed | no | Needs `wheelchair_accessible` per trip | — |
| A01 | Access to primary school | 06 Daily Amenities | OSM, Geofabrik extracts (date of download); GHS-POP R2023A, E2020, 100 m, V1-0 | parziale | School points/polygons by `amenity=school`; primary level is not always tagged; population aged 6-11 is not in GHS-POP, so the denominator is all residents | P1 + P2 |
| A02 | Access to nurseries | 06 Daily Amenities | OSM, Geofabrik extracts (date of download); GHS-POP R2023A, E2020, 100 m, V1-0 | parziale | `amenity=kindergarten`/`childcare`; no capacity | P1 + P2 |
| A03 | Access to primary healthcare | 06 Daily Amenities | OSM, Geofabrik extracts (date of download); GHS-POP R2023A, E2020, 100 m, V1-0 | parziale | Doctors, clinics, hospitals mapped unevenly; classes must not be merged | P1 + P2 |
| A04 | Access to food shops | 06 Daily Amenities | OSM, Geofabrik extracts (date of download); GHS-POP R2023A, E2020, 100 m, V1-0 | parziale | Supermarkets/grocery/markets under a fixed taxonomy; informal food retail is not in OSM | P1 + P2 |
| A05 | Access to a pharmacy | 06 Daily Amenities | OSM, Geofabrik extracts (date of download); GHS-POP R2023A, E2020, 100 m, V1-0 | parziale | `amenity=pharmacy`; opening hours rarely complete | P1 + P2 |
| A06 | Access to sport, culture and recreation | 06 Daily Amenities | OSM, Geofabrik extracts (date of download); GHS-POP R2023A, E2020, 100 m, V1-0 | parziale | Three subseries (sport, culture, recreation) mapped with very different density | P1 + P2 |
| A07 | Proximity mix | 06 Daily Amenities | OSM, Geofabrik extracts (date of download); GHS-POP R2023A, E2020, 100 m, V1-0 | parziale | Needs A01-A06; a class missing from OSM would lower the score as if absent | P1 + P2 |
| H01 | Dwelling density | 07 Housing | none of the four (census/CBS) | no | Buildings are not dwellings; needs a census or register | — |
| H02 | Floor area per person | 07 Housing | none (census) | no | Needs floor area of occupied dwellings | — |
| H03 | Overcrowding | 07 Housing | none (census) | no | Needs rooms and persons per household | — |
| H04 | Dwelling age and type | 07 Housing | none (census/register) | no | Age/type of dwellings; satellite age is a separate P series | — |
| H05 | Vacancy and poor conditions | 07 Housing | none (census) | no | Vacancy and condition from census | — |
| H06 | Certified energy performance | 07 Housing | none (EPC registers) | no | No EPC register in the four families | — |
| H07 | Measured energy consumption | 07 Housing | none (CBS and utilities) | no | Measured energy consumption | — |
| F01 | Rent to income | 08 Affordability | none | no | Needs matched rent and income | — |
| F02 | Price to income | 08 Affordability | none | no | Needs prices and incomes | — |
| F03 | Housing cost overburden | 08 Affordability | none | no | Needs the joint distribution of costs and incomes | — |
| F04 | Weight of energy expenditure | 08 Affordability | none | no | Needs energy spending and income | — |
| F05 | Median equivalised disposable income | 08 Affordability | none | no | Needs income microdata or tables | — |
| F06 | Relative poverty | 08 Affordability | none | no | Needs income against the national median | — |
| F07 | Distribution of prices and rents | 08 Affordability | none | no | Needs price and rent data | — |
| S01 | Access gap | 09 Social Inclusion | none | no | Needs groups and compatible geographies; derived from access indicators and census groups | — |
| S02 | Dissimilarity index | 09 Social Inclusion | none | no | Needs two population groups by unit | — |
| S03 | Wheelchair accessibility | 09 Social Inclusion | OSM, Geofabrik extracts (date of download) | parziale | `wheelchair`, `incline`, `kerb`, `width` tags are sparse; only a strict/permissive interval is possible and an audit is required | P2 |
| S04 | Step-free access | 09 Social Inclusion | OSM, Geofabrik extracts (date of download) | parziale | Steps and lifts partially mapped; unknown stays unknown | P2 |
| S05 | Supports for blind or partially sighted people | 09 Social Inclusion | OSM, Geofabrik extracts (date of download) | parziale | `tactile_paving` and `traffic_signals:sound` are partially mapped; audit required | P2 |
| S06 | Economically accessible services | 09 Social Inclusion | none | no | Needs fares and exemptions | — |
| S07 | Participation and perceived inclusion | 09 Social Inclusion | none | no | Needs a survey | — |
| R01 | Usable public space per inhabitant | 10 Public Realm | OSM, Geofabrik extracts (date of download); GHS-POP R2023A, E2020, 100 m, V1-0 | parziale | Open public spaces from OSM tags; the public/private boundary is a tagging choice | P1 + P2 |
| R02 | Share of usable public land | 10 Public Realm | OSM, Geofabrik extracts (date of download) | parziale | Share of public land; same tagging issue as R01 | P2 |
| R03 | Continuity of public spaces | 10 Public Realm | OSM, Geofabrik extracts (date of download) | parziale | Pedestrian network inside public spaces; needs R01 geometry | P2 |
| R04 | Shade in public space | 10 Public Realm | none | no | Needs 3D and weather. Missing by catalogue rule | — |
| R05 | Seating and lighting | 10 Public Realm | OSM, Geofabrik extracts (date of download) | parziale | Benches and `lit` are mapped very unevenly; a zero is not publishable | P2 |
| R06 | Accessible public toilets | 10 Public Realm | OSM, Geofabrik extracts (date of download) | parziale | `amenity=toilets` with `wheelchair`; access conditions are separate attributes | P2 |
| R07 | Perceived safety | 10 Public Realm | none | no | Needs a survey | — |


## 4 OSM and Overture: how much completeness changes between the 11 cities

**What the evidence says, and what it does not.** There is no per-city completeness figure for
Overture, and no cross-regional study of POIs, public-transport stops or sidewalks that I could find. The
evidence I have is for buildings and roads, by region. It is a proxy for the other classes, and the plan says so.

| Evidence | Figure | Source |
|---|---|---|
| OSM building footprints, share of urban centres above 80% complete | 1,848 centres (16% of urban population); below 20% for 9,163 cities (48% of urban population) | Herfort et al. 2023, *Nature Communications* 14:3985, https://doi.org/10.1038/s41467-023-39698-6 |
| OSM building completeness by region (mean) | Europe & Central Asia 71%; Sub-Saharan Africa 30% (raised by humanitarian mapping); Latin America & Caribbean 20%; East Asia & Pacific 20%; South Asia 9% | same paper |
| OSM road completeness | about 83% globally (95% CI 81–84%); more than 40% of countries are above 95%; U-shaped with population density | Barrington-Leigh & Millard-Ball 2017, *PLOS ONE* 12(8):e0180698, https://doi.org/10.1371/journal.pone.0180698 |
| OSM sidewalk tags, one US study | agreement with street view at 57.8% of 6,103 points; judged too incomplete for walkability research | Nichols, Groth, Quinn (2026), https://www.cdc.gov/pcd/issues/2026/26_0255.htm |
| Overture footprint sources | OSM has the highest conflation priority; also Esri Community Maps, Spain's IGN, City of Vancouver, Microsoft, Google Open Buildings | https://docs.overturemaps.org/guides/buildings/ |
| Google Open Buildings coverage | "Africa, South Asia, South-East Asia, Latin America and the Caribbean" | https://sites.research.google/gr/open-buildings/ |
| Building height or floors in OSM | **no global percentage found**; one search snippet gave 4.7% for Japan (not verified) | lead only: ISPRS Archives XLVIII-4/W15 (2025); and Biljecki et al. 2023, https://doi.org/10.1016/j.buildenv.2023.110295 (read the tables directly) |

Caveats on these figures: they are regional means, not city values, and Herfort's completeness is relative to a
reference building-area estimate, not to the true stock. The per-city values are in the paper's open data
(figshare doi 10.6084/m9.figshare.22217038): reading them would need a download, which I did not make. The
quotes passed through a summarising reader: check them against the PDFs before they go into the thesis.

**Reading for the 11 cities** (regional membership is my assignment, by the World Bank regions the paper uses):

| City | Region in the paper | Expectation for OSM buildings | Overture footprints likely from |
|---|---|---|---|
| Rotterdam, Barcelona, Kraków, Zagreb, Tirana, Skopje | Europe & Central Asia (mean 71%) | highest of the eleven, still different between cities | OSM first, plus Esri, Microsoft; IGN for Spain |
| São Paulo, Bogotá | Latin America & Caribbean (mean 20%) | low on average; large cities can be far above the mean | OSM plus Google and Microsoft ML |
| Singapore, Jakarta | East Asia & Pacific (mean 20%) | low on average; unknown per city | OSM plus ML sources |
| Nairobi | Sub-Saharan Africa (mean 30%) | the mean is lifted by humanitarian mapping, so Nairobi may differ from the region; unknown | OSM plus Google Open Buildings |

So **Barcelona against Nairobi is the case you named**: the evidence says a large gap is plausible, but it does
not give the two cities' numbers. We would measure them instead of assuming.

**How we would declare it.** Proposal, to be approved before it is built:
1. **Compute a coverage index per city and per cell from the data we hold**, not claim one from a paper: the
   footprint area (Overture, and OSM alone) divided by the built-up surface of GHS-BUILT-S 2020 for the same
   cell. It is a Proxy cross-check between two independent sources, and it is labelled so.
2. **Publish it as a layer and as a number per city** in the manifest, next to each building indicator
   (M01, M06, M07), with the Herfort regional figure cited as context, never as the city's value.
3. **A cell below a threshold fixed in advance gets `insufficient_coverage`**, as the gap cells already do:
   missing is not zero. The threshold is a design choice and goes in `config/` with its reason.
4. **A zero count is not published** for amenities, stops, crossings, benches or toilets (the dossier says no
   POI in OSM means no mapped POI, not no service). Counts appear only where the coverage rule is met.
5. **The Method dialog gets a "Completeness" entry** with the paper citations and the city table above, using
   the same mechanism as the "Known limits" already shown.
6. Heights: report the share of buildings with a height or floor count per city, and keep M02 Missing.

## 5 Download estimates

| Package | What | Size | Basis |
|---|---|---|---|
| WorldCover | 14 tiles | 0 (992.8 MB cached) | done |
| **P1** GHS-POP | E2020, 100 m, Mollweide, **tiles** (not the 4.7 GB global zip) | **estimate ≤ 0.9 GB**: up to 10 tiles at most 97 MB each | the tile listing shows sizes from 1.6 MB to 97 MB and about 156 tiles; the tile index was not read, so the number of tiles per city and the tile grid are **not confirmed** |
| **P2** OSM | 11 Geofabrik extracts | **3.5 GB** (listed sizes: Zuid-Holland 203 MB, Cataluña 262 MB, Małopolskie 195 MB, Sudeste 824 MB, Malaysia-Singapore-Brunei 242 MB, Albania 52.1 MB, Macedonia 28.6 MB, Croatia 193 MB, Colombia 319 MB, Kenya 336 MB, Java 858 MB) | Geofabrik pages, 2026-11-25; Jakarta uses Java, Singapore the three-country file. Clipping to each perimeter needs a PBF tool (a new dependency to approve) |
| P3 GHS-BUILT-H and -S | tiles for the same cities | not read | listing not opened |
| P4 Overture buildings | one bounding box per city, GeoParquet | **not stated by the source.** My order of magnitude is 0.3–1.5 GB for the eleven; it is a guess | measure on one city first: it would need your approval, as every download does |

At an assumed 10 MB/s (an assumption: the real rate is measured on the first tile), P1 and P2 together are
about 12 minutes of transfer. **Transfer is not the bottleneck; computing and validating are.** Overture
keeps releases "for a maximum of 60 days": release 2026-11-18.0 stays until about 17 January 2027, and the
next one (2026-12-16.0) arrives after the deadline, so we pin 2026-11-18.0 and archive the hash.

## 6 Decisions of 26 November and what the research found

Nothing below was downloaded unless it says so. Pages were read on 26 November; where a page could not be read, a
number is my estimate, or a fact comes from a search snippet, the text says so.

### 6.1 Landsat, DEM, ERA5 (C01–C04, C07, W06)
| Source | Route | Licence (as read) | Status |
|---|---|---|---|
| **Landsat 8/9 Collection 2 Level-2 ST** (C01, C02, C04) | Microsoft Planetary Computer, collection `landsat-c2-l2`, anonymous SAS token, windowed reads of cloud-optimised GeoTIFFs. USGS DOI https://doi.org/10.5066/P9OGBGM6 | USGS: "There are no restrictions on the use of Landsat products." Citation: EROS Center (2020), Landsat 8-9 OLI/TIRS Level-2, Collection 2, USGS. Planetary Computer's own collection metadata says "proprietary" with no licence link: the USGS statement is the one we cite | catalogue searched, **nothing downloaded**; the scene plan is in §6.2 and waits for approval |
| **Copernicus DEM GLO-30** (W06) | public bucket `copernicus-dem-30m` (eu-central-1); the anonymous listing answers; key `Copernicus_DSM_COG_10_<NS>_00_<EW>_00_DEM/…tif` | "available on a free basis for the general public under the terms and conditions of the Licence"; attribution "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved"; for modified data "produced using Copernicus WorldDEM-30" plus the same notice. It is a surface model (buildings and vegetation included). The full licence text was not read | **reachable**: 14 tiles listed, **524,519,914 bytes (524.5 MB)** as an upper bound (both neighbouring tiles listed for São Paulo, Zagreb and Bogotá). Not downloaded |
| **ERA5-Land** (C03, C07) | Copernicus CDS, dataset `reanalysis-era5-land` | CC BY 4.0; DOI 10.24381/cds.e2161bac; "provide clear and visible attribution to the Copernicus programme" | **postponed to tomorrow**: needs your CDS account, acceptance of the licence on the dataset's Download tab, and the token in `%USERPROFILE%\.cdsapirc`. The cost limit of a request is 12,000 units (one field, one hour, a small box = 2) |

### 6.2 Landsat scene plan (for your approval; nothing downloaded)
Catalogue facts: the STAC search answered anonymously. ST is the asset `lwir11` (`ST_B10`, scale 0.00341802, offset 149, nodata 0,
native thermal resolution 100 m, delivered at 30 m); the mask is `qa_pixel`. **Two scenes in the Bogotá search have no `lwir11`
asset at all** (the thermal product was not produced), so a scene without ST is excluded, not treated as zero.

Rules, from the dossier and your instruction: ST = DN × 0.00341802 + 149 − 273.15 (°C); mask `qa_pixel` fill, dilated cloud,
cirrus, cloud, cloud shadow and snow; **at least 3 valid observations per pixel**, otherwise the pixel is Missing with
`insufficient_coverage`; median of the valid passes. Collection category T1, Landsat 8 and 9, 2023 to early 2026.
The "at least 3 observations" rule is the dossier's: the USGS pages do not state it.

| City | Window (why) | Path/row | Scenes | Date range | Full files (upper bound) | Windowed read (uncompressed, upper bound) |
|---|---|---|---|---|---|---|
| Rotterdam | Jun–Aug | 198/024, 199/024 | 16 | 2023-06-05 – 2025-06-18 | 1.30 GB | 58 MB |
| Barcelona | Jun–Aug | 197/031, 198/031 | 16 | 2023-07-08 – 2025-08-15 | 1.26 GB | 17 MB |
| Kraków | Jun–Aug | 188/025 | 8 | 2023-07-18 – 2025-08-16 | 0.71 GB | 19 MB |
| Zagreb | Jun–Aug | 189/028, 190/028 | 16 | 2023-06-30 – 2025-08-15 | 1.33 GB | 101 MB |
| Tirana | Jun–Aug | 186/031 | 8 | 2023-07-12 – 2025-08-10 | 0.62 GB | 86 MB |
| Skopje | Jun–Aug | 185/031 | 8 | 2023-07-13 – 2025-08-27 | 0.65 GB | 38 MB |
| São Paulo | Dec–Mar (warm, wet season; 33 scenes under 40% cloud against 27 in Jun–Aug) | 219/076, 219/077 | 16 | 2023-12-02 – 2026-03-21 | 1.27 GB | 245 MB |
| Singapore | Jun–Sep (18 scenes under 40% cloud against 10 in Feb–Apr; no real season) | 125/059 | 10 | 2023-06-23 – 2025-09-24 | 0.66 GB | 213 MB |
| Jakarta | Jun–Sep (dry season; more usable scenes than Dec–Mar) | 122/064, 122/065 | 14 | 2023-07-12 – 2025-08-26 | 1.12 GB | 686 MB |
| Nairobi | Dec–Mar (warm, dry) | 168/061 | 8 | 2024-12-07 – 2026-02-12 | 0.70 GB | 55 MB |
| Bogotá | Dec–Mar (dry); **cloud limit relaxed to 60%** because only 5 scenes are under 40% | 008/057 | 8 | 2023-12-12 – 2026-02-27 | 0.70 GB | 34 MB |
| **Total** | | | **128** | | **10.3 GB** | **about 1.55 GB** |

How the weight is read: one thermal file is 65 to 88 MB (HTTP HEAD on signed URLs, one scene per path/row) and one `qa_pixel` file
0.4 to 2.8 MB. **I propose windowed reads of the cloud-optimised files** (only the city's box is read), not whole scenes: the volume is
then at most about 1.55 GB uncompressed and in practice well under that. Whole scenes would be 10.3 GB. Both numbers are upper
bounds from my arithmetic, not measured. The scene list with ids is kept in the working notes and goes into `docs/SOURCES_LOG.md` once read.

**Coverage, Singapore and Jakarta (probe of one scene each, 27 November; small window reads, nothing stored).**
| | Singapore, `LC09_L2SP_125059_20250706_02_T1` | Jakarta, `LC09_L2SP_122064_20240831_02_T1` |
|---|---|---|
| Pixels inside the perimeter | 1,846,376 | 7,321,705 |
| ST not produced (value 0) | 4.6% | 6.7% (all of it QA "fill", i.e. outside this scene) |
| Cloud, shadow, cirrus | 7.1% | 0.5% |
| Flagged water by QA_PIXEL | 53.7% | 83.2% |
| ST valid on water pixels | 100% | 100% |
| ST valid on land pixels | 90.1% | 60.2% |
| ST range on valid pixels | 29.8 – 54.6 °C, median 32.5 | 16.6 – 58.3 °C, median 27.3 |

What this says:
- **Surface temperature is produced over the sea too.** The Collection 2 product does not leave water empty; the gaps are fill and cloud. So the question is not "is ST there" but "which pixels may enter a land indicator". **Rule I propose:** LST is a land indicator, so water pixels (WorldCover class 80 or the QA water flag) are left out of every cell mean; a cell with too few land pixels is Missing with the reason written. Sea-surface temperature is not the surface temperature of the city.
- **Singapore is covered by one scene**, with 90% of land pixels valid in this scene; 10 scenes should give far more than 3 valid passes for almost every land pixel.
- **Jakarta needs both path/rows.** In the main scene 40% of the land pixels (the 6.7% of the perimeter that is fill, against 16.8% of the perimeter that is land) are outside the footprint: they are covered by the second path/row (122/065), which is why 6 of the 14 scenes are for it. With only the main path/row Jakarta's south would be Missing.
- **Not yet shown:** the 3-observation rule across scenes. It can only be counted once the 128 scenes are read; I will report the number of cells that fail it before anything is published.

**Bogotá is the weakest case** (persistent cloud): some cells will probably fail the 3-observation rule and stay Missing. If too many fail,
the fallback is to widen the years to 2020–2022, and I will report the cell count before publishing.

### 6.3 Shade, wind and comfort: C05, C06, R04 — Infrared.city (postponed)
What I read (nothing signed up, nothing run), at https://infrared.city:
- **Analyses and outputs:** wind speed, pedestrian wind comfort, solar radiation, sky view factor, direct sun hours, daylight availability, UTCI, thermal-comfort statistics. Units: UTCI °C, solar kWh/m², sun hours h, wind m/s. Ground cells of 1 m. **Tiles are 512 m**; at most 100 non-empty tiles per run.
- **Inputs:** an area polygon (GeoJSON), buildings, terrain and context in metres, trees and ground materials by lon/lat; weather as a user EPW or the public catalogue ("16,757 stations", one typical year, "2009 to 2023 for most stations"; the weather provider is not named and its licence is a separate matter). Overture footprints are named as a public building source.
- **Access:** platform in the browser, plugins (Grasshopper, QGIS, ArcGIS Pro), API/SDK (`https://api.infrared.city/v2`, key in `x-api-key`).
- **Price (EUR):** Free: 900 tokens once, valid 42 days, €1.00 per simulation. Starter €240/yr (€0.40 per simulation), Advanced €1,200/yr (€0.34), Pro €6,000/yr (€0.17). **No academic or student terms found.**
- **Publishing the results: the Terms of use say nothing.** The page is marked "Draft. Pending legal review." Ownership of outputs, publication, redistribution, commercial use and attribution are all "not stated". **Written permission is needed before publishing any result** (info@infrared.city).
- **Open alternatives** (licence from each official repository page): Ladybug AGPL-3.0; UMEP-processing GPL-3.0 (that it includes SOLWEIG was not confirmed); pvlib BSD-3-Clause (shading only, no UTCI or wind).

**What you need to do:** create the account (the free tier is enough to test), then write to the company asking for written permission to publish derived maps and numbers, saying that it is a thesis and the app is public. I need nothing else from you.
**Dependence on buildings with heights.** The model needs a 3D city. Heights come from Overture (`height` and `num_floors` are described, but their coverage is not published) or OSM (no global figure found), so height availability must be tested before the sample is fixed.
**Sample neighbourhoods (my proposal, not chosen from data):** one 1 km × 1 km area per city, i.e. 4 tiles of 512 m, far below the 100-tile limit: Rotterdam Kop van Zuid, Barcelona Eixample, Kraków Kazimierz, São Paulo Pinheiros, Singapore Tiong Bahru, Tirana Blloku, Skopje Centar, Zagreb Donji grad, Bogotá Chapinero, Nairobi Kilimani, Jakarta Menteng. Each is a dense, mixed area, and **I would replace any whose footprints lack heights**. The cost is about 11 areas × 4 tiles × the analyses used; the token cost per analysis was not found, so I cannot give euros. Values would be published as **sample areas**, never as a city value.

### 6.4 GTFS city by city (T02–T05, T07)
A feed is not assumed to exist. Status as found on catalogues (Transitland returned HTTP 403, so its entries come from search snippets; no feed was downloaded):
| City | Status | Licence as stated | Note |
|---|---|---|---|
| Rotterdam | **feed found** (national multi-operator feed, includes RET) | OVapi README: "You are free to use this data, but there is no service level agreement (best-effort)"; no licence name | valid to about 12 Dec 2026; the upstream NDOV terms are not an open licence |
| Barcelona | **needs registration** (TMB API key); the FGC and Renfe Rodalies feeds need none | TMB: no licence stated | TMB data updated weekly |
| Kraków | **feed found** (ZTP, buses; tram not verified) | not stated | valid to Jan 2028; stop wheelchair field listed |
| São Paulo | **needs registration** (SPTrans developer login) | CC BY 4.0 per the Transitous aggregator, not per SPTrans | |
| Singapore | **no official GTFS found**; only community feeds derived from the LTA DataMall API (Singapore Open Data Licence) | | synthetic-looking validity; DataMall needs a key |
| Tirana | **feed found** (municipal) | CC BY-SA 4.0 per Transitous | no Mobility Database entry |
| Skopje | **feed found** (JSP, listed as official) | not stated | validity window only 25 Nov – 4 Dec 2026 |
| Zagreb | **feed found** (ZET) | "Otvorena dozvola / Open Licence – The Republic of Croatia" (ZET page) | valid to Mar 2027 |
| Bogotá | **feed found** (SIMUR, TransMilenio/SITP) | CC BY 4.0 per the World Bank catalogue, not confirmed on a Bogotá page | |
| Nairobi | **historical only** (Digital Matatus 2012–2015; update 2019–2020, expired) | not stated | no current feed |
| Jakarta | **feed found** (TransJakarta) | not stated; an OSM thread says to check permission | |

So the GTFS indicators are computable city by city: 7 cities have a feed without registration (Rotterdam, Kraków, Tirana, Skopje, Zagreb, Bogotá, Jakarta), 2 need
registration (Barcelona, São Paulo), and Singapore and Nairobi have none usable. T06 and T07 depend on the `wheelchair_*` fields, visible for only a few feeds; they
must be read in the files after an approved download.

### 6.5 Local censuses: Rotterdam, Barcelona, Zagreb (H01–H07, F01–F07)
| Indicator | Rotterdam (CBS 85984NED, CC BY 4.0, open API, buurt) | Barcelona (Open Data BCN CC BY 4.0; Idescat; ICAEN) | Zagreb (DZS, licence not stated) |
|---|---|---|---|
| H01 | dwellings / land area, derived (M000297, A047044) | not confirmed | city level only |
| H02 | not available | cadastral average surface (section; Proxy) | not found |
| H03 | not available (household size only) | 2011 only, barri | city average from rooms and households |
| H04 | type shares + two age bands | average age (section) | city level only |
| H05 | unoccupied dwellings % (Proxy) | not found | city level |
| H06 | EP-Online bulk file; API key needed; licence not stated | ICAEN register (1.34 M rows; licence "see Terms of Use") | no public file found: Missing |
| H07 | CBS mean gas and electricity per dwelling (buurt) | not found | not found |
| F01, F02 | WOZ value and income; no rent; WOZ is an assessed value | rent only per municipality (Incasòl); cadastral value | not found |
| F05 | CBS standardised income (buurt) | INE atlas median per consumption unit (section) | not found |
| F06 | CBS poverty rate on the national line (Proxy, not 60% of the median) | derivable from section medians (approximation) | not found |
| F07 | no | price bands per municipality only | not found |

Rotterdam is by far the richest. Barcelona is partial and at section level. Zagreb gives only city totals, so most H and F rows stay Missing there.
Not read: Rotterdam's own portal (unreachable), Barcelona's 2021 census at section level, the Croatian licences.

### 6.6 Inclusion: S01, S02, S06 and R07
- **S01 (access gap) with population by group.** WorldPop age and sex structures exist (Global2 R2025A v1, 2015–2030, 100 m and 1 km, CC BY 4.0; the 2000–2020 series is Global1, archived). Both WorldPop and GHS-POP are top-down disaggregations of census counts. **WorldPop's totals are constrained to the UN World Population Prospects 2024 and GHS-POP's are not, and WorldPop uses GHS-BUILT-S and -V as a base, so the two are not independent**; their counts for a city will not agree. My reading of the catalogue rule: using WorldPop age groups in all eleven cities while GHS-POP gives the totals is **not strictly "alternating between neighbourhoods"**, but multiplying one by the other would be an undeclared hybrid. **Recommendation, option A:** WorldPop (Global2, one year) for both totals and groups in all eleven cities, as a second population source labelled as such. **Option B:** use only WorldPop's age/sex *shares* everywhere, labelled Proxy. The release statement itself calls the product an "alpha version" and warns it may not capture high urban densities well. **Decision needed from you.**
- **S02 (dissimilarity) and S06 (affordable services): only where local data exist.** S02 needs two groups per small unit: the coarse origin groups per buurt in Rotterdam (CBS) are the only candidate found. S06 needs fares and exemptions: none found. Both stay Missing elsewhere with the reason `not_sourced`.
- **R07 (perceived safety): EU Quality of Life in European Cities.** Latest edition 2023 (83 cities, "more than 70 000 interviews"). **Included: Rotterdam, Barcelona, Kraków, Zagreb, Tirana, Skopje. Not included: São Paulo, Singapore, Bogotá, Nairobi, Jakarta** (no chapter in the technical report): those five stay Missing with the reason "not in survey coverage". Wording: "I feel safe walking alone at night in my city" and "…in my neighbourhood"; scale 1–4 plus Don't know. Samples 845–873 per city. Data: aggregated XLSX by city and microdata on the European Commission page; Eurostat's `urb_percep` mirror stops at 2019 in what I could read. Licence: not stated on the Commission page; the report's boilerplate on data.europa.eu is general reuse text. It is a **city value, Observed by survey, not a map**.
- **Safetipin (Bogotá, Nairobi, Jakarta).** Audits were run in 2016–17 (years from file names and partial text); the reports are PDFs: Bogotá 19,351 audit pins, 4/5; Nairobi 11,807 pins, 3.1/5; Jakarta 2,095 audits, 2.5/5. **No bulk download, no API and no licence found**; the terms page could not be read. Not usable as a layer. At most a cited city figure from the report; I would not digitise the map images without written permission. Recommended: R07 stays Missing in these three, with the reason "no open dataset".

### 6.7 Two series with their own names (not the originals)
- **M02-S "Floor-area ratio, height/3 m scenario (Proxy)"**, separate from M02. Floor area ≈ built-up surface × height ÷ 3 m, from GHS-BUILT-S and GHS-BUILT-H (2018, a raster estimate), 100 m. It is a scenario and not a floor-count measure: M02 itself stays Missing.
- **G07-P "Built-up surface share, GHS-BUILT-S (Proxy)"**, separate from G07. It is not imperviousness; G07 stays Missing. GHS-BUILT-S R2023A covers 1975–2030, derived from Sentinel-2 and Landsat; its resolution is **not stated** on the page I read.
Both need the GHS-BUILT files (listing not yet read; sizes unknown).

## 7 The plan in three tiers
Today is Thursday 26 November; the deadline is Monday 14 December (18 days). Each download is shown first, and each step ends with typecheck, build and tests.

### Tier 1 — indispensable (by 11 December)
| Item | Indicators | Download | Time (my estimate) |
|---|---|---|---|
| **Population support layer** (downloaded and computed; export to the release and the Data view still to do) | support layer; denominators | 329.4 MB, **done** | 1 day to export and show it |
| OSM extracts, then the street network | W01, W02, W03, M05, W07 | about 3.5 GB (11 extracts) | 4–5 days |
| OSM points and areas, with population | G04, G05, T01, T06, A01–A07, R01–R03, R05, R06, S03–S05 | none beyond the extracts | 5–6 days after the network |
| GHS-BUILT S and H | M03, M04, **M02-S**, **G07-P** | not read | 2 days |
| Landsat LST (windowed reads; plan in §6.2) | C01, C02, C04 | up to about 1.55 GB read (10.3 GB if whole scenes) | 3 days |
| Copernicus DEM | W06 (slope on OSM edges) | 524.5 MB upper bound | 1–2 days |

Tier 1 adds up to about 12–15 working days in sequence; several steps run in parallel because the downloads take minutes, not days.

### Tier 2 — if there is time
| Item | Indicators | Download | Time |
|---|---|---|---|
| Overture buildings (release 2026-11-18.0) | M01, M06, M07 with the coverage index of §4 | not stated by the source: measure Rotterdam first | 3–4 days |
| GTFS for the 7 cities with a free feed (+ Barcelona and São Paulo after registration) | T02–T05, T07, per city | small (feeds are usually megabytes; not measured) | 3 days |
| Rotterdam CBS (H, F), Barcelona section data and ICAEN | H01, H04, H05, H07, F05, F06 (Rotterdam); H02, H04, H06, F05 (Barcelona) | CBS API: not measured; ICAEN 1.3 M rows | 3–4 days |
| WorldPop age/sex, option A | S01 | per-country files, size not found | 2 days |
| EU Quality of Life 2023 | R07 for six cities | one XLSX, size not shown | half a day |

### Tier 3 — sample test only
| Item | Indicators | Condition |
|---|---|---|
| Infrared.city on one 1 km area per city | C05, C06, R04 | your account and **written permission to publish**; heights must exist; results only as sample areas |
| ERA5-Land | C03, C07 (rainfall branch) | your CDS account (tomorrow); coarse 0.1°, not microclimate |
| S02 for Rotterdam; Safetipin as a cited figure | S02; R07 context | local data only; Safetipin offers no download |

### Not attempted
Zagreb sub-city housing, S06, Singapore GTFS, Nairobi current GTFS, R07 in five cities, and H and F outside Rotterdam, Barcelona and Zagreb stay **Missing with a reason**, as before.

## 8 Decisions I need from you
1. **Approve the Landsat plan in §6.2** (128 scenes, windowed reads, up to about 1.55 GB; or whole scenes at 10.3 GB). I will first read one small window over Singapore to check whether ST exists over water.
2. **S01: option A or B** (§6.6).
3. **Approve Copernicus DEM** (14 tiles, up to 524.5 MB).
4. Tomorrow: your CDS account for ERA5-Land, and the email to Infrared.city for written permission.
5. The ODbL position with your supervisor, before OSM and Overture reach the published layers.

## 9 Earlier version (25 November): ordering by effect over cost

Effect is the number of indicators unlocked, weighted by whether a dimension would otherwise stay empty. Cost is
download plus development and validation, in working days, my estimate.

| Rank | Package | Unlocks | Cost | Why this place |
|---|---|---|---|---|
| 1 | **P1 GHS-POP** | denominators for G04, G05, T01, A01–A07, R01, and the population support layer already planned | 1–2 days; ≤ 0.9 GB | every access indicator needs residents; smallest download |
| 2 | **P2 OSM network** (W01, W02, W03, M05, W07) | 5 indicators, all 11 cities, Walkability becomes the first new dimension | 4–5 days; part of 3.5 GB | the only package with indicators that are fully "sì" and new |
| 3 | **P2 OSM points and areas** (A01–A07, T01, T06, G04, G05, R01–R03, R05, R06, S03–S05) | 19 indicators, "parziale" | 5–6 days after 1 and 2 | largest count, but each needs a completeness rule; the cost is validation |
| 4 | **P3 GHS-BUILT** (M03, M04, plus the cross-check for §4) | 2 indicators and the completeness index | 1–2 days | cheap, and it makes P4 defensible |
| 5 | **P4 Overture buildings** (M01, M06, M07) | 3 indicators, "parziale" | 3–4 days | uneven completeness: do last, with the index |
| — | Landsat, ERA5-Land, Copernicus DEM, GTFS | C01–C04, C07, W06, T02–T05, T07 | not assessed | outside the four families; decide whether they enter the thesis |
| — | Housing, Affordability, Social Inclusion, R04, R07 | none from open global data | — | local statistical sources, one city at a time |

## 10 Earlier version (25 November): day-by-day plan

Today is Wednesday 25 November: 19 days. Every download is shown with URL, size and licence, and approved
first (rule in `CLAUDE.md`); each source is logged in `docs/SOURCES_LOG.md`. Each step ends with typecheck,
build and tests, and numbers reported.

| Dates | Step | Output |
|---|---|---|
| 25–27 Nov | You approve P1; I read the GHS-POP tile index, then download the tiles one by one with hash. Population per cell and per city; compare with official population where known | population support layer in the Data view |
| 27 Nov–3 Dec | You approve P2; download the 11 extracts one at a time, hash, log. Add and test a PBF clipping tool. W01, W02, W03, M05 | Walkability lit in 11 cities |
| 30 Nov–4 Dec (parallel) | P3 GHS-BUILT-H/S: M03, M04; the building cross-check | Morphology partly lit |
| 3–8 Dec | Amenities, transit stops, green and public realm from OSM and GHS-POP, with the coverage rule of §4 | 19 indicators, each with a completeness statement |
| 5–9 Dec | Probe one Overture bounding box (Rotterdam), report the real size, then the other ten; M01, M06, M07. Before the Overture release leaves the archive window | footprints and coverage index |
| 9–11 Dec | Completeness entry in the Method dialog; regenerate end to end (`regenerate`); validate; update `SOURCES_LOG.md` and `methodology.md` | one reproducible release |
| 11–13 Dec | Freeze. Screenshots at the four sizes, figures for the thesis, accessibility pass on the DNA rows | deliverables |
| 14 Dec | Buffer, not planned work | — |

**Risks.** (1) OSM completeness may force many cells to `insufficient_coverage` in Nairobi, Jakarta and Tirana:
it is a result, but it must be told in the text. (2) The ODbL question may change what can be published.
(3) The GHS-POP tile grid is unknown until the index is read. (4) The PBF clipping tool is a new dependency.
(5) W07 and all access indicators are compute-heavy; sampling rules must be fixed before running. (6) If I cut,
I cut P4 (Overture) first and keep M01 from OSM alone, labelled.

## 11 Earlier decisions
1. Do Landsat, ERA5-Land, Copernicus DEM and a GTFS feed enter the thesis, or stay Missing with their reason?
2. Approve the coverage-index proposal in §4 (and the threshold-in-config rule).
3. Approve P1 (GHS-POP tiles) once I have read the tile index and shown you the exact URLs and sizes.
4. Confirm the ODbL position with your supervisor before P2 and P4 go into published layers.
