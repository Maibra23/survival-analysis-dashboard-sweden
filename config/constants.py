"""Project-wide constants for the survival analysis dashboard."""

DOMAINS = ["romantisk", "arbetsplats", "vanskap"]

RELATIONSHIP_TYPES = [
    "romantisk_aktenskap",
    "romantisk_samboskap",
    "arbetsplats",
    "vanskap",
]

DOMAIN_LABELS = {
    "romantisk": "Romantiska relationer",
    "arbetsplats": "Arbetsplatsrelationer",
    "vanskap": "Vanskaprelationer",
}

RELATIONSHIP_TYPE_LABELS = {
    "romantisk_aktenskap": "Aktenskap",
    "romantisk_samboskap": "Samboskap",
    "arbetsplats": "Anstallning",
    "vanskap": "Vanskap",
}

EDUCATION_LEVELS = ["grundskola", "gymnasium", "hogskola_kort", "hogskola_lang"]

REGION_TYPES = ["storstadsomrade", "storre_stad", "ovriga"]
