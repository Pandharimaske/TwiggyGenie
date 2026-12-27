"""Values shared across the app."""

ALLERGENS = {"dairy", "gluten", "soy", "peanut", "tree_nut", "egg", "shellfish"}

# Ambiguous words expand to every match: over-excluding is the safe direction.
ALLERGEN_ALIASES = {
    "milk": ["dairy"],
    "lactose": ["dairy"],
    "wheat": ["gluten"],
    "soya": ["soy"],
    "peanuts": ["peanut"],
    "groundnut": ["peanut"],
    "nut": ["peanut", "tree_nut"],
    "nuts": ["peanut", "tree_nut"],
    "tree_nuts": ["tree_nut"],
    "eggs": ["egg"],
    "prawn": ["shellfish"],
    "seafood": ["shellfish"],
}

# Default delivery point (lat, lng) for users who give no coordinates.
CITY_CENTRES = {
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567),
}


def normalise_allergens(values: list[str], keep_unknown: bool = False) -> list[str]:
    result: set[str] = set()
    for value in values:
        key = value.strip().lower().replace("-", "_").replace(" ", "_")
        matches = [key] if key in ALLERGENS else ALLERGEN_ALIASES.get(key)
        if not matches and keep_unknown:
            matches = [key]  # stored as given; no dataset dish lists it
        if not matches:
            raise ValueError(f"Unknown allergen '{value}'. Supported: {sorted(ALLERGENS)}")
        result.update(matches)
    return sorted(result)
