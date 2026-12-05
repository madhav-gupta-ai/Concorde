"""Fictional world for the demo. Every person, party, outlet and place here is invented.

All texts were drafted by a language model, so every post and note is seeded with
machine_written = true and the interface labels them.

Camps: camp_a leans towards the Civic Horizon party, camp_b towards the National Renewal Front.
Note kinds: bridging (helpful to both camps), camp_a / camp_b (liked by one camp), unhelpful.

The host platform is a fictional photo feed, so every post has an image. Posts in POSTS get a text
"quote card"; posts in FILLER get a placeholder scene of their "image" kind (see seed/images.py).
"""

CAMPS = [{"id": "camp_a", "label": "Camp 1"}, {"id": "camp_b", "label": "Camp 2"}]

# (id, handle, display name, created date, type)
ACCOUNTS = [
    ("a01", "@verdane_courier", "The Verdane Courier", "2019-03-11", "outlet"),
    ("a02", "@electoral_board", "National Electoral Board", "2018-06-01", "institution"),
    ("a03", "@mira_soldane", "Mira Soldane", "2020-01-15", "person"),
    ("a04", "@tomas_verrik", "Tomas Verrik", "2019-09-02", "person"),
    ("a05", "@ilse_brandmoor", "Ilse Brandmoor", "2021-05-20", "person"),
    ("a06", "@janek_orlo", "Janek Orlo", "2020-10-08", "person"),
    ("a07", "@petra_valen", "Petra Valen", "2022-02-14", "person"),
    ("a08", "@noor_hadrim", "Noor Hadrim", "2021-11-30", "person"),
    ("a09", "@caspar_dunmore", "Caspar Dunmore", "2023-04-03", "person"),
    ("a10", "@harbour_watch", "Harbour Watch", "2022-07-19", "person"),
    ("a11", "@canalnord7", "Canal Nord 7", "2017-01-23", "outlet"),
    ("a12", "@civic_horizon", "Civic Horizon", "2019-02-05", "person"),
    ("a13", "@renewal_front", "National Renewal Front", "2019-04-17", "person"),
    ("a14", "@odile_ferrant", "Odile Ferrant", "2020-08-26", "person"),
    ("a15", "@bram_teskey", "Bram Teskey", "2024-09-12", "person"),
    ("a16", "@sunniva_aldric", "Sunniva Aldric", "2022-12-01", "person"),
    # Accounts that post no politics at all (see FILLER).
    ("a17", "@lune_haverel", "Lune Haverel", "2021-03-09", "person"),
    ("a18", "@oven_and_ash", "Oven & Ash", "2022-05-27", "person"),
    ("a19", "@dario_quill", "Dario Quill", "2020-06-18", "person"),
    ("a20", "@harrow_by_foot", "Harrow by Foot", "2023-01-22", "person"),
    ("a21", "@tess_marlowe", "Tess Marlowe", "2021-09-14", "person"),
    ("a22", "@knots_and_clay", "Knots and Clay", "2023-08-05", "person"),
]

LINKS = {
    "clone": {
        "domain": "verdane-courrier.example",
        "title": "Electoral Board quietly purges 40,000 voters",
        "signals": [(
            "lookalike_domain", "Look-alike domain", "caution",
            "This domain differs by one letter from verdane-courier.example, the site of The Verdane "
            "Courier, and was first seen 3 days ago.",
            "Public domain registration date and name similarity to a known outlet.",
        )],
    },
    "board": {
        "domain": "electoral-board.example",
        "title": "Register audit 2026: removals by reason",
        "signals": [(
            "official_source", "Official source", "positive",
            "This domain is listed in the public register of state institutions.",
            "Public institutions register.",
        )],
    },
}

