import logging
import os
import urllib.request
import zipfile
from typing import Optional
import requests
from bs4 import BeautifulSoup
import urllib.parse

def url_to_sys_path(base_url: str, url: str) -> os.path:
    """
    Translates an url to a local file system path relative to a given base url.
    The root directory is derived from the base_url and will be located in the current working directory.

    :param base_url: the root url, e.g.: [...]/climate/hourly/duett/
    :param url: the url to convert, e.g.: [...]/climate/hourly/duett/radiation_global/recent/
    :return: ./duett/radiation_global/recent/
    """
    root_dir = base_url.split("/")[-2]  # TODO [OPTIONAL]: Add param to set a custom name for root dir
    path = url.replace(base_url, "")
    path = path.replace("/", os.sep)
    path = os.path.join(root_dir, path)
    return path


def download_file(url, file_path, unzip=True, remove_existing=True) -> Optional[os.path]:
    """
    Download a file from a given url to the given path. If the file already exists, it will be skipped or replaced depending on the remove_existing parameter.
    If the file is a zip file and unzip is True, it will be unzipped and the source file will be removed.

    :param url: The url of the file to download e.g. https://opendata.dwd.de/climate_environment/CDC/derived_germany/climate/hourly/duett/radiation_global/recent/produkt_fg_duett_20240401_20240430_01859.txt
    :param file_path: The path, where the file should be saved
    :param unzip: If True, the file will be unzipped if it is a zip file source file will be removed
    :param remove_existing: If True, existing files will be replaced
    """
    if os.path.exists(file_path):
        if remove_existing:
            logging.info(f"File already exists: {file_path}")
            logging.info(f"Removing existing file: {file_path}")
            os.remove(file_path)
        else:
            logging.info(f"File already exists, skipping: {file_path}")
            return None

    logging.info(f"Downloading file: {url}")
    urllib.request.urlretrieve(url, file_path)
    logging.info(f"File saved as {file_path}")

    if unzip and file_path.lower().endswith('.zip'):
        logging.info(f"Unzipping file: {file_path}")
        with zipfile.ZipFile(file_path, 'r') as zip_ref:
            zip_ref.extractall(file_path[:-4])
        logging.info(f"Removing source file: {file_path}")
        os.remove(file_path)

    return file_path


def download_webdir(url: str, base_url: Optional[str] = None) -> None:
    """
    Download all files from the given url recursively (in pre-order).
    Due to the recursive nature of this function, both url and url must be set to the same value in the first call.
    The base_url will be passed down recursively to ensure the correct absolute file path translation, while url will change
    in each recursion step (see examples in parameter descriptions).

    :param url: the url to download from e.g. "https://opendata.dwd.de/climate_environment/CDC/derived_germany/climate/hourly/duett/", (**same as base_url in first call**)
    :param base_url: the root url, e.g.: "https://opendata.dwd.de/climate_environment/CDC/derived_germany/climate/hourly/duett/" (will be [...]/duett/dataset1/ for example in first recursion step)
    :return: None
    """
    curr_dir = url_to_sys_path(base_url, url)
    if not os.path.exists(curr_dir):
        os.makedirs(curr_dir)

    response = requests.get(url)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    # Search all <a>-Tags
    for a in soup.find_all("a"):
        href = a.get("href")
        if not href: # random html object without deep link
            continue
        if href in ("../", "/"): # parent dir or root dir link
            continue
        if href.endswith("/"): # is directory
            # Download recursively
            download_webdir(url + href, base_url)
        else: # is file
            # download file
            file_path = url_to_sys_path(base_url, url + href)
            download_file(url + href, file_path)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    base_url = "https://opendata.dwd.de/climate_environment/CDC/derived_germany/climate/hourly/"
    url = "https://opendata.dwd.de/climate_environment/CDC/derived_germany/climate/hourly/duett/"
    download_webdir(url, base_url)