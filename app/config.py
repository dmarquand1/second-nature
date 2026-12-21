"""App settings. Override any of these with environment variables if needed."""
import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("INAT_QUIZ_DATA_DIR", ROOT_DIR / "data"))
DB_PATH = Path(os.environ.get("INAT_QUIZ_DB", DATA_DIR / "inat_quiz.db"))
STATIC_DIR = ROOT_DIR / "static"
WEB_DIR = ROOT_DIR / "web"            # the website version (static site)

INAT_API_BASE = "https://api.inaturalist.org/v1"
# iNaturalist asks API users to stay at or below ~1 request per second.
INAT_MIN_SECONDS_BETWEEN_REQUESTS = float(os.environ.get("INAT_RATE_LIMIT_SECONDS", "1.0"))
INAT_USER_AGENT = "inat-quiz-local/0.1 (personal species ID practice tool)"
INAT_TIMEOUT_SECONDS = 30.0

# How long cached API responses stay fresh, in seconds.
CACHE_TTL = {
    "taxa": 30 * 24 * 3600,
    "places": 30 * 24 * 3600,
    "similar_species": 14 * 24 * 3600,
    "species_counts": 7 * 24 * 3600,
    "observations": 3 * 24 * 3600,
    "default": 24 * 3600,
}

# Quiz defaults
DEFAULT_NUM_CHOICES = 4          # allowed range 4-6
MET_AGAIN_SECONDS = 180
# After a mix-up, the species you wrongly picked (if it's in the deck and already learned)
# comes back within this long, with its score unchanged (0.9.10).
PICK_BACK_SECONDS = 600
# At most this many new species met but not yet past their learning steps: then you're
# quizzed on those before meeting more (so you aren't shown 20 answers in a row).
# End of the day's study in a deck (0.11.0): "how you did today".
SUMMARY_LIST_MAX = 5             # species named in each list (new, easy, hard); the rest are "+ N more"
CONFUSED_PAIR_MIN = 2            # a pair mixed up at least this often (either way round, ever) gets a tip
SUMMARY_PAIRS_MAX = 2            # at most this many pairs on the summary
MAX_NEW_IN_PROGRESS = 3          # a species you've just met comes back for real after this
INTRO_PHOTOS = 3                 # "meet a new species": photos of it
INTRO_LOOKALIKES = 3             # ...and species it's often confused with
MIN_SPECIES_TO_STUDY = 4         # while a deck is still finding species, wait until it has this many
MAX_PHOTOS_PER_QUESTION = 4
OBSERVATIONS_PER_TAXON = 50      # size of the photo pool fetched per species
NEARBY_RADIUS_KM = 100           # "co-occurring in the region" radius
NEARBY_GRID_DEG = 1.0            # photos in the same 1-degree cell share one "nearby" lookup

# Speed
PREFETCH_PENDING_MINUTES = 10    # questions prepared ahead count as "in use" for this long
WARMUP_IMAGES_FOR_NEXT = 15      # warm-up downloads photos for this many upcoming species
WARMUP_SPECIES_AHEAD = 30        # warm-up prepares photos and look-alikes for this many upcoming species

# Offline photo cache (data/images)
IMAGE_CACHE_DIR = DATA_DIR / "images"
IMAGE_CACHE_MAX_MB = int(os.environ.get("INAT_QUIZ_IMAGE_CACHE_MB", "1500"))
IMAGE_HOSTS = (
    "inaturalist-open-data.s3.amazonaws.com",
    "static.inaturalist.org",
    "www.inaturalist.org",
)

# iNaturalist's "Alive or Dead" annotation (controlled term 17; value 19 = Dead)
ALIVE_OR_DEAD_TERM = 17
DEAD_VALUE = 19

# Which photo to show next for a species (deck setting "photo_choice"):
#   any   - favourites make no difference (default since 0.6.1: favourites are often
#           unusual individuals, such as a white sparrow, so they make poor first examples)
#   mixed - favourited photos come up more often, ordinary ones still appear
#   best  - most-favourited first, until you've seen them all
PHOTO_CHOICES = ("mixed", "best", "any")

# Where the wrong answers come from (deck setting "answer_source"):
#   anywhere    - lookalikes from anywhere on iNaturalist, plus related deck species (default)
#   mostly_deck - species in this deck first, lookalikes from outside only if it runs short
#   deck        - only species in this deck (a small deck shows fewer choices)
ANSWER_SOURCES = ("anywhere", "mostly_deck", "deck")

# How you answer (deck setting "answer_mode", 0.12.0):
#   choices - pick from multiple choice (default)
#   typed   - type the species' name (common or scientific) and pick it from the list that
#             appears. A wrong guess shows the ranks you got right (family, genus...), and you
#             get TYPED_GUESSES goes. Only the first guess counts for spaced repetition.
#   photos  - pick the photo (0.17.0): the question names a species and you pick its photo
#             from several, the others being photos of lookalikes (the same wrong answers
#             multiple choice would use). One photo each, from a real observation.
ANSWER_MODES = ("choices", "typed", "photos")
PHOTO_SPARE_LOOKALIKES = 2      # pick the photo: extra lookalikes to try if some have no usable photo
TYPED_GUESSES = 3
# The ranks shown on the ladder after a wrong typed guess, top to bottom (then the species).
LADDER_RANKS = ("kingdom", "phylum", "class", "order", "family", "genus")

# The order new species are introduced in (deck setting "new_order"):
#   random  - mixed up (default)
#   added   - the order they were added (group and place decks: most-seen first)
#   common  - most observed on iNaturalist first
#   rare    - least observed on iNaturalist first
#   hard    - relatives of the species you find hardest first
#   easy    - relatives of the species you know best first
#   grouped - one group at a time (genus by genus, family by family)
#   varied  - spread out: species unlike any you've started first
# How many species without usable photos one question may skip (and take out of the deck).
MAX_NO_PHOTO_SKIPS = 10

NEW_ORDERS = ("random", "added", "common", "rare", "hard", "easy", "grouped", "varied")

# Big lists
MAX_DECK_SPECIES = 5000

# Spaced repetition (FSRS)
DESIRED_RETENTION = float(os.environ.get("INAT_QUIZ_RETENTION", "0.9"))  # 0.7-0.97
DEFAULT_NEW_PER_DAY = 20         # new species introduced per deck per day
DAY_STARTS_AT_HOUR = 4           # like Anki: a "day" runs 4am to 4am, local time
