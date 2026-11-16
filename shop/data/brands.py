"""
Les 32 marques de montres réparties en 5 rangées pour le défilement continu.
"""

BRAND_ROWS = [
    {
        "duration": "70s",
        "reverse": False,
        "brands": [
            "Rolex",
            "Patek Philippe",
            "Audemars Piguet",
            "Richard Mille",
            "Vacheron Constantin",
            "Jaeger-LeCoultre",
            "Blancpain",
        ],
    },
    {
        "duration": "85s",
        "reverse": True,
        "brands": [
            "Breguet",
            "Omega",
            "Cartier",
            "TAG Heuer",
            "Longines",
            "Tudor",
            "Hublot",
        ],
    },
    {
        "duration": "75s",
        "reverse": False,
        "brands": [
            "Breitling",
            "IWC Schaffhausen",
            "Tissot",
            "Casio",
            "G-Shock",
            "Seiko",
        ],
    },
    {
        "duration": "90s",
        "reverse": True,
        "brands": [
            "Citizen",
            "Orient",
            "Swatch",
            "Timex",
            "Q&Q",
            "Skmei",
        ],
    },
    {
        "duration": "80s",
        "reverse": False,
        "brands": [
            "Fossil",
            "Armani Exchange",
            "Michael Kors",
            "Hugo Boss",
            "Tommy Hilfiger",
            "Guess",
        ],
    },
]

# Total brands count (32)
ALL_BRANDS = [b for row in BRAND_ROWS for b in row["brands"]]
