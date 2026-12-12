"""
colorado_libraries.py: the goal on the site's progress bar, and more Colorado
library systems the analysis can recognize in a letter's letterhead.

The site's goal is to collect suspension letters from every public library
system (jurisdiction) in Colorado. The progress bar shows how many different
library systems have had at least one letter uploaded, out of GOAL.

How a letter is matched to a library: count_reasons.py looks for each name
below (lowercase) in the letter's text, and the first one found wins. A letter
from a library that isn't listed is counted as "unknown" and doesn't move the
progress bar, so add a library here (key, how it is shown, the names it goes by)
to have its letters recognized.
"""

# How many public library jurisdictions Colorado has. The Colorado State
# Library's 2025 Public Library Annual Report counted 110 reporting public
# libraries; other State Library pages give figures up to 115. Change this
# number if the official count changes.
GOAL = 110

# More Colorado library systems, beyond the eleven in the sample letters (those are in
# count_reasons.py). {key: (how it is shown on the site, [names it goes by, lowercase])}
# This list is not complete: libraries not listed here can be added the same way.
LIBRARIES = {
    "alamosa": ("Southern Peaks (Alamosa)", ["southern peaks public library", "alamosa public library"]),
    "basalt": ("Basalt Regional Library", ["basalt regional library"]),
    "berthoud": ("Berthoud Community Library", ["berthoud community library"]),
    "broomfield": ("Broomfield (Mamie Doud Eisenhower)", ["mamie doud eisenhower public library",
                                                          "broomfield public library"]),
    "buena_vista": ("Buena Vista Public Library", ["buena vista public library"]),
    "canon_city": ("Cañon City Public Library", ["cañon city public library", "canon city public library"]),
    "clear_creek": ("Clear Creek County Library", ["clear creek county library"]),
    "clearview": ("Clearview Library District (Windsor)", ["clearview library district", "clearview library"]),
    "cortez": ("Cortez Public Library", ["cortez public library"]),
    "delta": ("Delta County Libraries", ["delta county libraries", "delta county library"]),
    "dolores": ("Dolores Library District", ["dolores library district", "dolores public library"]),
    "durango": ("Durango Public Library", ["durango public library"]),
    "eagle_valley": ("Eagle Valley Library District", ["eagle valley library district"]),
    "east_morgan": ("East Morgan County Library (Brush)", ["east morgan county library"]),
    "elbert": ("Elbert County Library District", ["elbert county library district", "elbert county library"]),
    "estes_valley": ("Estes Valley Library", ["estes valley library", "estes valley public library"]),
    "fort_lupton": ("Fort Lupton Public & School Library", ["fort lupton public & school library",
                                                            "fort lupton public and school library"]),
    "fort_morgan": ("Fort Morgan Public Library", ["fort morgan public library"]),
    "garfield": ("Garfield County Libraries", ["garfield county libraries", "garfield county public library"]),
    "gilpin": ("Gilpin County Public Library", ["gilpin county public library"]),
    "grand": ("Grand County Library District", ["grand county library district", "grand county library"]),
    "gunnison": ("Gunnison County Library District", ["gunnison county library district", "gunnison county libraries"]),
    "high_plains": ("High Plains Library District (Weld)", ["high plains library district"]),
    "hinsdale": ("Hinsdale County Library District", ["hinsdale county library"]),
    "holyoke": ("Heginbotham Library (Holyoke)", ["heginbotham library"]),
    "lafayette": ("Lafayette Public Library", ["lafayette public library"]),
    "la_junta": ("Woodruff Memorial Library (La Junta)", ["woodruff memorial library"]),
    "lake_county": ("Lake County Public Library", ["lake county public library"]),
    "lamar": ("Lamar Public Library", ["lamar public library"]),
    "limon": ("Limon Memorial Library", ["limon memorial library"]),
    "loveland": ("Loveland Public Library", ["loveland public library"]),
    "meeker": ("Meeker Regional Library District", ["meeker regional library"]),
    "mesa": ("Mesa County Libraries", ["mesa county libraries", "mesa county public library"]),
    "moffat": ("Moffat County Libraries", ["moffat county libraries", "moffat county library"]),
    "montrose": ("Montrose Regional Library District", ["montrose regional library"]),
    "nederland": ("Nederland Community Library", ["nederland community library"]),
    "ouray": ("Ouray Public Library", ["ouray public library"]),
    "pikes_peak": ("Pikes Peak Library District", ["pikes peak library district"]),
    "pitkin": ("Pitkin County Library", ["pitkin county library"]),
    "poudre": ("Poudre River Public Library District", ["poudre river public library", "poudre libraries"]),
    "pine_river": ("Pine River Library (Bayfield)", ["pine river library"]),
    "pueblo": ("Pueblo City-County Library District", ["pueblo city-county library"]),
    "rampart": ("Rampart Library District (Woodland Park)", ["rampart library district"]),
    "rangely": ("Rangely Regional Library", ["rangely regional library"]),
    "ridgway": ("Ridgway Library District", ["ridgway library district", "ridgway public library"]),
    "rocky_ford": ("Rocky Ford Public Library", ["rocky ford public library"]),
    "salida": ("Salida Regional Library", ["salida regional library"]),
    "security": ("Security Public Library", ["security public library"]),
    "silverton": ("Silverton Public Library", ["silverton public library"]),
    "spanish_peaks": ("Spanish Peaks Library District (Walsenburg)", ["spanish peaks library district"]),
    "steamboat": ("Bud Werner Memorial Library (Steamboat)", ["bud werner memorial library",
                                                              "east routt library district"]),
    "sterling": ("Sterling Public Library", ["sterling public library"]),
    "summit": ("Summit County Libraries", ["summit county libraries", "summit county library"]),
    "telluride": ("Wilkinson Public Library (Telluride)", ["wilkinson public library"]),
    "upper_san_juan": ("Upper San Juan Library District (Pagosa)", ["upper san juan library district",
                                                                    "ruby m. sisson memorial library"]),
    "vail": ("Vail Public Library", ["vail public library"]),
}
