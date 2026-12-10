from atexit import register
from contextlib import ExitStack
from functools import cache
from importlib.resources import as_file, files

from .Data import game_table

game_name = game_table["game"]
wow_game_names = {game_name, "Manual_WoWMidnight_Riceware"}
client_name = "JyroPielago MidnightS2"
import_run_label = "Import Run from Clipboard"
filler_item_name = game_table["filler_item_name"] if "filler_item_name" in game_table else "Filler"
starting_items = game_table["starting_items"] if "starting_items" in game_table else None

if "starting_index" in game_table:
    try:
        starting_index = int(game_table["starting_index"])
    except ValueError:
        raise Exception("The value of data/game.json:'starting_index' should be an int")
else:
    starting_index = 1


_icon_resources = ExitStack()
register(_icon_resources.close)


@cache
def client_icon_path() -> str:
    icon = files(__package__).joinpath("assets", "jyrodoro.png")
    return str(_icon_resources.enter_context(as_file(icon)))
