# Hong Kong delivery route replay

This case study pairs a one-day archive of PM₂.₅ observations with a Hong Kong cycling graph. It tests when a delivery platform and a rider could both accept a paid detour under stated assumptions about dose, travel time and payment. All participation, routes and payments shown here are model outputs. The 18 districts are assigned by pickup location.

[Urban sensing and computing workflow](urban-workflow.pdf) · [Atlas of all 51 candidate directions under the top-up policy](route-atlas.pdf) · [Pricing conditions and proofs](../README.md)

## Results

The sample contains 33,931 directed pickup–delivery pairs from 2,736 matched pickup origins. The 24-hour window yielded 813,015 usable route-hours after 1,329 missing cases. With road-class contrasts allowed to vary between 50% and 100% of their baseline values, 1,808 route-hours on 104 directions passed the dose and time screens. An hour for one direction counts once, regardless of delivery demand.

| Policy on the same eligible cases | Participating route-hours | Directions | Expedited reviews | Promised HK cents |
| --- | ---: | ---: | ---: | ---: |
| Fixed quote, routine only | 24 | 1 | 0 | 384 |
| Fixed quote, selective review | 270 | 12 | 246 | 3,602 |
| Top-up quote, routine only | 993 | 50 | 0 | 9,059 |
| Top-up quote, selective review | 1,003 | 51 | 10 | 9,219 |

Selective review first tries routine terms. The top-up raises an insufficient offer to the smallest acceptable whole cent if the platform can fund it. In the network comparison, keeping the original roads and sampling more endpoints increased participating directions from four to 50 under the top-up with selective review. Adding the new links with those endpoints fixed brought the count to 51.

## Check the counts

From the repository root, run `python docs/supplement/hong-kong-replay/verify.py` with Python 3.11 or later. It requires only the standard library. It recomputes all four policy rows from the derived offer records, reconciles the per-direction and district totals, and checks the reported sample size. This check starts after route search and dose estimation.

| File | Unit and use |
| --- | --- |
| [Direction summary](data/directions.csv.gz) | One row per directed pair, keyed by graph-node IDs. Includes district and counts of valid, reachable, eligible and participating hours. `fixed_hours` and `top_hours` allow selective review. |
| [Eligible offers](data/eligible-offers.csv) | One row per eligible direction and HKT hour. Each payment column gives the simulated HK-cent quote for that branch, or zero. An expedited branch is used only after the routine branch fails. |
| [District totals](data/districts.csv) | All 18 pickup districts, including those with no predicted participation. |
| [Network and endpoint comparison](data/network-comparison.csv) | Crosses original versus expanded graphs with original versus expanded endpoint samples. |
| [Run summary](data/summary.json) | Graph and sampling metadata, exclusion counts, sensitivity results, policy totals and source-extract digest. The four policy entries follow the order in the table above. |

## Sources and interpretation

The archived Hong Kong Environmental Protection Department readings run from 23:00 HKT on 24 November through 22:00 on 25 November 2025. Each modelled street segment receives an estimated background and a scenario-specific road-class adjustment. Station validation describes interpolation at monitoring sites. Paired street measurements and actual rider responses would be needed to assess dose savings and willingness to participate. [EPD station network](https://data.gov.hk/en-data/dataset/hk-epd-aqmnteam-air-quality-monitoring-network-of-hong-kong) · [Home Affairs Department district boundaries](https://data.gov.hk/en-data/dataset/hk-had-json1-hong-kong-administrative-boundaries)

The graph uses the 5 December 2026 Geofabrik snapshot, from a different year than the air-quality observations. Road geometry in the atlas and OSM-derived data are © OpenStreetMap contributors, available under ODbL 1.0. [Geofabrik extract](https://download.geofabrik.de/asia/china/hong-kong/hong-kong-261205.osm.pbf) · [OpenStreetMap attribution and licence](https://www.openstreetmap.org/copyright)
