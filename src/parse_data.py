import json
import requests
import sqlite3
from pathlib import Path
from utils import parse_trait

URL = "https://raw.communitydragon.org/latest/cdragon/tft/en_gb.json"

data = requests.get(URL, timeout=60).json()

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "database" / "TFT.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


con = sqlite3.connect(DB_PATH)
cur = con.cursor()

patch = "18.7"

script = """
CREATE TABLE IF NOT EXISTS champions(
    api_name TEXT NOT NULL,
    set_number INTEGER NOT NULL,
    name TEXT,
    cost INTEGER,
    traits TEXT,
    PRIMARY KEY (set_number, name) 
);
CREATE TABLE IF NOT EXISTS traits(
    api_name TEXT NOT NULL,
    set_number INTEGER NOT NULL,
    name TEXT,
    description  TEXT,
    PRIMARY KEY (set_number, name) 
);
CREATE TABLE IF NOT EXISTS champion_traits (
    set_number     INTEGER NOT NULL,
    champion_name  TEXT NOT NULL,
    trait_name     TEXT NOT NULL,
    PRIMARY KEY (set_number, champion_name, trait_name),
    FOREIGN KEY (set_number, champion_name) REFERENCES champions(set_number, name),
    FOREIGN KEY (set_number, trait_name)        REFERENCES traits(set_number, name)
);
"""
cur.executescript(script)

for set_number, set_data in data["sets"].items():
    set_number = int(set_number)

    for t in set_data.get('traits', []):
        parsed_trait = parse_trait(trait=t)
        description = [parsed_trait[0].get("description") or ""]
        for tier in parsed_trait:
            description.append(tier.get("tier_description") or "")
        cur.execute(
            "INSERT OR REPLACE INTO traits VALUES(?, ?, ?, ?)", (t.get("apiName"), int(set_number), t.get("name"),  json.dumps(description))
        )

    for ch in set_data.get('champions'):
        if ch.get("traits"):
            cur.execute(
                "INSERT OR REPLACE INTO champions VALUES (?, ?, ?, ?, ?)", (ch.get("apiName"), int(set_number), ch.get("name"), int(ch.get("cost")), json.dumps(ch.get("traits"))) 
            )

con.commit()
con.close()





