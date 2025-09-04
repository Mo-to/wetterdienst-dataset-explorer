import logging
from pathlib import Path
from datetime import timezone, timedelta, datetime
import pandas as pd
import parser.stationdescription_parser

BASE_DIR = Path(__file__).resolve().parent.parent
STATION_DESCRIPTION_FILE_PATH = BASE_DIR / "solar" / "ST_Stundenwerte_Beschreibung_Stationen.txt"
STATION_RAW_FILE_PATH = lambda station_id: f"{BASE_DIR}\\solar\\stundenwerte_ST_{station_id}_row\\"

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

    # 2. Drop the eor column (if it really contains only "eor")
    if len(data["eor"].unique()) == 1:
        print("eor column contains only 'eor'. Dropping column.")
        data = data.drop(columns=["eor"])

    # 3. Timestamp parsing and "correction"
    # Convert date column with format 1981010100:09 (for 1981-01-01 00:09) to datetime
    data["MESS_DATUM_WOZ"] = pd.to_datetime(data["MESS_DATUM_WOZ"], format="%Y%m%d%H:%M")

    # Localize the datetime
    # IMPORTANT: The DWD data is in WOZ (aka wahrer Ortszeit) during summer months, which is UTC+2.
    mesz = timezone(timedelta(hours=2))
    data["MESS_DATUM_WOZ"] = data["MESS_DATUM_WOZ"].dt.tz_localize(mesz)
    logging.warning("The DWD data is in WOZ (wahrer Ortszeit). The conversion to UTC+2 is static and dont take 'Daylight Saving Time' into account. Make sure this is what you want!")

    # Correct the time (e.g. 13:00 -> start: 11:50, end: 12:50)
    data["MESS_START"] = data["MESS_DATUM_WOZ"] - pd.Timedelta(minutes=70)
    data["MESS_ENDE"] = data["MESS_DATUM_WOZ"] - pd.Timedelta(minutes=10)

    # data["QN_592"] is a quality flag.
    # QN = 1 : nur formale Prüfung;
    # QN = 2 : nach individuellen Kriterien geprüft;
    # QN = 3 : automatische Prüfung und Korrektur;
    # QN = 5 : historische, subjektive Verfahren;
    # QN = 7 : geprüft, gepflegt, nicht korrigiert;
    # QN = 8 : Qualitätsicherung ausserhalb ROUTINE;
    # QN = 9 : nicht alle Parameter korrigiert;
    # QN = 10 : Qualitätsprüfung und Korrektur beendet.

    data.to_feather("solar_parsed.feather")

    return data


if __name__ == "__main__":
    # Example usage without update_datasets.py
    data = pd.read_feather("../solar_all.feather")
    parsed_data = parse(data)
    data.to_csv("../solar_parsed.csv")