"""Stadium locations (lat, lon) for travel distance. Keyed by ESPN team id, with the years a team played elsewhere,
plus the neutral and international cities that have hosted games."""
from __future__ import annotations

import math

HOME = {
    "1": (33.755, -84.401), "2": (42.774, -78.787), "3": (41.862, -87.617), "4": (39.095, -84.516),
    "5": (41.506, -81.700), "6": (32.748, -97.093), "7": (39.744, -105.020), "8": (42.340, -83.046),
    "9": (44.501, -88.062), "10": (36.166, -86.771), "11": (39.760, -86.164), "12": (39.049, -94.484),
    "13": (36.091, -115.184), "14": (33.953, -118.339), "15": (25.958, -80.239), "16": (44.974, -93.258),
    "17": (42.091, -71.264), "18": (29.951, -90.081), "19": (40.813, -74.074), "20": (40.813, -74.074),
    "21": (39.901, -75.168), "22": (33.528, -112.263), "23": (40.447, -80.016), "24": (33.953, -118.339),
    "25": (37.403, -121.970), "26": (47.595, -122.332), "27": (27.976, -82.503), "28": (38.908, -76.864),
    "29": (35.226, -80.853), "30": (30.324, -81.637), "33": (39.278, -76.623), "34": (29.685, -95.411),
}
# (team id, last season there) -> location before the move
MOVED = {("14", 2015): (38.633, -90.188),   # Rams: St. Louis through 2015
         ("24", 2016): (32.783, -117.120),  # Chargers: San Diego through 2016
         ("13", 2019): (37.752, -122.201),  # Raiders: Oakland through 2019
         ("25", 2013): (37.714, -122.386)}  # 49ers: Candlestick Park through 2013
CITY = {
    "London": (51.556, -0.280), "Mexico City": (19.303, -99.150), "Toronto": (43.641, -79.389),
    "Munich": (48.219, 11.625), "Frankfurt": (50.069, 8.646), "Sao Paulo": (-23.545, -46.474),
    "São Paulo": (-23.545, -46.474), "Dublin": (53.335, -6.228), "Madrid": (40.453, -3.688),
    "Berlin": (52.515, 13.239), "Melbourne": (-37.821, 144.983), "Rio de Janeiro": (-22.912, -43.230),
    "New Orleans": HOME["18"], "Miami Gardens": HOME["15"], "Miami": HOME["15"], "Glendale": HOME["22"],
    "Houston": HOME["34"], "Atlanta": HOME["1"], "Minneapolis": HOME["16"], "Santa Clara": HOME["25"],
    "Indianapolis": HOME["11"], "Arlington": HOME["6"], "Tampa": HOME["27"], "Inglewood": HOME["14"],
    "Las Vegas": HOME["13"], "East Rutherford": HOME["19"], "Detroit": HOME["8"], "Jacksonville": HOME["30"],
    "Canton": (40.821, -81.398), "Honolulu": (21.373, -157.930), "Pasadena": (34.161, -118.168),
    "Ann Arbor": (42.266, -83.749), "Tempe": (33.426, -111.933), "Carson": (33.864, -118.261),
}


def home_loc(team: str, season: int):
    for (t, last), loc in MOVED.items():
        if t == team and season <= last:
            return loc
    return HOME.get(team)


def venue_loc(home: str, season: int, neutral: bool, city: str | None):
    if neutral and city and city in CITY:
        return CITY[city]
    return home_loc(home, season)


def miles(a, b) -> float:
    if not a or not b:
        return 0.0
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 3958.8 * 2 * math.asin(math.sqrt(h))
