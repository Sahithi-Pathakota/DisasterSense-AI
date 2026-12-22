# Historical cyclone data for DisasterAI

## Selected source

- **Dataset:** NOAA NCEI International Best Track Archive for Climate Stewardship (IBTrACS), version 04r01, North Indian basin subset (`NI`).
- **Official source:** <https://www.ncei.noaa.gov/products/international-best-track-archive>
- **CSV subset:** <https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r01/access/csv/ibtracs.NI.list.v04r01.csv>
- **DOI:** <https://doi.org/10.25921/82ty-9e16>
- **Retrieved:** 2026-10-27 (update this date when refreshing the local copy).

IBTrACS combines historical and recent tropical cyclone best-track records from meteorological agencies, including WMO regional centers. The `NI` subset covers storms with track points in the North Indian basin, including the Bay of Bengal and Arabian Sea. NOAA says this release is normally updated three times a week.

## What the data is for

The CSV records storm observations and analyzed best-track positions/intensity over time. Use it to explore historical tracks, compare past storms, and build/review charts. It is **not** a live forecast, a disaster-impact label set, or proof that a future cyclone will follow a past track. Arnab's current forecast in the app comes from the current IMD advisory, not from IBTrACS.

IBTrACS merges agency sources and has known data limitations; cite the dataset version and subset in project reports and read NOAA's technical documentation before drawing conclusions. Prefer this primary archive over an unattributed Kaggle/Hugging Face mirror. A mirror is acceptable only after its version, upstream source, license, and file contents are verified against the original provider.

## Project use and attribution

For the academic report, cite: Gahtan et al. (2024), *International Best Track Archive for Climate Stewardship (IBTrACS) Project, Version 4r01*, NOAA NCEI, North Indian (`NI`) subset, DOI 10.25921/82ty-9e16, accessed 2026-10-27. Also see NOAA's dataset page for the recommended formal citations and caveats.

The project does not train or claim a cyclone-track prediction model from this data. The initial prototype uses IBTrACS for historical context and the India Meteorological Department (IMD) for current advisories.