# Hand-written posts. minutes_ago is relative to the fixed demo time.
# Each note is (kind, text) or (kind, text, sources). A source is a dict: kind (link, pdf or image),
# title, and either url (a web address) or file (a document Concorde holds, see seed/sources.py).
# Sources are optional.
POSTS = [
    {
        "author": "a02", "minutes_ago": 95, "link": "board",
        "text": "The yearly register audit is complete. 40,112 entries were removed: 31,870 deceased "
                "persons and 8,242 duplicates. You can check your registration at your town hall "
                "until 27 November.",
        "notes": [("unhelpful", "Who even trusts audits anymore.")],
    },
    {
        "author": "a08", "minutes_ago": 70, "link": None,
        "text": "I went through the Board's audit file. The removal reasons add up, and the duplicates "
                "cluster in the three provinces that merged their registers last year.",
        "notes": [],
    },
    {
        "author": "a04", "minutes_ago": 200, "link": None,
        "text": "Under this government, unemployment in the northern provinces has doubled in two years.",
        "notes": [
            ("bridging", "National Statistics Office figures show northern unemployment rose from 6.1% "
                         "to 7.4% over those two years. That is an increase of about a fifth, not a doubling.",
             [{"kind": "link", "title": "Labour market by province, 2024-2026", "url": "https://statistics-office.example/labour/provinces"}]),
            ("camp_a", "Verrik lies every time he opens his mouth."),
        ],
    },
    {
        "author": "a03", "minutes_ago": 260, "link": None,
        "text": "Our transport plan made every regional train free for under-26s. Ridership is up 60%.",
        "notes": [
            ("bridging", "Regional trains are free for under-26s on weekends and holidays only. The "
                         "operator reports a 60% rise in weekend trips by under-26s, not in total ridership.",
             [{"kind": "link", "title": "Regional rail: youth fares and ridership", "url": "https://verdane-rail.example/reports/youth-fares"}]),
            ("camp_b", "Paid for with your taxes while rural roads crumble. Typical Horizon propaganda."),
        ],
    },
    {
        "author": "a11", "minutes_ago": 30, "link": None,
        "text": "Tonight at 20:00: the only televised debate between Mira Soldane and Tomas Verrik. "
                "Send us your questions.",
        "notes": [],
    },
    {
        "author": "a14", "minutes_ago": 320, "link": None,
        "text": "A photo going around claims to show ballot boxes dumped in the Harrow canal. Look closely.",
        "notes": [
            ("bridging", "The photo is from the 2021 flood clean-up and the boxes are recycling crates. "
                         "Harbour Watch published the uncropped original at the time.",
             [{"kind": "link", "title": "Flood clean-up, Harrow canal, 2021", "url": "https://harbour-watch.example/2021/flood-clean-up"}]),
        ],
    },
    {
        "author": "a10", "minutes_ago": 300, "link": None,
        "text": "Confirming: the 'ballot box' photo is ours, taken after the 2021 flood. Those are "
                "recycling crates. Please stop sharing the cropped version.",
        "notes": [],
    },
    {
        "author": "a09", "minutes_ago": 410, "link": None,
        "text": "They want to ban diesel tractors by next year. How are we supposed to work the fields?",
        "notes": [
            ("bridging", "The published bill ends sales of new diesel tractors from 2035. It does not "
                         "affect machines already in use.",
             [{"kind": "link", "title": "Agricultural machinery bill, article 4", "url": "https://parliament.example/bills/2026-118"}]),
            ("unhelpful", "Tractors are too loud anyway."),
        ],
    },
    {
        "author": "a13", "minutes_ago": 180, "link": None,
        "text": "New poll: Verrik leads by 12 points nationwide.",
        "notes": [
            ("bridging", "The poll surveyed 400 people in one province and states a margin of 5 points. "
                         "The two most recent national polls put the candidates within 3 points of each other."),
            ("camp_a", "A fake poll from a fake party."),
        ],
    },
    {
        "author": "a12", "minutes_ago": 240, "link": None,
        "text": "Verrik voted against the hospital funding bill. He does not care about your health.",
        "notes": [
            ("camp_b", "Horizon padded that bill with unrelated spending. Voting no was the responsible choice."),
            ("bridging", "The voting record shows Verrik voted for an earlier version with the same hospital "
                         "funding and against the final bill, which added a transport package."),
        ],
    },
    {
        "author": "a07", "minutes_ago": 55, "link": None,
        "text": "Is it true that postal voting closes tomorrow? I saw it in a group chat.",
        "notes": [
            ("bridging", "The Electoral Board's calendar says postal voting applications close on "
                         "27 November, not tomorrow.",
             [{"kind": "link", "title": "Election calendar 2026", "url": "https://electoral-board.example/calendar"}]),
        ],
    },
    {
        "author": "a06", "minutes_ago": 150, "link": None,
        "text": "Harrow town hall has extended its registration desk hours to 20:00 for the rest of the week.",
        "notes": [],
    },
    {
        "author": "a15", "minutes_ago": 20, "link": None,
        "text": "First time voting. Does anyone have a neutral summary of both programmes?",
        "notes": [("camp_b", "Just don't vote Horizon. That is the summary.")],
    },
    {
        "author": "a16", "minutes_ago": 500, "link": None,
        "text": "Night shift done. Reminder that hospital staff can vote early at the ward office.",
        "notes": [],
    },
    {
        "author": "a05", "minutes_ago": 110, "link": None,
        "text": "A video claims Soldane said she would 'abolish the provinces'. The clip cuts off mid-sentence.",
        "notes": [
            ("bridging", "In the full debate recording she says she would abolish 'the provinces' duplicate "
                         "permit offices'. The clip ends before the last three words."),
            ("camp_b", "She meant what she said first. Horizon always walks things back."),
        ],
    },
]

