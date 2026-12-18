"""The "Tell them apart" pages (web/compare/): one page per pair of species people often mix up.

Every statement here comes from one of the sources listed with it, which were read when the
page was written (December 2026). Keep it that way: before adding or changing a line, check it
against a source and add the source to the pair's list. If no source you can read says it,
leave it out. Build the pages with:  python -m tools.build_compare

Each pair:
  slug, title_a/title_b  names in the page title (a is the first species)
  region                 where the page applies, shown under the title
  intro, quick           a sentence about the pair, and the one thing to check first
  rows                   (feature, about a, about b, source keys)
  notes                  "Watch out for" paragraphs: (text, source keys)
  deck                   (deck name, iNaturalist taxon ids): "Practise this pair" adds it
  sources                key -> (name, address)
Photos come from iNaturalist under an open licence, credited on the page.
"""

SPECIES = {
    # name, scientific name, iNaturalist taxon id, photo (medium size), credit, licence, observation id
    "crow": ("Carrion Crow", "Corvus corone", 204496,
             "https://inaturalist-open-data.s3.amazonaws.com/photos/503311929/medium.jpg",
             "(c) Emily Stump, some rights reserved (CC BY-NC)", "cc-by-nc", 280245545),
    "rook": ("Rook", "Corvus frugilegus", 8029,
             "https://inaturalist-open-data.s3.amazonaws.com/photos/494478142/medium.jpeg",
             "(c) Orrin Spiess, some rights reserved (CC BY-NC)", "cc-by-nc", 275159436),
    "frog": ("Common Frog", "Rana temporaria", 25591,
             "https://inaturalist-open-data.s3.amazonaws.com/photos/153662599/medium.jpg",
             "(c) Lera Miles, some rights reserved (CC BY)", "cc-by", 92773375),
    "toad": ("Common Toad", "Bufo bufo", 326296,
             "https://inaturalist-open-data.s3.amazonaws.com/photos/42142219/medium.jpg",
             "(c) John Witton, some rights reserved (CC BY)", "cc-by", 27108455),
    "smallwhite": ("Small White", "Pieris rapae", 55626,
                   "https://inaturalist-open-data.s3.amazonaws.com/photos/555842878/medium.jpg",
                   "(c) Will Taylor, some rights reserved (CC BY)", "cc-by", 308115954),
    "gvwhite": ("Green-veined White", "Pieris napi", 54087,
                "https://inaturalist-open-data.s3.amazonaws.com/photos/566295532/medium.jpg",
                "(c) Jarro Nevsbaru, some rights reserved (CC BY)", "cc-by", 313576985),
    "songthrush": ("Song Thrush", "Turdus philomelos", 12748,
                   "https://inaturalist-open-data.s3.amazonaws.com/photos/64999193/medium.jpg",
                   "(c) Frank Sengpiel, some rights reserved (CC BY)", "cc-by", 40991915),
    "mistlethrush": ("Mistle Thrush", "Turdus viscivorus", 12735,
                     "https://inaturalist-open-data.s3.amazonaws.com/photos/256398718/medium.jpg",
                     "(c) Frank Sengpiel, some rights reserved (CC BY)", "cc-by", 148847123),
    "stoat": ("Stoat", "Mustela erminea", 41808,
              "https://inaturalist-open-data.s3.amazonaws.com/photos/541812264/medium.jpg",
              "(c) James Rawson, some rights reserved (CC BY-NC)", "cc-by-nc", 300699558),
    "weasel": ("Weasel", "Mustela nivalis", 569428,
               "https://inaturalist-open-data.s3.amazonaws.com/photos/119614216/medium.jpg",
               "(c) melly20, some rights reserved (CC BY-NC)", "cc-by-nc", 73279073),
    "chiffchaff": ("Chiffchaff", "Phylloscopus collybita", 117016,
                   "https://inaturalist-open-data.s3.amazonaws.com/photos/278371867/medium.jpeg",
                   "(c) Roy Lowry, some rights reserved (CC BY)", "cc-by", 161063758),
    "willowwarbler": ("Willow Warbler", "Phylloscopus trochilus", 117055,
                      "https://inaturalist-open-data.s3.amazonaws.com/photos/434451942/medium.jpeg",
                      "(c) Peter Archdale, some rights reserved (CC BY)", "cc-by", 243629614),
    "downy": ("Downy Woodpecker", "Dryobates pubescens", 792988,
              "https://inaturalist-open-data.s3.amazonaws.com/photos/635214136/medium.jpg",
              "no rights reserved (CC0)", "cc0", 348306970),
    "hairy": ("Hairy Woodpecker", "Leuconotopicus villosus", 1651487,
              "https://inaturalist-open-data.s3.amazonaws.com/photos/169734219/medium.jpg",
              "(c) Alain Maire, some rights reserved (CC BY-NC)", "cc-by-nc", 101627519),
    "housefinch": ("House Finch", "Haemorhous mexicanus", 199840,
                   "https://inaturalist-open-data.s3.amazonaws.com/photos/57363749/medium.jpg",
                   "(c) Coleen Lawlor, some rights reserved (CC BY-NC)", "cc-by-nc", 36299406),
    "purplefinch": ("Purple Finch", "Haemorhous purpureus", 199841,
                    "https://inaturalist-open-data.s3.amazonaws.com/photos/73218113/medium.jpg",
                    "no rights reserved (CC0)", "cc0", 46165608),
    "amcrow": ("American Crow", "Corvus brachyrhynchos", 8021,
               "https://inaturalist-open-data.s3.amazonaws.com/photos/515840033/medium.jpg",
               "(c) selenet01, some rights reserved (CC BY-NC)", "cc-by-nc", 286909334),
    "raven": ("Common Raven", "Corvus corax", 8010,
              "https://inaturalist-open-data.s3.amazonaws.com/photos/619392125/medium.jpg",
              "(c) Guy L. Monty, some rights reserved (CC BY-NC)", "cc-by-nc", 340372739),
    "monarch": ("Monarch", "Danaus plexippus", 48662,
                "https://inaturalist-open-data.s3.amazonaws.com/photos/327796462/medium.jpg",
                "(c) Thomas Shahan, some rights reserved (CC BY-NC)", "cc-by-nc", 187440375),
    "viceroy": ("Viceroy", "Limenitis archippus", 58586,
                "https://inaturalist-open-data.s3.amazonaws.com/photos/676103848/medium.jpg",
                "(c) Joe Paysen, some rights reserved (CC BY-NC)", "cc-by-nc", 370107170),
}

