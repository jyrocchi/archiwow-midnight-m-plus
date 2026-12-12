import json
import zipfile
from typing import Any

from worlds import Files

from .Game import game_name, wow_game_names

if hasattr(Files, 'APPlayerContainer'):
    APPlayerContainer = Files.APPlayerContainer
else:
    # Prior to 0.6.2, all containers were player containers.
    APPlayerContainer = Files.APContainer

class APManualFile(APPlayerContainer):
    game = game_name
    patch_file_ending = ".apmanual"

    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)


    def read_contents(self, opened_zipfile: zipfile.ZipFile) -> dict[str, Any]:
        manifest = super().read_contents(opened_zipfile)
        self.loaded_game = manifest["game"]
        self.items = json.loads(opened_zipfile.read("items.json"))
        self.locations = json.loads(opened_zipfile.read("locations.json"))
        self.regions = json.loads(opened_zipfile.read("regions.json"))
        self.categories = (
            json.loads(opened_zipfile.read("categories.json"))
            if "categories.json" in opened_zipfile.namelist() else {}
        )
        return manifest

    def as_dict(self) -> dict[str, Any]:
        data = {}
        data["game"] = self.loaded_game
        data["player_name"] = self.player_name
        data["items"] = self.items
        data["locations"] = self.locations
        data["regions"] = self.regions
        data["categories"] = self.categories
        return data


def is_wow_slot_file(path: str) -> bool:
    try:
        with zipfile.ZipFile(path) as archive:
            return json.loads(archive.read("archipelago.json"))["game"] in wow_game_names
    except (OSError, KeyError, TypeError, ValueError, zipfile.BadZipFile):
        return False
