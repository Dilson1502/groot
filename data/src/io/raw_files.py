"""Name the raw files, for their sources and their readers."""

from src.config import settings

EVA_OLD = "eva_2007_2018.json"
EVA_NEW = "eva_since_2019.json"
MUNICIPALITIES = "municipalities.json"
HARVEST_CALENDAR = "harvest_calendar.json"
SUITABILITY = {
    settings.COFFEE: "suitability_coffee.json",
    settings.COCOA: "suitability_cocoa.json",
}
SOILS = "soils.json"
CREDIT = "credit.json"
FEDERATION = "coffee_federation.xlsx"
WORLD_PRICES = "world_bank_prices.xlsx"
ONI = "oni.txt"
OUTLINE = "outline.json"
ELEVATION_DIR = "elevation"
POWER_DIR = "nasa_power"
CHIRPS_DIR = "chirps"

# Use this row of the harvest calendar for departments without their own.
NATIONAL_CALENDAR = "national"
# Request these variables from NASA POWER, in the order the readers use.
POWER_VARIABLES = (
    "PRECTOTCORR",
    "T2M",
    "T2M_MAX",
    "T2M_MIN",
    "RH2M",
    "ALLSKY_SFC_SW_DWN",
    "GWETROOT",
)

DOWNLOAD_LOG = "download_log.json"
UNAVAILABLE_SOURCES = "unavailable_sources.json"
STALE_FILES = "stale_files.json"