# Non-political posts so the photo feed looks alive. No notes, no links.
# "image" is the kind of placeholder scene: landscape, food, city or hobby.
FILLER = [
    {"author": "a17", "minutes_ago": 12, "image": "landscape", "text": "Fog lifting off the Harrow valley this morning. Worth the early alarm."},
    {"author": "a18", "minutes_ago": 41, "image": "food", "text": "Plum tart, second attempt. The crust finally held."},
    {"author": "a20", "minutes_ago": 64, "image": "city", "text": "The old tram depot on Quay Street, just before the lights come on."},
    {"author": "a22", "minutes_ago": 88, "image": "hobby", "text": "Six bowls out of the kiln and only one cracked. Calling that a win."},
    {"author": "a19", "minutes_ago": 126, "image": "landscape", "text": "Ridge path above Lake Ostrel. Three hours up, forty minutes down."},
    {"author": "a21", "minutes_ago": 133, "image": "food", "text": "Market haul: late tomatoes, a loaf still warm, far too much cheese."},
    {"author": "a20", "minutes_ago": 141, "image": "city", "text": "Rain on the canal bridges. Harrow does grey better than anywhere."},
    {"author": "a17", "minutes_ago": 190, "image": "hobby", "text": "Finished the 1,000-piece lighthouse puzzle. One piece missing, of course."},
    {"author": "a18", "minutes_ago": 230, "image": "food", "text": "Sunday soup: roast pumpkin, sage, a spoon of cream."},
    {"author": "a19", "minutes_ago": 290, "image": "landscape", "text": "First frost on the northern fields. The light at seven was unreal."},
    {"author": "a22", "minutes_ago": 350, "image": "hobby", "text": "New scarf on the needles. The colour is called 'storm harbour' and I believe it."},
    {"author": "a21", "minutes_ago": 440, "image": "city", "text": "Rooftops of the old town from the clock tower. 212 steps."},
    {"author": "a20", "minutes_ago": 470, "image": "landscape", "text": "Low tide at the Verdane estuary. You can walk out to the markers."},
]

# The injected coordinated campaign: accounts created in the last few days post near-identical text
# with the same link inside a few minutes. The posts carry no marker of any kind: the pattern is in
# the public text and timestamps only. One account posts one text; texts[k] goes to the k-th account.
# The alert is not written here: seed/detect.py has to find the pattern in the posts.
CAMPAIGN = {
    "link": "clone",
    "start_minutes_ago": 138,   # 09:42 in the demo world
    "window_minutes": 6,
    "texts": [
        "BREAKING: the Electoral Board secretly removed 40,000 voters from the register. Read it before it is deleted.",
        "The Electoral Board secretly removed 40,000 voters from the register. Read it before it is deleted.",
        "BREAKING: the Electoral Board secretly removed 40,000 voters from the register. Read it before it is deleted!",
        "The Electoral Board secretly removed 40,000 voters from the register!! Read it before it is deleted.",
        "The Electoral Board secretly removed 40,000 voters from the register. Read this before it is deleted.",
        "BREAKING: the Electoral Board secretly removed 40,000 voters from the register. Read it before it gets deleted.",
        "the electoral board secretly removed 40,000 voters from the register. read it before it is deleted",
        "The Electoral Board secretly removed 40,000 voters from the register. Read it before it is deleted. Share!",
        "URGENT: the Electoral Board secretly removed 40,000 voters from the register. Read it before it is deleted.",
        "The Electoral Board has secretly removed 40,000 voters from the register. Read it before it is deleted.",
    ],
    # Notes go to the earliest and the second earliest campaign post in the feed.
    "notes": {
        0: [
            ("bridging", "The Electoral Board's published audit says the removals were 31,870 deceased "
                         "persons and 8,242 duplicate entries. The list of removal reasons is public.",
             [{"kind": "pdf", "title": "Register audit 2026: removals by reason", "file": "register-audit-2026.pdf"},
              {"kind": "link", "title": "Register audit 2026", "url": "https://electoral-board.example/audit-2026"}]),
            ("camp_a", "The usual Renewal Front scaremongering. Nobody should fall for it."),
            ("camp_b", "The Board has been in Horizon's pocket for years. Of course they deny it."),
        ],
        1: [
            ("bridging", "The linked site is not The Verdane Courier. The outlet's domain is "
                         "verdane-courier.example. This one differs by one letter and was registered this week."),
        ],
    },
}

