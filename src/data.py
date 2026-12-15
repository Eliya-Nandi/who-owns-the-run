from pathlib import Path
from urllib.request import urlretrieve
from kloppy import skillcorner


def load_match():
    folder = Path("data")
    folder.mkdir(exist_ok=True)
    links = {
        "meta_data": ("raw.githubusercontent.com", "match.json"),
        "raw_data": (
            "media.githubusercontent.com/media",
            "tracking_extrapolated.jsonl",
        ),
    }
    paths = {}
    for key, (host, suffix) in links.items():
        path = folder / ("1925299_" + suffix)
        if not path.exists():
            url = f"https://{host}/SkillCorner/opendata/master/data/matches/1925299/{path.name}"
            temp = path.with_suffix(".part")
            urlretrieve(url, temp)
            temp.replace(path)
        paths[key] = str(path)
    return skillcorner.load(**paths, coordinates="skillcorner")
