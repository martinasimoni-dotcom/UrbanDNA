# Indicator plan — what the open global sources can and cannot give

Analysis only. **Nothing was downloaded** for this document: every figure below comes from pages and
open directory listings that were read on 2026-11-25. Where a page could not be read, or a number is my
own estimate, the text says so. Deadline: **14 December 2026**.

Scope requested: OSM, Overture buildings, GHS-POP and WorldCover. I also name GHS-BUILT (it is in the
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

## 6 Ordered by effect over cost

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

## 7 Plan to 14 December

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

## 8 Decisions I need from you
1. Do Landsat, ERA5-Land, Copernicus DEM and a GTFS feed enter the thesis, or stay Missing with their reason?
2. Approve the coverage-index proposal in §4 (and the threshold-in-config rule).
3. Approve P1 (GHS-POP tiles) once I have read the tile index and shown you the exact URLs and sizes.
4. Confirm the ODbL position with your supervisor before P2 and P4 go into published layers.