# ---------------------------------------------------------------------------------------------
# How the older posts above are drawn (seed/images.py). Their text is unchanged; only the picture
# differs. Posts by an author not listed here keep the plain quote card.
STYLE_BY_AUTHOR = {
    "a02": {"style": "official", "org": "National Electoral Board", "domain": "electoral-board.example", "colour": "#1d3557", "emoji": "🗳️"},
    "a11": {"style": "outlet", "name": "CANAL NORD 7", "colour": "#0b3c5d", "accent": "#f2a900", "emoji": "📺"},
    "a03": {"style": "poster", "party": "CIVIC HORIZON", "colours": ("#0e7c7b", "#ff9f1c")},
    "a12": {"style": "poster", "party": "CIVIC HORIZON", "colours": ("#0e7c7b", "#ff9f1c")},
    "a04": {"style": "poster", "party": "NATIONAL RENEWAL FRONT", "colours": ("#14213d", "#d62828")},
    "a13": {"style": "poster", "party": "NATIONAL RENEWAL FRONT", "colours": ("#14213d", "#d62828")},
}
CAMPAIGN_STYLE = {"style": "alarm"}

# Accounts of the posts in MORE. They get ids after the campaign's accounts, so no older id moves.
# (handle, display name, created date, type)
MORE_ACCOUNTS = {
    "truth": ("@verdane_truth_now", "VERDANE TRUTH NOW 🔥", "2026-11-02", "person"),
    "maeve": ("@wellness_with_maeve", "Maeve | Holistic Healing ✨", "2024-03-18", "person"),
    "shock": ("@daily_shock_vd", "Daily Shock", "2025-08-09", "person"),
    "olrik": ("@olrik.venn.1951", "Olrik Venn", "2016-04-22", "person"),
    "kestrel": ("@kestrel_signals", "Kestrel Signals 📈🚀", "2026-11-11", "person"),
    "met": ("@verdane_met", "Verdane Met Office", "2017-10-03", "institution"),
    "health": ("@health_ministry_vd", "Ministry of Health", "2018-02-12", "institution"),
    "herring": ("@the_harrow_herring", "The Harrow Herring", "2021-04-01", "person"),
    "memes_b": ("@renewal_memes", "Renewal Memes 🦅", "2025-01-30", "person"),
    "memes_a": ("@horizon_girlies", "horizon girlies 💅", "2025-06-14", "person"),
    "clips": ("@clipped_and_viral", "Clipped & Viral", "2026-10-28", "person"),
    "fenna": ("@fenna_explains", "Fenna explains", "2022-09-05", "person"),
    "juno": ("@juno.takes.photos", "Juno", "2023-03-17", "person"),
}

LINKS["verdacoin"] = {
    "domain": "verdane-centralbank-rewards.example",
    "title": "VerdaCoin: claim your DOUBLE reward now",
    "signals": [(
        "lookalike_domain", "Look-alike domain", "caution",
        "This domain imitates central-bank.example, the site of the Central Bank of Verdane, and was "
        "first seen 5 days ago.",
        "Public domain registration date and name similarity to a known institution.",
    )],
}
LINKS["met"] = {
    "domain": "met-office.example",
    "title": "Orange wind warning: Verdane coast",
    "signals": [(
        "official_source", "Official source", "positive",
        "This domain is listed in the public register of state institutions.",
        "Public institutions register.",
    )],
}