PAIRS = [
    {
        "slug": "carrion-crow-vs-rook", "a": "crow", "b": "rook", "region": "Britain",
        "intro": "Two big, all-black crows that often feed in the same fields across Britain.",
        "quick": "Look at the face. An adult Rook has bare, greyish-white skin at the base of its bill. "
                 "A Carrion Crow is black all over, with feathers right up to its black bill.",
        "rows": [
            ("Face", "Black feathers cover the face all the way up to the bill.",
             "Adults have bare, greyish-white skin at the base of the bill.", ["rspb-rook", "wt"]),
            ("Bill", "Large, blunt and black.",
             "Pale grey, slimmer, and looks longer and pointier than a crow's.", ["rspb-crow", "rspb-rook", "wt"]),
            ("Head", "", "A peaked head.", ["rspb-rook"]),
            ("Legs", "", "Often looks dishevelled, with feathered \u201cpantaloons\u201d on its legs.", ["rspb-rook", "wt"]),
            ("Tail in flight", "", "Looks slightly wedge-shaped.", ["rspb-rook"]),
            ("Company", "Usually alone or in pairs, though in winter it joins mixed flocks of Rooks and Jackdaws.",
             "Very sociable and rarely seen alone. Nests in noisy colonies (rookeries) at the tops of tall trees.",
             ["rspb-crow", "rspb-rook", "wt"]),
        ],
        "notes": [
            ("Young Rooks have an all-black bill, so they look more like crows. Check the other features as well.",
             ["rspb-rook"]),
            ("Company is a clue, not proof: both species can be seen alone and in groups.", ["rspb-rook"]),
            ("The Hooded Crow is the same size and shape as a Carrion Crow, but with a grey body and a black head "
             "and wings. Where they meet, the two sometimes interbreed.", ["wt", "rspb-crow"]),
            ("A Raven is much bigger (wingspan 120 to 150 cm), with a thick black bill, shaggy throat feathers and "
             "a deep \u201ccronk\u201d call.", ["wt"]),
        ],
        "deck": ("Carrion Crow vs Rook", [204496, 8029, 336399, 8010, 144757]),
        "sources": {
            "rspb-rook": ("RSPB: Rook", "https://www.rspb.org.uk/birds-and-wildlife/rook"),
            "rspb-crow": ("RSPB: Carrion Crow", "https://www.rspb.org.uk/birds-and-wildlife/carrion-crow"),
            "wt": ("Woodland Trust: Rook, crow or raven?",
                   "https://www.woodlandtrust.org.uk/blog/2020/01/rook-crow-or-raven/"),
        },
    },
    {
        "slug": "common-frog-vs-common-toad", "a": "frog", "b": "toad", "region": "Britain",
        "intro": "The two amphibians you're most likely to find in a British garden.",
        "quick": "Look at the skin. A Common Frog's skin is smooth and looks wet. "
                 "A Common Toad's is warty and dry, and it has golden eyes.",
        "rows": [
            ("Skin", "Smooth, and usually looks wet even out of water.",
             "Bumpy and warty, and almost always dry.", ["wt", "froglife"]),
            ("Eyes and head", "A patch behind the eye.",
             "Golden eyes, with two distinctive lumps behind them (the parotoid glands).", ["froglife"]),
            ("Shape", "Slim and athletic, with a pointed nose and legs longer than its head and body.",
             "Squat and dumpy, with a much broader nose and shorter legs.", ["wt"]),
            ("Moving", "Makes long jumps when disturbed.",
             "Crawls rather than hops, and tends to stay still when disturbed.", ["froglife"]),
            ("Where", "Usually in damp places.",
             "Copes with drier places. One crossing a pavement or ambling through grass is probably a toad.",
             ["froglife", "wt"]),
            ("Spawn", "Laid in clumps.", "Laid in long strings, often wrapped around plants in deeper water.", ["wt"]),
            ("Tadpoles", "Slimmer, covered in gold flecks.", "Chunky and plain black.", ["wt"]),
        ],
        "notes": [
            ("Common Frogs aren't always green or brown: they can be yellow, orange, red, cream or even black.",
             ["froglife"]),
            ("The Natterjack Toad is smaller than the Common Toad, often has a thin stripe down its back, and runs "
             "in short bursts. It's rare, and lives on sand dunes, sandy heaths and coastal grazing marshes.",
             ["froglife"]),
            ("The Pool Frog often has a yellow stripe down its back, is usually darker than a Common Frog and has "
             "a slightly pointier face. In the UK it lives at a single site in East Anglia, where it was "
             "reintroduced.", ["froglife"]),
        ],
        "deck": ("Common Frog vs Common Toad", [25591, 326296, 65450, 1558164, 1319807]),
        "sources": {
            "froglife": ("Froglife: How do I tell the difference between frogs and toads?",
                         "https://www.froglife.org/info-advice/frequently-asked-questions/frogs-toads-identification/"),
            "wt": ("Woodland Trust: What is the difference between a frog and a toad?",
                   "https://www.woodlandtrust.org.uk/blog/2024/02/what-is-the-difference-between-a-frog-and-a-toad/"),
        },
    },
    {
        "slug": "small-white-vs-green-veined-white", "a": "smallwhite", "b": "gvwhite", "region": "Britain",
        "intro": "Two of the commonest white butterflies in Britain, and easy to mix up.",
        "quick": "Look under the back wing. A Green-veined White has greenish-grey lines along the veins. "
                 "A Small White's underside is plain and creamy.",
        "rows": [
            ("Under the back wing", "Plain creamy white, with no obvious markings.",
             "Greenish-grey lines follow the veins, from the base of the wing out to its edge.",
             ["bc-guide", "bc-small", "bc-gv"]),
            ("Upper side", "Small black wing tips and one or two spots.", "One or more spots.",
             ["bc-small", "bc-gv"]),
        ],
        "notes": [
            ("The spots on the upper side differ between males and females, so they don't help much. To be sure, "
             "you need to see the underside of the back wing.", ["bc-guide"]),
            ("Size isn't reliable for white butterflies.", ["bc-guide"]),
            ("The Large White also has a plain underside. It has more black at the wing tip, running a long way "
             "down the outer edge of the wing.", ["bc-guide", "bc-small"]),
            ("Female Orange-tips can be told apart by the pattern under their wings.", ["bc-guide"]),
            ("Rarer whites, such as the Wood White, don't follow these rules, and not every white butterfly can "
             "be identified.", ["bc-guide"]),
        ],
        "deck": ("Small White vs Green-veined White", [55626, 54087, 55401, 51495]),
        "sources": {
            "bc-guide": ("Butterfly Conservation: How to identify white butterflies",
                         "https://www.butterfly-conservation.org/news-and-blog/how-to-identify-white-butterflies"),
            "bc-small": ("Butterfly Conservation: Small White",
                         "https://www.butterfly-conservation.org/butterflies/small-white"),
            "bc-gv": ("Butterfly Conservation: Green-veined White",
                      "https://www.butterfly-conservation.org/butterflies/green-veined-white"),
        },
    },
    {
        "slug": "song-thrush-vs-mistle-thrush", "a": "songthrush", "b": "mistlethrush", "region": "Britain",
        "intro": "Two spotted thrushes found in British gardens, parks and woods.",
        "quick": "Look at the colour and size. A Song Thrush is warm brown and smaller than a Blackbird. "
                 "A Mistle Thrush is a colder greyish brown and bigger than a Blackbird.",
        "rows": [
            ("Size", "Smaller than a Blackbird (about 75 g).", "Larger than a Blackbird (about 125 g).",
             ["rspb", "bto-song", "bto-mistle"]),
            ("Back", "Warm brown.", "Cold greyish brown.", ["rspb"]),
            ("Breast", "Creamy white, with spots shaped like upside-down hearts.",
             "White, with heavy, rounder spots, and more of them on the belly and flanks.", ["rspb", "birdspot"]),
            ("Tail", "", "Pale outer tail feathers.", ["birdspot"]),
            ("Song", "Each short phrase is repeated two or three times before it moves on to the next.",
             "Often sings in wet, windy weather, which earned it the old name \u201cstormcock\u201d.",
             ["rspb", "bto-mistle"]),
            ("Call", "", "A loud rattle, like a football rattle.", ["rspb", "birdspot"]),
        ],
        "notes": [
            ("A Song Thrush often uses a favourite stone as an \u201canvil\u201d to smash open snail shells. "
             "Broken shells around a stone are a sign one is nearby.", ["rspb"]),
        ],
        "deck": ("Song Thrush vs Mistle Thrush", [12748, 12735, 12749, 12707, 12716]),
        "sources": {
            "rspb": ("RSPB: All about thrushes",
                     "https://www.rspb.org.uk/birds-and-wildlife/identifying-birds/all-about-thrushes"),
            "bto-song": ("BTO BirdFacts: Song Thrush", "https://www.bto.org/understanding-birds/birdfacts/song-thrush"),
            "bto-mistle": ("BTO BirdFacts: Mistle Thrush",
                           "https://www.bto.org/understanding-birds/birdfacts/mistle-thrush"),
            "birdspot": ("Bird Spot: Mistle Thrush or Song Thrush?",
                         "https://www.birdspot.co.uk/spot-the-difference/mistle-thrush-or-song-thrush"),
        },
    },
    {
        "slug": "stoat-vs-weasel", "a": "stoat", "b": "weasel", "region": "Britain and Ireland",
        "intro": "Two small, fast hunters with brown backs and pale bellies, usually seen for a second or two.",
        "quick": "Look at the tail. A Stoat's tail is about half as long as its body and ends in a bushy black tip. "
                 "A Weasel's tail is short and all brown.",
        "rows": [
            ("Tail", "About half the length of its body, with a bushy black tip.",
             "Short and stubby, and brown all over, with no black.", ["wt"]),
            ("Size", "Larger: a typical whole body length of 30 to 40 cm.",
             "Smaller: a typical whole body length of 20 to 27 cm.", ["wt"]),
            ("Moving", "Bounds along with its back arched.", "Often quicker, and flatter to the ground.", ["wt"]),
            ("Winter", "Sometimes turns white in winter, especially in Scotland.", "Stays brown all year in the UK.",
             ["wt"]),
        ],
        "notes": [
            ("Only Stoats live in Ireland, where they're often called weasels.", ["wt"]),
        ],
        "deck": ("Stoat vs Weasel", [41808, 569428, 41812, 1264432]),
        "sources": {
            "wt": ("Woodland Trust: Stoat or weasel? How to tell the difference",
                   "https://www.woodlandtrust.org.uk/blog/2019/02/stoat-or-weasel-how-to-tell-the-difference/"),
        },
    },
    {
        "slug": "chiffchaff-vs-willow-warbler", "a": "chiffchaff", "b": "willowwarbler", "region": "Britain",
        "intro": "Two small greenish warblers that look extremely alike and arrive in spring.",
        "quick": "Listen. A Chiffchaff sings its own name: \u201cchiff chaff chiff chaff\u201d. "
                 "A Willow Warbler sings a tinkling phrase that runs down the scale.",
        "rows": [
            ("Song", "A series of \u201cchiffs\u201d and \u201cchaffs\u201d. No other warbler sings it.",
             "A tinkling, descending phrase that ends in a slight flourish.", ["rspb-chiff", "wt"]),
            ("Legs", "Usually dark, but not always.", "Usually pale.", ["rspb-chiff", "wt"]),
            ("Face", "A pale stripe over the eye.", "A yellowish stripe over the eye.", ["rspb-chiff", "rspb-ww"]),
            ("Underneath", "", "A yellow tinge on the chest and throat, and a whiter belly.", ["rspb-ww", "wt"]),
            ("Shape", "More compact, with a more rounded head and shorter wings.", "", ["rspb-chiff"]),
            ("Tail", "Flicks or wags its tail constantly.", "Flicks its tail only now and then.", ["wt", "rspb-chiff"]),
            ("When", "Arrives in March. More and more now stay all winter.", "Arrives from early April.",
             ["rspb-chiff", "wt"]),
        ],
        "notes": [
            ("Leg colour varies, so don't rely on it alone. A singing bird is the easiest to be sure of.",
             ["rspb-chiff", "rspb-ww"]),
        ],
        "deck": ("Chiffchaff vs Willow Warbler", [117016, 117055, 117048, 117028]),
        "sources": {
            "rspb-chiff": ("RSPB: Chiffchaff", "https://www.rspb.org.uk/birds-and-wildlife/chiffchaff"),
            "rspb-ww": ("RSPB: Willow Warbler", "https://www.rspb.org.uk/birds-and-wildlife/willow-warbler"),
            "wt": ("Woodland Trust: Chiffchaff or willow warbler?",
                   "https://www.woodlandtrust.org.uk/blog/2025/02/chiffchaff-or-willow-warbler/"),
        },
    },
    {
        "slug": "downy-vs-hairy-woodpecker", "a": "downy", "b": "hairy", "region": "North America",
        "intro": "Two black-and-white woodpeckers that visit feeders across North America and look almost the same.",
        "quick": "Look at the bill. A Downy's bill is short, about a third as long as its head. "
                 "A Hairy's bill is long and chisel-like, about as long as its head.",
        "rows": [
            ("Bill", "Short and dainty, about a third as long as the head.",
             "Long and chisel-like, about as long as the head.", ["fw", "audubon"]),
            ("Size", "Small, about 6.5 inches long (House Sparrow size).",
             "Bigger, about 9.25 inches long (robin size).", ["fw", "audubon"]),
            ("Outer tail feathers", "White, usually barred with black, so they look spotted.",
             "All white in most of the eastern U.S.", ["fw", "audubon"]),
            ("Shoulder", "Some show a similar mark, but it's often less obvious.",
             "A clear, comma-shaped black mark from the shoulder onto the breast.", ["fw"]),
            ("Males' red patch", "One patch.", "Often split in two.", ["audubon"]),
        ],
        "notes": [
            ("Size is hard to judge on a lone bird, so use the bill and the tail.", ["fw"]),
            ("Hairy Woodpeckers of the Pacific race and in Newfoundland can have black bars on their outer tail "
             "feathers. So all-white outer tail feathers mean Hairy, but bars don't always mean Downy.", ["fw"]),
            ("Downy Woodpeckers are much more common, especially in suburbs.", ["audubon"]),
        ],
        "deck": ("Downy vs Hairy Woodpecker", [792988, 1651487, 792986, 18463]),
        "sources": {
            "fw": ("Project FeederWatch: Downy Woodpecker and Hairy Woodpecker",
                   "https://feederwatch.org/learn/tricky-bird-ids/downy-woodpecker-and-hairy-woodpecker/"),
            "audubon": ("Audubon: How to tell a Hairy Woodpecker from a Downy Woodpecker",
                        "https://www.audubon.org/news/how-tell-downy-woodpecker-hairy-woodpecker"),
        },
    },
    {
        "slug": "house-finch-vs-purple-finch", "a": "housefinch", "b": "purplefinch", "region": "North America",
        "intro": "Two red-and-brown finches that come to feeders, and can turn up together in winter.",
        "quick": "On a male, look where the colour is. A House Finch is red mostly on the forehead and chest, with "
                 "streaked sides. A Purple Finch is reddish-purple over most of the head, back and chest.",
        "rows": [
            ("Males", "Red richest on the forehead and chest, with clearly streaked sides.",
             "Reddish-purple over most of the head, back and chest. Lower breast and belly usually only faintly streaked.",
             ["fw"]),
            ("Females' face", "No strong face pattern.",
             "A bold face: a bright white eyebrow, a dark cheek patch and a white stripe below the cheek.",
             ["fw", "audubon"]),
            ("Under the tail", "Broad, dark streaks.", "Usually plain white. If you can see it, this settles it.",
             ["fw"]),
            ("Bill", "Short and stubby, with a curved top edge.", "Short and cone-shaped.", ["fw"]),
            ("Shape", "Rounded head, slim body, and a longish tail with a slight notch.",
             "Larger head that can look peaked, plumper body, and a short, deeply notched tail.", ["fw"]),
            ("Range", "Common across most of North America, including Hawaii.",
             "Nests in Canada, along the Pacific coast and in the Northeast. In winter it goes as far south as "
             "Florida, but it doesn't usually visit the Interior West.", ["audubon"]),
        ],
        "notes": [
            ("Colour varies from bird to bird, so check more than one feature.", ["audubon"]),
            ("In the West, Cassin's Finch looks similar too. It has a longer, straighter bill and a noticeable eye "
             "ring.", ["audubon"]),
        ],
        "deck": ("House Finch vs Purple Finch", [199840, 199841, 199839, 145304]),
        "sources": {
            "fw": ("Project FeederWatch: Cassin's Finch, House Finch and Purple Finch",
                   "https://feederwatch.org/learn/tricky-bird-ids/cassins-finch-house-finch-and-purple-finch/"),
            "audubon": ("Audubon: House Finch or Purple Finch? Here's how to tell them apart",
                        "https://www.audubon.org/magazine/house-finch-or-purple-finch-heres-how-tell-them-apart"),
        },
    },
    {
        "slug": "american-crow-vs-common-raven", "a": "amcrow", "b": "raven", "region": "North America",
        "intro": "Two big black birds that share much of North America, especially in the West.",
        "quick": "Look at the tail in flight and listen. A crow's tail opens like a fan, and it caws. "
                 "A raven's tail is wedge-shaped, and it croaks.",
        "rows": [
            ("Tail in flight", "Opens like a fan: square or rounded at the end.",
             "Longer middle feathers make it wedge-shaped.", ["audubon", "cr"]),
            ("Voice", "Caws.", "A deep, hollow croak.", ["audubon", "cr"]),
            ("Size", "Smaller.", "About twice a crow's weight, the size of a Red-tailed Hawk.", ["audubon", "cr"]),
            ("Bill", "Smaller.", "Bigger and more curved, with longer bristles at its base.", ["audubon"]),
            ("Throat", "Smooth feathers.", "Shaggy throat feathers.", ["audubon", "cr"]),
            ("Wingtips in flight", "Looks like five \u201cfingers\u201d.",
             "Looks like four \u201cfingers\u201d, more slender and pointed.", ["cr"]),
            ("Flying", "Flaps more.", "Often soars, and does barrel rolls.", ["audubon", "cr"]),
            ("Company", "Very sociable: groups and big communal roosts.", "Often in pairs.", ["audubon"]),
        ],
        "notes": [
            ("Size alone can mislead: some crows are large and some ravens small.", ["cr"]),
            ("Ravens are much less common than crows in the East, and absent from most of the Midwest and "
             "Southeast. In the West you could see either.", ["audubon", "cr"]),
        ],
        "deck": ("American Crow vs Common Raven", [8021, 8010, 8001, 8003, 9602]),
        "sources": {
            "audubon": ("Audubon: How to tell a raven from a crow", "https://www.audubon.org/news/how-tell-raven-crow"),
            "cr": ("Corvid Research: The definitive guide for distinguishing American crows and common ravens",
                   "https://corvidresearch.blog/2020/04/16/the-definitive-guide-for-distinguishing-american-crows-common-ravens/"),
        },
    },
    {
        "slug": "monarch-vs-viceroy", "a": "monarch", "b": "viceroy", "region": "North America",
        "intro": "Two orange-and-black butterflies that look almost identical, because both warn predators the "
                 "same way.",
        "quick": "Look at the back wings. A Viceroy has a black line running across them, crossing the black veins. "
                 "A Monarch doesn't.",
        "rows": [
            ("Back wings", "No black line across them.",
             "A thick black line runs across them, crossing the veins.", ["mjv", "jn", "mdc"]),
            ("Size", "Larger.", "Slightly smaller.", ["mjv", "jn"]),
            ("Flight", "Floats: \u201cflap, flap, glide\u201d.", "More erratic.", ["jn"]),
            ("Caterpillars", "Look very different from a Viceroy's.", "Look like bird droppings.", ["mjv", "mdc"]),
            ("Winter", "",
             "Doesn't migrate: spends the winter as a caterpillar, rolled up in a willow or poplar leaf.", ["jn"]),
        ],
        "notes": [
            ("Both are distasteful to birds, so a predator that tries one learns to avoid both.", ["mdc"]),
            ("The Queen is another lookalike. It has white dots on the orange part of its front wings (a Monarch's "
             "white dots are only in the black edges), and lacks the Monarch's dark lines on top of the wings.",
             ["mjv", "jn"]),
        ],
        "deck": ("Monarch vs Viceroy", [48662, 58586, 51743, 50065]),
        "sources": {
            "mjv": ("Monarch Joint Venture: How do you tell a monarch apart from a viceroy or other mimics?",
                    "https://monarchjointventure.org/faq/pests-pesticides-other-insects/monarch-mimics"),
            "jn": ("Journey North: Identifying monarch lookalikes", "https://journeynorth.org/tm/monarch/Viceroy1.html"),
            "mdc": ("Missouri Department of Conservation: Viceroy",
                    "https://mdc.mo.gov/discover-nature/field-guide/viceroy"),
        },
    },
]
