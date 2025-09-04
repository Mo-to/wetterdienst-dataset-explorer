import logging
import os
import json
import glob
import shutil
import pandas as pd
from importlib import import_module
from webdir_api import download_webdir

def run_parser(parser_path: str, data: pd.DataFrame) -> pd.DataFrame:
    """
    Dynamically import and run a parser if specified, passing the data.

    :param parser_path: Full path to the parser function (e.g., 'radiation_parser.parse')
    :param data: DataFrame to be processed by the parser
    :return: DataFrame after parsing
    """
    if not parser_path:
        return data
    module_name, func_name = parser_path.rsplit('.', 1)
    module = import_module(module_name)
    return getattr(module, func_name)(data)


def process_dataset(name: str, cfg: dict) -> pd.DataFrame:
    """
    Process a dataset based on its config. Saves a dataframe only if csv or feather output is specified.
    If a parser is specified, the parser result is returned, otherwise the raw concatenated data is returned.

    :param name: Name of the config e.g., 'radiation'
    :param cfg: Configuration dictionary for the dataset
    :return: Processed DataFrame (parser result, if specified, else raw concatenated data)
    """
    print(f"Processing dataset: {name}")

    # Download files
    download_webdir(cfg["url"], cfg["url"])

    # Concatenate
    raw_files = glob.glob(cfg["raw_path_pattern"])
    data = pd.concat([pd.read_csv(file, sep=cfg["separator"]) for file in raw_files])
    if cfg.get("output_csv", None) is not None:
        data.to_csv(cfg["output_csv"])
    if cfg.get("output_feather", None) is not None:
        data.to_feather(cfg["output_feather"])

    # Run parser if specified
    if cfg.get("parser", None) is not None:
        data = run_parser(cfg.get("parser"), data)

    # Cleanup
    if not cfg.get("keep_source", True):
        root_folder = cfg["raw_path_pattern"].split('/')[0]
        if os.path.exists(root_folder):
            shutil.rmtree(root_folder)

    return data

def update_all_datasets(config_file="datasets.json") -> dict:
    """Load datasets config and process each one."""
    with open(config_file, "r") as f:
        datasets = json.load(f)

    all_data = {}
    for name, cfg in datasets.items():
        all_data[name] = process_dataset(name, cfg)
    return all_data

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,  # INFO und höher anzeigen
        format="%(asctime)s [%(levelname)s] %(message)s"
    )
    update_all_datasets("dataset_conf.json")