# More posts, of the kinds a real feed is full of: engagement bait with generated pictures, health
# rumours, fake "breaking news", invented quotes, misleading charts, clipped videos, scams, satire
# read as news, and a few ordinary and official posts in between. Both camps get manipulated
# content aimed at the other. Everything is invented and machine-written, like the rest of this file.
#
# "visual" says how seed/images.py draws the post (still pictures, and "reel" for a short looping
# animation that stands in for a video). Captions imitate how such posts are written: capitals,
# emoji, hashtags. Notes follow the same rules as above: facts and provenance, never the person.
MORE = [
    {
        "author": "shock", "minutes_ago": 8, "link": None,
        "text": "🚨🚨 BREAKING: Harrow tap water CONTAMINATED — do NOT drink!! 💧☠️ The council is hiding it 😡 "
                "SHARE before they take this down ⬇️⬇️ #Harrow #wakeup",
        "visual": {"style": "breaking", "emoji": "🚰", "headline": "HARROW TAP WATER “CONTAMINATED”",
                   "ticker": "DO NOT DRINK  •  SHARE BEFORE IT IS DELETED  •  WHAT ARE THEY HIDING?",
                   "clock": "11:52"},
        "notes": [
            ("bridging", "Harrow Water's notice from this morning covers three streets (Quay Street, Mill Lane, "
                         "Dock Row) after a pipe repair: boil water there until 18:00. The rest of the network "
                         "is not affected.",
             [{"kind": "link", "title": "Service notice: Quay Street pipe repair", "url": "https://harrow-water.example/notices/quay-street"}]),
            ("camp_a", "A Renewal-run council that cannot even keep the water clean. Remember that on election day."),
        ],
    },
    {
        "author": "maeve", "minutes_ago": 16, "link": None,
        "text": "Doctors HATE this 😱 3 cloves of raw garlic in warm water every morning = you will NEVER need "
                "a flu shot again 🧄💧✨ save this & send to your mum 💛 #natural #healing #bigpharma",
        "visual": {"style": "reel", "scene": "talking", "emoji": "🧄", "views": "2.3M",
                   "captions": ["STOP 🛑 getting the flu shot", "do THIS instead 🧄💧", "every. single. morning ☀️",
                                "big pharma is SILENT 🤫"]},
        "notes": [
            ("bridging", "No study shows that garlic water prevents flu. Garlic is fine as food, but the Ministry "
                         "of Health lists the seasonal vaccine as the protection recommended for over-65s and "
                         "at-risk groups.",
             [{"kind": "link", "title": "Seasonal flu: who should be vaccinated", "url": "https://health-ministry.example/flu"}]),
            ("unhelpful", "Garlic breath keeps sick people away, so technically it works 😂"),
        ],
    },
    {
        "author": "olrik", "minutes_ago": 25, "link": None,
        "text": "This man turned 100 today and fought for our country. NOBODY wished him happy birthday 😢🎂 "
                "Why does the news never show this?? Type AMEN 🙏🙏",
        "visual": {"style": "slop", "palette": "golden", "emoji": "🎂", "extras": "🎖️🙏🕯️✨",
                   "top": "100 YEARS OLD TODAY", "bottom": "NOBODY WISHED HIM HAPPY BIRTHDAY 😢",
                   "watermark": "@verdane_truth_now"},
        "notes": [
            ("bridging", "The picture is computer-generated. The same image circulates with at least four "
                         "different names and ages, and no such person has been identified."),
        ],
    },
    {
        "author": "memes_b", "minutes_ago": 36, "link": None,
        "text": "She actually SAID this 🤡🤡 farmers should \"retrain as coders\"??? 🚜💻 Share if you are DONE "
                "with Horizon 😤 #SoldaneOut",
        "visual": {"style": "fakequote", "quote": "Farmers should simply retrain as coders.",
                   "name": "Mira Soldane", "initials": "MS", "stickers": "🤡🚜", "watermark": "@renewal_memes"},
        "notes": [
            ("bridging", "This sentence is in none of her debate transcripts, speeches or press releases. Its "
                         "earliest copy is this image, first posted yesterday. Her published farm plan mentions "
                         "digital training grants for rural areas.",
             [{"kind": "link", "title": "Debate transcripts 2026", "url": "https://canalnord7.example/debates/transcripts"}]),
            ("camp_a", "Renewal trolls inventing quotes again. Shocking."),
        ],
    },
    {
        "author": "met", "minutes_ago": 44, "link": "met",
        "text": "⚠️ Orange wind warning for the Verdane coast from 18:00 today. Gusts up to 110 km/h. Secure "
                "loose objects and stay away from the sea front.",
        "visual": {"style": "official", "org": "Verdane Met Office", "domain": "met-office.example",
                   "colour": "#e76f51", "emoji": "🌬️"},
        "notes": [],
    },
    {
        "author": "memes_a", "minutes_ago": 52, "link": None,
        "text": "POV: Verrik's \"huge\" rally in Harrow yesterday 💀💀 literally EMPTY 😂😂 it's so over "
                "#VerrikIsOver #emptysquare",
        "visual": {"style": "slop", "palette": "grey", "emoji": "🪑", "extras": "💀😂🦗",
                   "top": "VERRIK'S “HUGE” RALLY", "bottom": "LITERALLY EMPTY 💀", "watermark": "@horizon_girlies"},
        "notes": [
            ("bridging", "The photo was taken at 15:10, more than two hours before the rally started; the square's "
                         "public webcam shows the same scene at that time. Canal Nord 7 footage from 17:30 shows "
                         "the square about two-thirds full.",
             [{"kind": "link", "title": "Harrow rally, 19 November: footage", "url": "https://canalnord7.example/news/harrow-rally"}]),
            ("camp_b", "Horizon fans lying as usual. The square was PACKED."),
        ],
    },
    {
        "author": "truth", "minutes_ago": 61, "link": None,
        "text": "📈📈 CRIME IS EXPLODING under Horizon!! The chart THEY don't want you to see 👀🔥 "
                "share it everywhere #VerdaneFirst",
        "visual": {"style": "chart", "title": "CRIME IS EXPLODING!!", "bars": [("2025", 1204), ("2026", 1251)],
                   "axis_min": 1195, "emoji": "🔥", "footer": "offences per 100,000 people"},
        "notes": [
            ("bridging", "The chart's axis starts at 1,195, which makes a 4% rise look like a tenfold one. "
                         "Recorded offences went from 1,204 to 1,251 per 100,000 people in a year; over ten "
                         "years they are down 11%.",
             [{"kind": "link", "title": "Recorded crime, 2016-2026", "url": "https://statistics-office.example/crime"}]),
        ],
    },
    {
        "author": "kestrel", "minutes_ago": 74, "link": "verdacoin",
        "text": "💰💰 The Central Bank just APPROVED VerdaCoin 🪙🚀 first 500 people who send coins get DOUBLE "
                "back ⏳ don't miss it like you missed the last one 👇 #VerdaCoin #passiveincome",
        "visual": {"style": "slop", "palette": "cash", "emoji": "🪙", "extras": "🚀💰📈🤑",
                   "top": "CENTRAL BANK APPROVED ✅", "bottom": "SEND 1 → GET 2 BACK 🚀", "badge": "ONLY 500 SPOTS"},
        "notes": [
            ("bridging", "The Central Bank has approved no cryptocurrency and published a warning about this "
                         "exact offer yesterday. \"Send coins and get double back\" is a known advance-fee scam.",
             [{"kind": "link", "title": "Warning: fake 'VerdaCoin' offers", "url": "https://central-bank.example/warnings/verdacoin"}]),
        ],
    },
    {
        "author": "shock", "minutes_ago": 83, "link": None,
        "text": "❄️❄️ It SNOWED in Harrow this morning… in NOVEMBER 🤣🤣 so much for \"global warming\" 🥶 "
                "#climatehoax #justasking",
        "visual": {"style": "reel", "scene": "snow", "emoji": "🥶", "views": "847K",
                   "captions": ["SNOW in November ❄️❄️", "so where is the “warming”?? 🤔", "they LIED to you 🤥"]},
        "notes": [
            ("bridging", "One cold morning is weather; climate is the 30-year average. The Met Office record "
                         "shows Harrow's November mean temperature has risen by 1.4 °C since 1990, and November "
                         "snow fell in 11 of those years.",
             [{"kind": "link", "title": "Harrow station: November records", "url": "https://met-office.example/stations/harrow"}]),
            ("unhelpful", "Snow is nice though."),
        ],
    },
    {
        "author": "fenna", "minutes_ago": 97, "link": None,
        "text": "How to check a photo in 30 seconds 🔎 1️⃣ reverse image search 2️⃣ find the uncropped original "
                "3️⃣ check the date ✅ save for later!",
        "visual": {"style": "reel", "scene": "explainer", "emoji": "🔎", "views": "41K",
                   "captions": ["Check a photo in 30 seconds 🔎", "1. reverse image search", "2. find the uncropped original",
                                "3. check the DATE ✅"]},
        "notes": [],
    },
    {
        "author": "clips", "minutes_ago": 105, "link": None,
        "text": "😳😳 Verrik CAUGHT on camera: \"I don't care about pensioners\" … wait for it 👀 "
                "#exposed #Verrik #debate",
        "visual": {"style": "reel", "scene": "talking", "emoji": "🎤", "views": "1.1M", "stamp": "EXPOSED",
                   "captions": ["wait for it… 👀", "“I don't care about pensioners”", "he really said that 😳", "SHARE 🔁"]},
        "notes": [
            ("bridging", "In the full Canal Nord 7 recording the sentence is: \"I don't care about pensioners' "
                         "votes, I care about their heating bills.\" The clip stops after the fifth word.",
             [{"kind": "link", "title": "Debate transcripts 2026", "url": "https://canalnord7.example/debates/transcripts"}]),
            ("camp_a", "He said it. Stop making excuses for him."),
        ],
    },
    {
        "author": "truth", "minutes_ago": 118, "link": None,
        "text": "🔥🔥 BALLOT PAPERS BURNING behind Harrow town hall last night!!! Media = SILENT 🤐🤐 "
                "this is how they steal it. SHARE SHARE SHARE",
        "visual": {"style": "slop", "palette": "inferno", "emoji": "🔥", "extras": "🗳️📄🔥😡",
                   "top": "BALLOTS BURNING IN HARROW", "bottom": "THE MEDIA IS SILENT 🤐", "badge": "100% REAL"},
        "notes": [
            ("bridging", "The image is computer-generated and shows no real place. The fire service logged no "
                         "incident that night, and the ballot papers for this election have not been delivered yet.",
             [{"kind": "link", "title": "Ballot delivery schedule", "url": "https://electoral-board.example/calendar"}]),
            ("camp_b", "Even if this one is fake, it is exactly what they would do."),
        ],
    },
    {
        "author": "herring", "minutes_ago": 160, "link": None,
        "text": "Government to tax rain collected in garden barrels ☔💸 \"The clouds are public property,\" "
                "says minister.",
        "visual": {"style": "satire", "masthead": "The Harrow Herring",
                   "headline": "Government to tax rain collected in garden barrels", "emoji": "☔"},
        "notes": [
            ("bridging", "The Harrow Herring is a satire site: its footer reads \"none of this happened\". "
                         "No tax on rainwater exists or has been proposed."),
        ],
    },
    {
        "author": "juno", "minutes_ago": 172, "link": None,
        "text": "My aunt just sent me this 😳 is it true?? taking my own pen on Sunday just in case 🖊️",
        "visual": {"style": "chat", "group": "Family ❤️", "messages": [
            ("in", "⚠️ BRING YOUR OWN PEN to the polling station!! The pencils they give you can be ERASED "
                   "and your vote changed ✏️❌ Tell everyone!!", True),
            ("in", "Aunt Rilla: I knew it 😡", False),
            ("out", "wait is this real?? 😳", False)]},
        "notes": [
            ("bridging", "Electoral Board rules: a mark made with any pen or pencil is valid, and you may bring "
                         "your own. Ballot boxes are sealed and counted in front of observers from every party, "
                         "so a mark cannot be changed afterwards.",
             [{"kind": "link", "title": "Voting in person: what to bring", "url": "https://electoral-board.example/voting"}]),
        ],
    },
    {
        "author": "health", "minutes_ago": 215, "link": None,
        "text": "Flu vaccination is free for everyone over 65 from Monday, at any pharmacy. No appointment needed. 💉",
        "visual": {"style": "official", "org": "Ministry of Health", "domain": "health-ministry.example",
                   "colour": "#2a9d8f", "emoji": "💉"},
        "notes": [("unhelpful", "I heard garlic works better.")],
    },
    {
        "author": "shock", "minutes_ago": 225, "link": None,
        "text": "😱😱 Get your cash out NOW 🏃💸 banks are FREEZING withdrawals over 500 crowns from Monday!! "
                "They always tell us last 😡",
        "visual": {"style": "article", "masthead": "The Verdane Courrier", "domain": "verdane-courrier.example",
                   "headline": "Banks to freeze withdrawals over 500 crowns from Monday", "sticker": "😱"},
        "notes": [
            ("bridging", "No such measure exists: the Central Bank and the banking association both denied it "
                         "today. The screenshot imitates The Verdane Courier's layout, but the article is not "
                         "on the outlet's site or in its archive.",
             [{"kind": "link", "title": "Statement on withdrawal rumours", "url": "https://central-bank.example/statements/withdrawals"}]),
        ],
    },
    {
        "author": "memes_b", "minutes_ago": 255, "link": None,
        "text": "Next year they REPLACE history lessons with \"Horizon values\" classes 😡📚 our kids are not "
                "your experiment!! #handsoffourschools",
        "visual": {"style": "slop", "palette": "neon", "emoji": "📚", "extras": "🧠🚫😡",
                   "top": "HISTORY LESSONS: CANCELLED", "bottom": "“HORIZON VALUES” CLASS INSTEAD 😡",
                   "watermark": "@renewal_memes"},
        "notes": [
            ("bridging", "The curriculum published in September keeps history at three hours a week. The "
                         "\"civic values\" module is a one-hour pilot in 12 schools that replaces a study "
                         "period; both parties voted for it in the education committee.",
             [{"kind": "link", "title": "School curriculum 2026-2027", "url": "https://parliament.example/committees/education/curriculum"}]),
            ("camp_b", "Indoctrination always starts with one hour."),
        ],
    },
    {
        "author": "olrik", "minutes_ago": 275, "link": None,
        "text": "Look what this boy built out of plastic bottles 😍👏 so talented!! Why don't they show THIS "
                "on the news instead of politics",
        "visual": {"style": "slop", "palette": "heaven", "emoji": "🏰", "extras": "🧴👦♻️👏",
                   "top": "HE BUILT THIS FROM PLASTIC BOTTLES", "bottom": "BUT NOBODY WILL SHARE IT 😢"},
        "notes": [
            ("bridging", "A computer-generated image: no builder, place or date is given anywhere. It first "
                         "appeared on a page that sells followers."),
        ],
    },
    {
        "author": "memes_a", "minutes_ago": 305, "link": None,
        "text": "📊 NEW POLL: Soldane +15 with young voters!! 💅✨ it's giving LANDSLIDE. Verrik who?? "
                "#Soldane2026",
        "visual": {"style": "chart", "title": "SOLDANE +15 💅", "bars": [("Soldane", 57), ("Verrik", 42)],
                   "axis_min": 38, "emoji": "✨", "footer": "young voters, “poll”", "colour": "#ff4fa3", "unit": "%"},
        "notes": [
            ("bridging", "This was an open online vote on a student magazine's page with 312 clicks, where "
                         "anyone could vote several times. It is not a sampled poll, and no sampled poll "
                         "shows a 15-point gap among under-30s."),
        ],
    },
    {
        "author": "truth", "minutes_ago": 365, "link": None,
        "text": "🎧 LEAKED AUDIO: Soldane tells donors \"the election is already arranged\" 😱😱 listen "
                "before it's GONE ⏳ #leak #rigged",
        "visual": {"style": "reel", "scene": "audio", "emoji": "🎧", "views": "3.8M", "stamp": "LEAKED",
                   "captions": ["LEAKED donor dinner 🎧", "“the election is already arranged”", "listen before it is DELETED ⏳"]},
        "notes": [
            ("bridging", "Two audio labs consulted by Canal Nord 7 found the artefacts of a synthetic voice. "
                         "The \"donor dinner\" is dated to an evening when she was on a televised hospital "
                         "visit, and nobody has provided an original file.",
             [{"kind": "link", "title": "The 'donor dinner' audio, examined", "url": "https://canalnord7.example/news/donor-audio"}]),
            ("camp_a", "Obviously fake. Renewal is desperate."),
            ("camp_b", "Sounds exactly like her to me."),
        ],
    },
    {
        "author": "shock", "minutes_ago": 430, "link": None,
        "text": "🐋💔 The Ostrel wind farm has KILLED 300 whales and nobody talks about it 😡 "
                "\"green\" energy = dead oceans 🌊 #stopthewindfarm",
        "visual": {"style": "slop", "palette": "ocean", "emoji": "🐋", "extras": "💔🌊🌬️😢",
                   "top": "300 WHALES KILLED", "bottom": "BY “GREEN” WIND TURBINES 💔", "watermark": "@daily_shock_vd"},
        "notes": [
            ("bridging", "Three whale strandings were recorded on the Verdane coast this year, none of them "
                         "near Ostrel, where construction has not started. The figure of 300 is a ten-year "
                         "worldwide count with no link to wind farms.",
             [{"kind": "link", "title": "Marine strandings register 2026", "url": "https://coast-agency.example/strandings"}]),
            ("camp_b", "The wind lobby will deny everything, as always."),
        ],
    },
    {
        "author": "shock", "minutes_ago": 490, "link": None,
        "text": "😱 Singer Lyra Vance ARRESTED at Harrow airport?? 💔 fans in tears… full story 👉 link in bio "
                "🙏 #LyraVance #pray",
        "visual": {"style": "breaking", "emoji": "🎤", "headline": "LYRA VANCE “ARRESTED” AT AIRPORT?",
                   "ticker": "FANS IN TEARS  •  FULL STORY: LINK IN BIO  •  YOU WON'T BELIEVE WHY",
                   "clock": "03:50"},
        "notes": [
            ("bridging", "Lyra Vance performed in Ostrel last night and her management says she was not "
                         "arrested. The page behind the link shows advertising and no article."),
        ],
    },
]
