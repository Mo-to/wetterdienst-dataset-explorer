from pathlib import Path

import numpy as np
import pandas as pd
from geodistpy import geodist

def get_closest_station(path_to_stationdescription, lat, long, from_date=None, to_date=None):
    """
    Returns the closest station based on great-circle distance using geodistpy.

    :param: lat (float): Latitude of the location.
    :param: long (float): Longitude of the location.
    :param: from_date (datetime, optional): Minimum measurement start date for station
    :param: to_date (datetime, optional): Maximum measurement end date for station
    :return: str: The station id of the closest station.
    """
    # Load the station data (without header)
    stations = pd.read_fwf(
        path_to_stationdescription,
        header=None,
        skiprows=2,  # skip the dashed header
        encoding='latin1', # for german special characters
    )

    # Parse header separately because of encoding issues
    with open(path_to_stationdescription, encoding="latin1") as f:
        stations.columns = f.readline().strip().split()

    # Filter by date range if specified
    if from_date:
        from_date_int = int(from_date.strftime("%Y%m%d"))
        stations = stations[stations["von_datum"] <= from_date_int]

    if to_date:
        to_date_int = int(to_date.strftime("%Y%m%d"))
        stations = stations[stations["bis_datum"] >= to_date_int]

    # Reset index, to match index of coordinates with index of stations (could differ from filtering)
    stations = stations.reset_index(drop=True)
    station_coords = stations[["geoBreite", "geoLaenge"]].to_numpy(dtype=float)
    user_coord = np.array([(lat, long)], dtype=float)[0]

    # Calculate the distance from the user to all stations using geodistpy
    distances = [geodist(user_coord, station_coord, metric='km') for station_coord in station_coords]
    distances = np.array(distances, dtype=float)

    # Find the index of the closest station (smallest distance)
    min_index = distances.argmin() # Unknown bug leads to a wrong station report 1 next to the correct station for solar dataset with coordinates 52.532488, 8.669387

    # Return the station ID
    return stations.loc[min_index, "Stations_id"]


if __name__ == "__main__":
    # University of Bremen
    current_pos_x, current_pos_y = 53.1065412, 8.8553306

    # Example usage with radiation dataset
    example_path = Path(__file__).resolve().parent.parent / "duett" / "radiation_global" / "historical" / "fg_duett_Beschreibung_Stationen.txt"
    closest_station = get_closest_station(example_path, current_pos_x, current_pos_y)
    print(closest_station)