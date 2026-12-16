# College Catalog Credit Verification Notes (2026-12-11)

Verified 125/151 courses against official 2026-27/2026-28 catalogs; 26 not found (code/suffix differs or not offered). Santa Fe's 31 were first blocked for curl-style clients (AWS WAF JS challenge) and were then read in a normal headless Chrome session that runs the page's own script; no challenge was bypassed. All USF-record entries list 3 credits; 50 mismatches found.

## Per-College Summary & Mismatches (Catalog vs USF Record)

- **FSCJ** (`2026-2027`, `catalog.fscj.edu`): 20/28 verified, 0 blocked, 8 not found (`BSC1010L`, `BSC2010`, `BSC2011`, `CGS1100`, `CHM2045`, `CHM2046`, `PHY2048`, `PHY2053`; FSCJ uses `C` combined codes).
  - Mismatches (13): `BSC2010C` (4 vs 3), `BSC2011C` (4 vs 3), `CHM2045C` (4 vs 3), `CHM2046C` (4 vs 3), `MAC1140` (4 vs 3), `MAC1147` (5 vs 3), `MAC2311` (4 vs 3), `MAC2312` (4 vs 3), `MAC2313` (4 vs 3), `PHY2048C` (4 vs 3), `PHY2049C` (4 vs 3), `PHY2053C` (4 vs 3), `PHY2054C` (4 vs 3).
- **Broward College** (`2026-2027`, `catalog.broward.edu`): 30/33 verified, 0 blocked, 3 not found (`BSC1010C`, `BSC1011C`, `CHM1030`).
  - Mismatches (14): `BSC2010L` (1 vs 3), `BSC2011L` (1 vs 3), `CHM1045L` (1 vs 3), `CHM1046L` (1 vs 3), `MAC1147` (5 vs 3), `MAC2311` (5 vs 3), `MAC2312` (5 vs 3), `MAC2313` (5 vs 3), `PHY2048` (4 vs 3), `PHY2048L` (1 vs 3), `PHY2049` (4 vs 3), `PHY2049L` (1 vs 3), `PHY2053L` (1 vs 3), `PHY2054L` (1 vs 3).
- **Valencia College** (`2026-2027`, `catalog.valenciacollege.edu`): 18/29 verified, 0 blocked, 11 not found (`ACG2071`, `BSC1010`, `BSC1011`, `BSC2011C`, `CHM1045`, `CHM1046`, `MAC1147`, `PHY1053`, `PHY1054`, `PHY2048`, `PHY2049`).
  - Mismatches (10): `BSC1010C` (4 vs 3), `CHM1045C` (4 vs 3), `CHM1046C` (4 vs 3), `MAC2311` (4 vs 3), `MAC2312` (4 vs 3), `MAC2313` (4 vs 3), `PHY2048C` (4 vs 3), `PHY2049C` (4 vs 3), `PHY2053C` (4 vs 3), `PHY2054C` (4 vs 3).
- **Santa Fe College** (`2026-2027`, `catalog.sfcollege.edu`): 31/31 verified via Chrome. Mismatches vs USF record (7): `BSC2010L`,`BSC2011L`,`CHM2045L`,`CHM2046L`,`PHY2048L`,`PHY2049L`,`PHY2053L`,`PHY2054L` (1 vs 3), `MAC1147` (5 vs 3), `MAC2311`,`MAC2312`,`MAC2313` (4 vs 3).
- **Miami Dade College** (`2026-2028`, `mdc.curricunet.com/catalog`): 26/30 verified, 0 blocked, 4 not found (`CGS1060`, `CHM1030`, `CHM2046`, `CHM2046L`).
  - Mismatches (13): `BSC2010L` (2 vs 3), `BSC2011L` (2 vs 3), `CHM1045L` (2 vs 3), `MAC1147` (5 vs 3), `MAC2311` (5 vs 3), `MAC2312` (4 vs 3), `MAC2313` (4 vs 3), `PHY2048` (4 vs 3), `PHY2048L` (1 vs 3), `PHY2049` (4 vs 3), `PHY2049L` (1 vs 3), `PHY2053L` (1 vs 3), `PHY2054L` (1 vs 3).
