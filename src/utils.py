import re
from typing import Any

NO_MAX_UNITS = 25000

STATS_NAMES = {
    "scaleAS": "Attack Speed",
    "scaleAD": "Attack Damage",
    "scaleAP": "Ability Power",
    "scaleArmor": "Armor",
    "scaleMR": "Magic Resist",
    "scaleHealth": "Health",
    "scaleMana": "Mana",
    "scaleCrit": "Critical Strike Chance",
    "scaleDA": "Durability",
    "scaleCritMult": "Critical Strike Damage",
    "scaleLifesteal": "Omnivamp",
}

_PLACEHOLDER_RE = re.compile(r"@([^@]+)@")
_EXPR_RE = re.compile(r"^\s*(\w+)\s*(?:([*/])\s*([\d.]+))?\s*$")
_ICON_RE = re.compile(r"%i:(\w+)%")


def _fnv1a(name: str) -> str:
    h = 0x811C9DC5
    for b in name.lower().encode("utf-8"):
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return f"{{{h:08x}}}"


def _extract_value(name: str, effect: dict[str, Any]) -> float | None:
    if name == "MinUnits":
        return effect.get("minUnits")

    if name == "MaxUnits":
        return effect.get("maxUnits")

    variables = effect.get("variables", {})
    if name in variables:
        return variables[name]

    variables_lowcase = {key.lower(): value for key,
                         value in variables.items()}
    if name.lower() in variables_lowcase:
        return variables_lowcase[name.lower()]

    return variables.get(_fnv1a(name))


def _resolve(text: str, effect: dict[str, Any]) -> str:
    def replace_placeholders(match: re.Match) -> str:
        expr = _EXPR_RE.match(match.group(1))
        if not expr:
            return match.group(0)
        name, op, operand = expr.groups()
        value = _extract_value(name, effect)
        if value is None:
            return match.group(0) 
        if op == "*":
            value = value * float(operand)
        elif op == "/":
            value = value / float(operand)
        out = f"{round(value, 2):g}"
        return out

    return _PLACEHOLDER_RE.sub(replace_placeholders, text)


def _render(text: str, effect: dict[str, Any]) -> str:
    text = _resolve(text, effect)
    text = re.sub(r"(%i:\w+%)(?=%i:\w+%)", r"\1 and ", text)
    text = _ICON_RE.sub(lambda m: STATS_NAMES.get(m.group(1), ""), text)
    text = text.replace("<br>", "\n")
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def parse_trait(trait: dict[str, Any]) -> list[dict[str, Any]]:
    description_raw = trait.get("desc") or ""
    effects = trait.get("effects", [])
    if not effects:
        effects = [{'maxUnits': 25000, 'minUnits': 1, 'style': 4, 'variables': {}}]

    rows_raw = re.findall(r"<row>(.*?)</row>", description_raw, flags=re.S)
    intro_raw = description_raw.split("<row>", 1)[0]
    per_tier = len(rows_raw) == len(effects) and len(rows_raw) > 0

    out = []
    for i, effect in enumerate(effects):
        max_units = effect.get("maxUnits")
        if max_units is not None and max_units >= NO_MAX_UNITS:
            max_units = None

        if per_tier:
            description = _render(intro_raw, effect)
            tier_description = _render(rows_raw[i], effect)
        else:
            description = _render(description_raw, effect)
            tier_description = None

        out.append(
            {
                "api_name": trait.get("apiName"),
                "name": trait.get("name"),
                "tier": i + 1,
                "min_units": effect.get("minUnits"),
                "max_units": max_units,
                "style": effect.get("style"),
                "description": description,
                "tier_description": tier_description,
            }
        )
    return out
