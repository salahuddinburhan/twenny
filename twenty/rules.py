import re
import secrets

from twenty.settings import clean_text

MAX_QUESTIONS = 20
HINT_AFTER = 10
MAX_LINE = 200

SECRETS = [
    # ---------- Living things ----------
    {
        "id": "elephant",
        "name": "elephant",
        "aliases": ["elephants"],
        "category": "animal",
        "facts": [
            "It is an animal",
            "it is very big",
            "it has trunk",
            "it has four legs",
            "it is grey",
            "it lives on land",
            "it eats plants",
            "it lives in Africa or Asia",
            "it has big ears",
        ],
    },
    {
        "id": "cat",
        "name": "cat",
        "aliases": ["cats", "kitten", "kitty"],
        "category": "animal",
        "facts": [
            "It is an animal",
            "it is a common pet",
            "it has four legs",
            "it has fur",
            "it has whiskers",
            "it says meow",
            "it eats meat or fish",
            "it lives on land",
            "it is smaller than a dog usually",
        ],
    },
    {
        "id": "dog",
        "name": "dog",
        "aliases": ["dogs", "puppy"],
        "category": "animal",
        "facts": [
            "It is an animal",
            "it is a common pet",
            "it has four legs",
            "it has fur",
            "it barks",
            "it wags its tail",
            "it lives on land",
            "it can guard a house",
            "it is loyal to people",
        ],
    },
    {
        "id": "fish",
        "name": "fish",
        "aliases": ["fishes"],
        "category": "animal",
        "facts": [
            "It is an animal",
            "it lives in water",
            "it has fins",
            "it has scales",
            "it breathes with gills",
            "it has no legs",
            "it can swim",
            "it lays eggs",
            "people can eat it",
        ],
    },
    {
        "id": "eagle",
        "name": "eagle",
        "aliases": ["eagles"],
        "category": "animal",
        "facts": [
            "It is an animal",
            "it is a bird",
            "it can fly",
            "it has feathers",
            "it has two legs",
            "it has a sharp hooked beak",
            "it eats meat",
            "it has strong claws",
            "it has very good eyesight",
        ],
    },
    {
        "id": "snake",
        "name": "snake",
        "aliases": ["snakes"],
        "category": "animal",
        "facts": [
            "It is an animal",
            "it is a reptile",
            "it has no legs",
            "it is long and thin",
            "it has scales",
            "it slithers",
            "some kinds are venomous",
            "it eats meat",
            "it sheds its skin",
        ],
    },
    {
        "id": "butterfly",
        "name": "butterfly",
        "aliases": ["butterflies"],
        "category": "animal",
        "facts": [
            "It is an animal",
            "it is an insect",
            "it can fly",
            "it has six legs",
            "it has colourful wings",
            "it is small",
            "it drinks nectar from flowers",
            "it starts life as a caterpillar",
            "it has antennae",
        ],
    },
    {
        "id": "tree",
        "name": "tree",
        "aliases": ["trees"],
        "category": "plant",
        "facts": [
            "It is a plant",
            "it is alive",
            "it is tall",
            "it has a trunk made of wood",
            "it has leaves",
            "it has roots",
            "it cannot move",
            "it makes oxygen",
            "it can give fruit or shade",
        ],
    },
    {
        "id": "rose",
        "name": "rose",
        "aliases": ["roses"],
        "category": "plant",
        "facts": [
            "It is a plant",
            "it is a flower",
            "it is alive",
            "it has thorns",
            "it smells nice",
            "it is often red",
            "it is given on Valentine's Day",
            "it grows in gardens",
            "it has petals",
        ],
    },
    {
        "id": "banana",
        "name": "banana",
        "aliases": ["bananas"],
        "category": "food",
        "facts": [
            "It is a food",
            "it is a fruit",
            "it grows on a plant",
            "it is yellow when ripe",
            "it is long and curved",
            "you peel it before eating",
            "it is sweet",
            "monkeys like it",
            "it grows in hot countries",
        ],
    },
    # ---------- Things (non-living) ----------
    {
        "id": "car",
        "name": "car",
        "aliases": ["cars", "automobile"],
        "category": "vehicle",
        "facts": [
            "It is not alive",
            "it is a vehicle",
            "it has four wheels",
            "it has an engine",
            "it moves on roads",
            "it carries people",
            "it needs fuel or electricity",
            "it has a steering wheel",
            "it is made of metal",
        ],
    },
    {
        "id": "aeroplane",
        "name": "aeroplane",
        "aliases": ["airplane", "plane", "aircraft"],
        "category": "vehicle",
        "facts": [
            "It is not alive",
            "it is a vehicle",
            "it can fly",
            "it has wings",
            "it has engines",
            "it carries many passengers",
            "it takes off from an airport",
            "it is very big",
            "it needs a pilot",
        ],
    },
    {
        "id": "bicycle",
        "name": "bicycle",
        "aliases": ["bike", "bicycles", "cycle"],
        "category": "vehicle",
        "facts": [
            "It is not alive",
            "it is a vehicle",
            "it has two wheels",
            "it has pedals",
            "it has no engine",
            "you ride it",
            "it has handlebars",
            "it has a chain",
            "it is good exercise",
        ],
    },
    {
        "id": "smartphone",
        "name": "smartphone",
        "aliases": ["phone", "mobile phone", "handphone", "cellphone"],
        "category": "electronic",
        "facts": [
            "It is not alive",
            "it is electronic",
            "it fits in your pocket",
            "it has a touch screen",
            "it can make calls",
            "it needs to be charged",
            "it has a camera",
            "it connects to the internet",
            "it has apps",
        ],
    },
    {
        "id": "laptop",
        "name": "laptop",
        "aliases": ["laptops", "notebook computer"],
        "category": "electronic",
        "facts": [
            "It is not alive",
            "it is electronic",
            "it is a computer",
            "it has a keyboard",
            "it has a screen",
            "it can fold closed",
            "it runs on a battery",
            "you can carry it",
            "it is used for work or study",
        ],
    },
    {
        "id": "television",
        "name": "television",
        "aliases": ["tv", "telly"],
        "category": "electronic",
        "facts": [
            "It is not alive",
            "it is electronic",
            "it has a big screen",
            "it shows programmes and movies",
            "it is usually in the living room",
            "it uses a remote control",
            "it needs electricity",
            "it does not move",
            "it has speakers",
        ],
    },
    {
        "id": "umbrella",
        "name": "umbrella",
        "aliases": ["umbrellas", "brolly"],
        "category": "object",
        "facts": [
            "It is not alive",
            "it is an everyday object",
            "it keeps you dry in the rain",
            "it can open and close",
            "you hold it by a handle",
            "it is made of cloth and metal",
            "it can block the sun",
            "it is not electronic",
            "you carry it with you",
        ],
    },
    {
        "id": "chair",
        "name": "chair",
        "aliases": ["chairs", "seat"],
        "category": "furniture",
        "facts": [
            "It is not alive",
            "it is furniture",
            "you sit on it",
            "it usually has four legs",
            "it has a backrest",
            "it can be made of wood, metal or plastic",
            "it is found in homes and offices",
            "it is not electronic",
            "it is often next to a table",
        ],
    },
    {
        "id": "book",
        "name": "book",
        "aliases": ["books"],
        "category": "object",
        "facts": [
            "It is not alive",
            "it is an everyday object",
            "it has many pages",
            "it is made of paper",
            "you read it",
            "it has a cover",
            "it can be found in a library",
            "it has words in it",
            "it has an author",
        ],
    },
    {
        "id": "clock",
        "name": "clock",
        "aliases": ["clocks", "watch"],
        "category": "object",
        "facts": [
            "It is not alive",
            "it is an everyday object",
            "it tells the time",
            "it has numbers",
            "it can have hands that move",
            "it often hangs on a wall",
            "it ticks",
            "it can have an alarm",
            "it uses a battery or electricity",
        ],
    },
]

BY_ID = {item["id"]: item for item in SECRETS}


class BadMove(Exception):
    pass


def pick_secret():
    return secrets.choice(SECRETS)["id"]


def clean_line(text: str):
    text = clean_text(text)
    if not 2 <= len(text) <= MAX_LINE:
        raise BadMove(f"Type between 2 and {MAX_LINE} characters.")
    return text


def normal(text: str):
    text = " ".join(re.findall(r"[a-z]+", text.lower()))
    return re.sub(r"^(a|an|the) ", "", text)


def is_correct(secret_id: str, guess: str):
    secret = BY_ID[secret_id]
    return normal(guess) in {
        normal(name) for name in [secret["name"], *secret["aliases"]]
    }


def mentions_secret(secret_id: str, text: str) -> bool:
    secret = BY_ID[secret_id]
    lowered = text.lower()
    return any(
        re.search(rf"\b{re.escape(name.lower())}\b", lowered)
        for name in [secret["name"], *secret["aliases"]]
    )


def fallback_hint(secret_id: str):
    return BY_ID[secret_id]["facts"][3].capitalize() + "."
