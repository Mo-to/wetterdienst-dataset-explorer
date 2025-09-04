from datetime import timezone, timedelta
from pathlib import Path
import pandas as pd
import parser.stationdescription_parser

BASE_DIR = Path(__file__).resolve().parent.parent
STATION_DESCRIPTION_FILE_PATH = BASE_DIR / "duett" / "radiation_global" / "historical" / "fg_duett_Beschreibung_Stationen.txt"
STATION_RAW_FILE_PATH = lambda station_id: f"{BASE_DIR}\\duett\\radiation_global\\recent\\stundenwerte_duett_FG_{station_id}_akt\\"

current_pos_x, current_pos_y = 53.1065412, 8.8553306  # University of Bremen

def parse(data):
    """
    Parse the data for further processing.

    Steps:
    1. Filter by location
    2. Drop the eor column (if it really contains only "eor")
    3. Timestamp parsing to localized datetime with "correction" from meteorological convention to usual convention (see below)

    Timestamps:
    The raw data radiation data is collected based on a meteorological time index.
    The concept slighty differs from the usual conecpts of "start" or "stop".
    Datapoints with a given timestamp 2024040113 (2024-04-01 13:00) represent the sum of the values from 2024-04-01 11:50 to 2024-04-01 12:50.
    (see https://www.dwd.de/DE/leistungen/klimadatendeutschland/beschreibung_stundenwerte.html)

    :param: data: pd.DataFrame (passed by update_datasets.py)
    :return: pd.DataFrame
    """

    # 1. Filter by location
    closest_station = parser.stationdescription_parser.get_closest_station(STATION_DESCRIPTION_FILE_PATH, current_pos_x, current_pos_y)
    print(f"Filtering data for closest station: {closest_station}")
    data = data[data["STATIONS_ID"] == closest_station]

    # 2. Check if any value in column eor is not "eor"
    if len(data["eor"].unique()) == 1:
        print("eor column contains only 'eor'. Dropping column.")
        data = data.drop(columns=["eor"])

    # 3. Timestamp parsing and "correction"
    # Convert date column with format 2024040115 (for 2024-04-01 15:00) to datetime
    data["MESS_DATUM"] = pd.to_datetime(data["MESS_DATUM"], format="%Y%m%d%H")
    # Localize the datetime (MEZ = UTC+1, MEST = UTC+2)
    mez = timezone(timedelta(hours=1))
    data["MESS_DATUM"] = data["MESS_DATUM"].dt.tz_localize(mez)
    # Correct the time (e.g. 13:00 -> start: 11:50, end: 12:50)
    data["MESS_START"] = data["MESS_DATUM"] - pd.Timedelta(minutes=70)
    data["MESS_ENDE"] = data["MESS_DATUM"] - pd.Timedelta(minutes=10)

    # data["QN_952"] is a quality flag.
    # QN = 500 : DUETT data without station and satellite data
    # QN = 501 : DUETT data based on satellite data only
    # QN = 502 : DUETT data based on station data only
    # QN = 503 : DUETT data based on station and satellite data

    data.to_feather("radiation_parsed.feather")
    return data


if __name__ == "__main__":
    # Example usage without update_datasets.py
    data = pd.read_feather("../radiation_all.feather")
    parsed_data = parse(data)
    data.to_csv("../radiation_parsed.csv")