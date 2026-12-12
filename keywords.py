"""
keywords.py: the reasons count_reasons.py counts, and the words for each one.
Keep this file in the same folder as count_reasons.py.

Built from the Arapahoe Library District Patron Code of Conduct (revised
January 2019) and the wording in Arapahoe's suspension and ban letters: one
group for each prohibited behavior, in the code's order, plus the everyday
words staff use. The last eight groups are common reasons in letters that the
code doesn't list as separate rules; delete any you don't want counted. Words
taken from the Southglenn letters follow a "# From the Southglenn letters" line,
and the Oct 15 additions follow an "# Added Oct 15" line.

How a keyword matches (capital letters and line breaks don't matter):
    hit              that exact word only: hit, but not hitch or white
    threat*          any ending: threat, threats, threatened, threatening
    lowered * pants  a * standing alone is any one word: lowered your pants
A letter counts once for a reason however many of its keywords appear, and one
letter can count toward several reasons.

Many letters name the full policy's category for what happened ("Your actions
constitute Verbal Abuse and Disorderly Conduct"), so the category names are
keywords too. Swear words written with asterisks (f***, b****) can't be typed
here, because * means "any ending". Instead, count_reasons.py adds the word
"censored" after each one, and "censored" is listed under language/gestures.

Words with more than one meaning appear only inside phrases. "Following"
starts many sentences ("Following this incident..."), "odor" is usually
alcohol or marijuana, "impaired" also describes visually impaired patrons, and
"smoky" is a branch name (Smoky Hill), so the lists use phrases like "followed
her", "body odor", "appeared impaired", and exact forms like "smoking".

Keyword matching can't read meaning. "You did not threaten anyone" still counts
as threats, and a book title like To Kill a Mockingbird counts as one too. The
CSV shows the words each letter matched, so spot-check a sample of letters.
"""

KEYWORDS = {
    # ---- Code: "Possession or use of alcohol or illegal drugs or being under their influence"
    # A letter citing the policy category "Alcohol/Drugs/Intoxication" counts toward all
    # three of the next groups.
    "alcohol": [
        "alcohol*", "drunk*", "inebriat*", "tipsy", "beer*", "liquor*", "booze*", "wine",
        "wines", "vodka", "whiskey", "whisky", "tequila", "hard seltzer*",
        "open container*", "fireball", "four loko", "steel reserve", "bud light",
        "twisted tea", "white claw", "mike's hard", "flask*",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "rum", "brandy", "schnapps", "mezcal", "moonshine", "hard liquor", "hungover",
        "hangover", "smelled strongly of alcohol",
    ],
    "drugs": [
        "drug*", "narcotic*", "illegal substance*", "illicit*", "controlled substance*",
        "unknown substance*", "suspicious substance*", "white powder*", "substance use",
        "substance abuse", "fentanyl", "fetty", "heroin", "meth", "methamphetamine*",
        "cocaine", "crack pipe*", "opioid*", "opiate*", "oxycodone", "oxycontin", "oxy",
        "percocet*", "xanax", "benzos", "lsd", "ecstasy", "mdma", "shrooms", "psilocybin",
        "ketamine", "pcp", "k2", "bath salts", "kratom", "xylazine", "tranq",
        "paraphernalia", "syringe*", "needle", "needles", "hypodermic*", "tourniquet*",
        "glass pipe*", "meth pipe*", "foil", "tinfoil", "tin foil", "baggie*", "injecting",
        "snorting", "snorted a", "shooting up", "overdos*", "narcan", "naloxone",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "crack cocaine", "smoking crack", "spice", "methadone", "suboxone",
        "adderall", "gabapentin", "benzodiazepine*", "barbiturate*", "hallucinogen*",
        "inhalant*", "huffing", "whippets", "nitrous", "dope", "fent", "burnt foil",
        "foil residue", "track marks", "rolled-up bill", "rolled up bill",
        "rolled-up dollar", "prescription pills", "someone else's prescription",
        "selling pills", "pill press*", "drug deal*", "dealing drugs", "residue",
        "high on drugs", "high on meth", "high on something",
    ],
    "intoxication": [
        "intoxicat*", "under * influence", "appeared impaired", "appeared to be impaired",
        "seemed impaired", "seemed to be impaired", "visibly impaired",
        "signs of impairment", "slurred", "slurring", "stumbl*", "unsteady", "off balance",
        "lost * balance", "losing * balance", "glassy-eyed", "glassy eyes",
        "bloodshot", "pinpoint pupils", "dilated pupils", "nodding out", "passed out in",
        "passed out on", "appeared high", "appeared to be high", "seemed high",
        "seemed to be high", "getting high", "got high", "swaying", "could barely stand",
        "barely able to stand", "unable to stand",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "stagger*", "wobbling", "falling down", "fell down", "buzzed", "barely conscious",
        "odor of alcohol", "smell of alcohol", "alcohol on your breath", "unable to walk",
        "could not stand", "could not walk",
    ],
    # ---- Code: "Possession or use of medical or recreational marijuana is not allowed on
    #      library property."
    "marijuana": [
        "marijuana", "marihuana", "cannabis", "weed", "thc", "edibles", "smoking a joint",
        "smoked a joint", "rolling a joint", "rolled a joint", "lit a joint",
        "lighting a joint", "rolling joints", "smoking joints", "blunts", "smoking a blunt",
        "smoked a blunt", "bong", "bongs", "dab pen*", "dabbing", "dab rig*", "kush",
        "dispensary", "dispensaries", "reefer", "ganja", "smoking pot", "smoked pot",
        "pot smoke",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "pre-roll*", "spliff*", "hash", "hashish", "doobie*", "roach clip*", "thc cart*",
        "thc vape*", "smell of weed", "odor of marijuana", "smell of marijuana", "420",
    ],
    # ---- Code: "Smoking, use of electronic smoking devices, or use of tobacco products in the
    #      library"
    "smoking/vaping": [
        "smoke", "smokes", "smoked", "smoking", "smoker", "smokers", "cigarette*", "cigar",
        "cigars", "cigarillo*", "tobacco", "nicotine", "vape*", "vaping", "vaporizer*",
        "e-cig*", "ecig*", "e cig*", "electronic cigarette*", "electronic smoking", "juul*",
        "hookah*", "snuff", "rolling papers",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "lighting up", "lit up a", "cigs", "cig", "cigarette butts", "chewing tobacco",
        "zyn", "nicotine pouch*", "puff bar*", "disposable vape*", "secondhand smoke",
    ],
    # ---- Code: "Disrupting the normal flow of library operations or interfering with the use
    #      and enjoyment of the library by others"
    "disruption": [
        "disrupt*", "disturb*", "interfer*", "obstruct*", "blocking", "commotion",
        "caused a scene", "causing a scene", "made a scene", "making a scene", "outburst*",
        "tantrum*", "unruly", "rowdy", "rowdiness", "horseplay", "roughhousing", "chasing",
        "erratic*", "argu*", "fire alarm*", "pulled the alarm",
        # From the Southglenn letters
        "disorderly", "hinder*", "hindrance", "library operations",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "chaos", "chaotic", "ruckus", "uproar", "mayhem", "agitated", "prank*",
        "false emergenc*", "fake emergenc*", "false report*", "falsely report*", "swatting",
        "fake call*", "cut in line", "cutting in line", "blocked the entrance",
        "blocked * entrance", "blocked * doorway", "blocked * aisle*", "blocked * path",
        "throwing items", "throwing objects", "threw items", "threw objects",
        "running through the", "running around the", "ran through the", "heated exchange",
        "heated argument", "you confronted", "confronted staff", "confronting staff",
        "confronted a staff", "confronting a staff",
    ],
    # ---- Code: "Using another person's library card or identifying information"
    "another's card/ID": [
        "another * card", "another * library card", "*'s card", "*'s library card",
        "another's card", "another's library card", "someone else's card",
        "someone else's library card", "somebody else's card", "card belonging to",
        "card that belongs to", "card that does not belong", "card that doesn't belong",
        "card that was not yours", "card that wasn't yours", "not your card",
        "not your own card", "stolen card", "stolen library card", "someone else's account",
        "another * account", "another's account", "identifying information",
        "someone else's information", "another * information",
        "another * identifying information", "identity theft", "stolen identity",
        "impersonat*", "posing as", "false name*", "fake name*", "fake id*",
        "false identification", "fraud*",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "multiple library cards", "multiple cards", "alias", "aliases",
        "under a different name", "under another name", "different name and account",
        "false account*", "fake account*", "someone else's id", "another person's id",
        "borrowed card", "card sharing", "shared card", "lent * card", "loaned * card",
    ],
    # ---- Code: "Inappropriate activities such as loud social interaction, bathing, shaving,
    #      washing clothes, sleeping, gambling, betting or wagering"
    "loud behavior": [
        "loud*", "noise*", "noisy", "yell", "yells", "yelled", "yelling", "shout*",
        "scream*", "holler*", "raised * voice", "raising * voice", "raise * voice",
        "boisterous", "banging", "banged on", "slamming", "slammed", "playing music",
        "played music", "without headphones", "without earphones", "without earbuds",
        "speakerphone", "on speaker", "bluetooth speaker*", "portable speaker*",
        "quiet down", "lower * voice", "voice down",
        # From the Southglenn letters
        "lower * volume", "turn down * volume", "turn * volume down", "volume down",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "excessive volume", "the volume of your", "blasting", "boombox", "barking", "howl*",
        "stomping", "pounding on", "bang on", "banged * door*", "whooping", "hooting",
        "speaker phone",
    ],
    "bathing/grooming": [
        "bathing", "bathe", "bathed", "bathes", "sponge bath*", "bird bath*", "shower*",
        "shaving", "shave", "shaved", "shaves", "washing clothes", "washing * clothes",
        "washed * clothes", "washing * clothing", "laundry", "drying clothes",
        "drying * clothes", "hanging * clothes", "wash* yourself", "wash* himself",
        "wash* herself", "wash* themselves", "wash* themself", "clean* yourself",
        "clean* himself", "clean* herself", "clean* themselves", "clean* themself",
        "wash* * hair", "wash* * feet", "wash* * body", "brush* * teeth", "cutting * hair",
        "cut * hair", "haircut*", "trimming * nails", "clipping * nails", "nail clipp*",
        "personal grooming", "washing up in", "washed up in", "changing clothes",
        "chang* * clothes",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "flossing", "deodorant", "soaking * feet", "trimming * beard", "dyeing * hair",
        "dying * hair", "painting * nails", "toenail*", "plucking", "tweezing",
        "sink bath*", "bathing in", "rinsing off", "rinsed off",
    ],
    "sleeping": [
        "sleep*", "asleep", "slept", "nap", "naps", "napped", "napping", "doze", "dozed",
        "dozes", "dozing", "snore", "snores", "snored", "snoring", "nodding off",
        "nodded off", "lying down", "laying down", "lay down", "laid down", "lying on",
        "laying on", "lying across", "laying across", "stretched out", "eyes closed",
        "head down", "wake you", "woke you", "waking you", "wake * up", "woke * up",
        "waking * up", "wake up", "woke up", "awake", "awaken*",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "snooz*", "slumped over", "curled up", "sprawled", "fell asleep", "sound asleep",
        "resting * eyes", "unresponsive",
    ],
    "gambling": [
        "gambl*", "bet", "bets", "betting", "wager*", "dice", "craps", "poker",
        "card game*", "playing cards", "slot machine*", "casino*", "lottery",
        "playing * for money", "game* for money",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "blackjack", "roulette", "scratch-off*", "scratch ticket*", "bookie*", "bookmaking",
        "booking activities", "betting app*", "sports bet*", "online gambling",
    ],
    # ---- Code: "Misuse of computers including illegal activities and publicly viewing
    #      sexually explicit or pornographic materials"
    "explicit material": [
        "porn*", "sexually explicit", "explicit image*", "explicit material*",
        "explicit content", "explicit video*", "explicit photo*", "explicit picture*",
        "explicit website*", "explicit site*", "obscene image*", "obscene material*",
        "obscene content", "obscene video*", "obscene photo*", "obscene picture*",
        "obscene website*", "obscene site*", "nude image*", "nude photo*", "nude picture*",
        "nude video*", "nudes", "naked image*", "naked photo*", "naked picture*",
        "naked video*", "naked women", "naked men", "adult content", "adult website*",
        "adult site*", "adult video*", "adult material*", "adult film*", "x-rated", "xxx",
        "erotic*", "hentai", "onlyfans", "inappropriate image*", "inappropriate website*",
        "inappropriate site*", "inappropriate content", "inappropriate material*",
        "inappropriate video*", "inappropriate photo*", "inappropriate picture*",
        "sexual image*", "sexual content", "sexual video*", "sexual material*",
        "sex video*", "sex site*", "sex website*",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "sexually graphic", "graphic sexual", "smut", "fetish*", "nsfw", "lewd image*",
        "lewd video*", "lewd content", "lewd material*", "pornographic material*",
        "explicit sexual", "nude content", "nudity on * screen", "x rated",
    ],
    "computer misuse": [
        "computer misuse", "misuse of computer*", "misuse of the computer*",
        "misuse of * computer*", "misuse of library technology", "acceptable use", "hack*",
        "unplug*", "tamper* with * computer*", "install* software", "installing * software",
        "malware", "spyware", "keylogger*", "piracy", "pirated", "pirating", "torrenting",
        "torrent file*", "torrent site*", "bittorrent", "illegal download*",
        "illegally download*", "illegal activit*", "time limit*", "guest pass*",
        "multiple accounts", "monopoliz* * computer*", "monopoliz* computer*", "bypass* * filter*", "bypass* filter*",
        "bypass* * restriction*", "bypass* * block*", "bypass* * time limit*",
        "bypass* * * time limit*", "vpn", "content filter*", "internet filter*",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "phishing", "dark web", "counterfeit*", "printing money", "printed money",
        "reset * computer*", "admin password*", "bypass* * security", "scam", "scams", "scammed", "scamming", "scammer*",
        "another patron's session", "logged into another", "logged in as",
    ],
    # ---- Code: "Inappropriate attire or poor hygiene"
    "attire/exposure": [
        "attire", "inappropriately dressed", "improperly dressed", "inappropriate clothing",
        "dress code", "shirtless", "no shirt", "without * shirt", "took off * shirt*",
        "taking off * shirt*", "removed * shirt*", "removing * shirt*", "barefoot",
        "bare feet", "no shoes", "without shoes", "without * shoes", "topless", "pantsless",
        "bare-chested", "bare chested", "in * underwear", "not wearing a shirt",
        "not wearing * shirt", "not wearing shoes", "not wearing * shoes",
        "not wearing pants", "not wearing * pants", "undress*", "were naked", "was naked",
        "completely naked", "partially naked", "fully naked", "half naked", "half-naked",
        "were nude", "was nude", "completely nude", "partially nude", "fully nude",
        "in the nude", "public nudity", "pants down", "pants were down", "lowered * pants",
        "pulled down * pants", "pulled * pants down", "dropped * pants", "lowered * shorts",
        "pulled down * shorts", "lowered * trousers", "buttocks", "expos* * butt",
        "expos* * backside", "expos* * body", "expos* * chest", "expos* * underwear",
        "mooned", "mooning",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "sagging", "swimsuit", "bikini", "without pants", "without * pants", "no pants",
        "pulling down * pants", "pulling * pants down", "dropping * pants",
        "lowering * pants", "see-through", "only a towel", "in a towel",
        "exposed * buttocks", "exposing * buttocks", "bare buttocks", "lack of clothing",
    ],
    "hygiene/odor": [
        "poor hygiene", "personal hygiene", "your hygiene", "lack of hygiene",
        "hygiene issue*", "hygiene problem*", "hygiene concern*", "unhygienic", "unsanitary", "unclean", "body odor*", "body odour*",
        "your odor", "his odor", "her odor", "their odor", "foul odor*", "offensive odor*",
        "unpleasant odor*", "odor of urine", "odor of feces", "smell of urine",
        "smelled of urine", "smelling of urine", "urine odor", "urine smell",
        "smell of feces", "smelled of feces", "odor complaint*", "complaints about * odor",
        "stench", "stink*", "malodor*", "soiled", "urine-soaked", "urine soaked",
        "incontinen*", "lice", "bed bug*", "bedbug*", "scabies", "fleas", "infestation*",
        "open sore*", "open wound*", "odor emanating", "smell emanating",
        "odor coming from you", "smell coming from you", "odor from your",
        "smell from your",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "unwashed", "filthy", "foul smell*", "bad smell*", "infested", "bugs crawling",
        "contagious", "bleeding on", "sanitary risk", "health risk", "health hazard*",
        "sanitation",
    ],
    # ---- Code: "Theft or other attempts to convert library property to personal use"
    "theft": [
        "theft*", "thief", "thieves", "steal*", "stole", "stolen", "shoplift*", "larceny",
        "pilfer*", "pocketed", "robbed", "robbery", "robberies", "robbing", "robber",
        "robbers", "burglar*", "snatch*", "unchecked item*", "unchecked material*",
        "unchecked book*", "unchecked dvd*", "without checking * out", "without check* out",
        "personal use", "convert * property", "concealed * in your",
        "concealed * * in your", "concealing * in your", "concealing * * in your",
        "hid * in your", "hid * * in your", "hiding * in your", "hiding * * in your",
        "concealed items", "concealing items", "security gate*",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "pickpocket*", "swiped", "walked out with", "left with library",
        "took another patron's", "took a patron's", "took a staff member's",
        "taking another patron's", "set off the security", "security sensor*",
        "stuffed * into * bag", "stuffed * in * bag", "loot*", "embezzl*",
        "taking * without permission", "took * without permission", "without paying",
        "removed * security", "removing * security", "security tag*", "security case*",
        "empty case*",
    ],
    # ---- Code: "Language or gestures that are intimidating or obscene or demonstrate a lack
    #      of civility"
    "language/gestures": [
        "intimidat*", "obscenit*", "obscene language", "obscene gesture*",
        "obscene * gesture*", "obscene comment*", "obscene remark*", "obscene word*",
        "incivility", "uncivil", "lack of civility", "profan*", "expletive*", "vulgar*",
        "cuss*", "curse word*", "curse at", "cursed", "cursing", "swear*", "swore",
        "foul language", "offensive language", "abusive language", "bad language",
        "inappropriate language", "derogatory", "slur", "slurs", "n-word", "n word",
        "f-word", "f word", "f-bomb*", "name-calling", "name calling", "called * names",
        "insult*", "rude*", "disrespect*", "belligeren*", "hostil*", "berat*", "demean",
        "demeaned", "demeaning", "degrading", "taunt*", "mocked", "mocking", "mockery",
        "ridicule", "ridiculed", "ridiculing", "heckl*", "jeer*", "middle finger",
        "the finger", "flipped * off", "flipping * off", "flipped off", "verbal abuse",
        "verbally abus*", "verbal harass*", "verbally harass*", "verbal assault*",
        "verbally assault*", "verbally aggressive", "verbal aggression",
        "verbal altercation*", "verbal confrontation*", "confrontational", "yelled at",
        "yelling at", "screamed at", "screaming at", "shouted at", "shouting at",
        "hollered at", "raised * voice at", "glared at", "glaring at", "got in * face",
        "getting in * face", "get in * face", "stood over", "clenched fist*",
        "clenched * fist*", "balled * fist*", "racist*", "racially", "homophobic",
        "transphobic", "sexist", "antisemit*", "anti-semit*", "hate speech", "hateful",
        "bigot*", "bitch*", "fuck*", "motherf*", "shit*", "asshole*", "ass", "dumbass",
        "jackass", "smartass", "bastard*", "goddamn*", "damn", "cunt*", "whore*", "slut*",
        "retard", "retarded", "idiot*", "stupid", "moron*", "piss off", "shut up",
        "go to hell", "screw you",
        # From the Southglenn letters
        "censored", "hate you", "aggressive manner", "aggressive tone",
        "aggressive language", "aggressive gesture*", "aggressive way",
        "aggressively approach*", "approached * aggressively", "abusive conduct",
        "abusive behavior", "abusive behaviour", "abusive manner", "abusive remark*",
        "abusive comment*", "abusive statement*", "abusive toward*", "abusive to",
        "offensive remark*", "offensive comment*", "offensive statement*",
        "inappropriate remark*", "inappropriate comment*", "inappropriate statement*",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "racial remark*", "racial comment*", "racial epithet*", "epithet*", "ethnic slur*",
        "xenophobic", "go back to where", "go back to your country", "made fun of",
        "making fun of", "belittl*", "condescending", "disparag*", "accusatory", "f-ing",
        "effing", "spewing", "verbal outburst*", "verbal attack*", "verbally attack*",
        "dumb", "fat", "ugly", "loser", "freak", "dickhead", "prick", "douche*", "skank",
        "twat", "hoe", "screamed obscenities", "shouted obscenities", "yelled obscenities",
        "obscenities", "laughing at staff", "laughing at her", "laughing at him",
        "laughing at them",
    ],
    # ---- Code: "Violent behavior or any form of unwanted touching or other contact"
    "violence/touching": [
        "violent behavior", "violent behaviour", "violently", "became violent",
        "got violent", "physical violence", "act of violence", "acts of violence",
        "violent act*", "violent outburst*", "violent manner", "violent altercation*",
        "physical altercation*", "physically aggressive", "physical aggression",
        "physically abus*", "physical abuse", "assault*", "attacked", "attacking",
        "attacker*", "hit", "hits", "hitting", "punch*", "kick* her", "kick* him",
        "kick* them", "kick* a", "kick* another", "kick* staff", "kick* you",
        "kick* * in the", "slap*", "shove", "shoved", "shoves", "shoving", "push* her",
        "push* him", "push* them", "push* staff", "push* a staff", "push* a patron",
        "push* another", "push* you", "push* past", "push* * aside", "grabbed her",
        "grabbed him", "grabbed them", "grabbed * arm", "grabbed * by", "grabbing her",
        "grabbing him", "grab* staff", "grab* a staff", "grab* another patron*",
        "grab* another person", "grab* another woman", "grab* another man",
        "grab* another child", "grab* a patron", "chok*", "strangl*", "headlock*",
        "head-butt*", "headbutt*", "tackl*", "wrestl*", "brawl*", "fight*", "fistfight*",
        "fist fight*", "scuffle*", "struck her", "struck him", "struck them", "struck a",
        "struck another", "struck staff", "struck you", "stabbed", "stabbing", "bit her",
        "bit him", "bit them", "bit a", "bit another", "biting", "poked another", "poked a", "poked her",
        "poked him", "poking another", "poking her", "poking him", "spit at", "spat at",
        "spitting at", "spit in * face", "spat in * face", "spit on her", "spit on him",
        "spat on her", "spat on him", "threw * at", "threw * * at", "throwing * at",
        "throwing * * at", "thrown at", "injur*", "beat * up", "beating", "beat her",
        "beat him", "body slam*", "elbowed", "swung at", "swinging at", "took a swing",
        "swung * fist*", "unwanted touch*", "unwanted contact", "unwanted physical contact",
        "unwelcome touch*", "physical contact", "touch* her", "touch* him", "touch* them",
        "touch* another", "touch* staff", "touch* a staff", "touch* a patron",
        "touch* a child", "touch* * arm", "touch* * shoulder", "touch* * hair",
        "touch* * leg", "touch* * face",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "striking another", "striking a", "striking her", "striking him", "striking them",
        "striking staff", "lunged at", "lunged toward", "lunging at", "lunging toward",
        "charged at", "charged toward", "charging at", "charging toward", "pinching",
        "pinched", "scratching her", "scratching him", "scratched her", "scratched him",
        "scratched another", "scratching another", "pulled * hair", "pulling * hair",
        "yanked", "yanking", "knocked her", "knocked him", "knocked them",
        "knocked another", "knocked a patron", "knocked a staff", "tripped her",
        "tripped him", "tripped another", "body checked", "shoulder checked",
        "spit on another", "spat on another", "smacked", "jabbed", "kneed", "stomped on",
        "physically harmed", "caused injury", "bloodied", "grabbed * wrist",
        "grabbed * hand", "grabbed * hair", "grabbed * neck", "grabbed * shirt",
        "grabbed * collar", "dragged her", "dragged him", "dragged another", "dragging her",
        "dragging him", "threw * toward", "throwing * toward", "threw * towards",
        "throwing * towards", "physically restrain*", "pinned * down", "pinned * against",
        "headlocked", "sucker punch*", "brawled",
    ],
    # ---- Code: "Destroying or vandalizing library property or threatening to damage property"
    "vandalism": [
        "vandal*", "destroy*", "destruct*", "damag*", "defac*", "graffiti", "tagging",
        "tagged", "spray paint*", "spray-paint*", "carved", "carving", "smash*", "shatter*",
        "mutilat*", "slashed", "slashing", "tamper*", "tore up", "tearing up", "ripped up",
        "ripping up", "tore * pages", "ripped * pages", "tearing * pages",
        "ripping * pages", "tore pages", "ripped pages", "clogged", "clogging", "flooded",
        "flooding", "kicked * door", "punched * wall", "punched a hole", "broke * window*",
        "broke * door*", "broke * computer*", "broke * monitor*", "broke * keyboard*",
        "broke * chair*", "broke * table*", "broke * glass", "kicked in * door",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "dented", "denting", "knocked over", "kicked over", "tipped over", "overturned",
        "flipped over", "tore down", "ripped down", "pulled down * sign*", "ripped * from",
        "torn off", "tore off", "ripped off", "keyed", "etched", "scratched * into",
        "scratching * into", "wrote on the", "writing on the", "drew on the",
        "drawing on the", "marker on", "sharpie", "irreparabl*", "beyond repair",
        "repair cost*", "cost of repair*", "replacement cost*", "restitution",
        "broke * screen*", "broke * sign*", "broke * display*", "broke * printer*",
        "broke * lock*", "broke * mirror*", "broken window*", "shattering", "ruined",
        "ruining", "defaced", "property destruction", "cracked * screen*", "cracked the",
        "cracking the", "cracking it", "cracked it",
    ],
    # ---- Code: "Engaging in any action that is sexually inappropriate or offensive"
    "sexual conduct": [
        "sexually inappropriate", "sexually offensive", "sexual misconduct", "sexual act*",
        "sexual activit*", "sexual behavior*", "sexual behaviour*", "sexual contact",
        "sexual comment*", "sexual remark*", "sexual gesture*", "sexual advance*",
        "sexual harass*", "sexually harass*", "sexual assault*", "sexually assault*",
        "sexual nature", "sexually suggestive", "sexualiz*", "sexual favor*", "sex act*",
        "having sex", "had sex", "engaged in sex", "oral sex", "intercourse",
        "sex offender*", "rape", "raped", "raping", "molest*", "masturbat*", "fondle",
        "fondled", "fondling", "grop*", "lewd*", "lascivious*", "indecen*",
        "expos* yourself", "expos* himself", "expos* herself", "expos* themselves",
        "expos* themself", "expos* * private*", "genital*", "penis", "vagina*",
        "private parts", "erection", "sexually aroused", "voyeur*", "peeping", "upskirt*",
        "under * stall*", "over * stall*", "propositioned", "propositioning", "prostitution", "solicit* a prostitute", "as a prostitute",
        "solicited sex", "soliciting sex", "making out", "public display* of affection",
        "kissed", "kissing", "touch* yourself", "touch* himself", "touch* herself",
        "touch* themselves", "touch* * inappropriately", "inappropriately touch*",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "thrusting * hips", "thrust* * hips", "humping", "grinding on", "pelvic thrust*",
        "touching * crotch", "grabbed * crotch", "grabbing * crotch", "rubbing * crotch",
        "rubbing himself", "rubbing yourself", "rubbing herself", "sexually touched",
        "grabbed * breast*", "touched * breast*", "sex toy*", "condom", "condoms", "catcall*",
        "wolf whistl*", "kissing noises", "sexual noises", "solicited * for sex",
        "asked * for sex", "offered * money for sex", "pay * for sex", "sexting",
        "unsolicited * photo*", "flashed her", "flashed him", "flashed patrons",
        "flashed staff", "flashing patrons", "flashing staff", "exposing yourself",
        "exposing himself", "exposing herself", "lewdly", "obscene exposure",
        "sexual gestures", "obscene sexual",
    ],
    # ---- Code: "Communicating a threat of harm to any person or property"
    "threats": [
        "threat*", "menac*", "kill", "kills", "killed", "killing", "murder*", "shoot you",
        "shoot her", "shoot him", "shoot them", "shoot everyone", "shoot everybody",
        "shoot staff", "shoot people", "shoot someone", "shoot somebody", "shoot the place",
        "shoot this place", "shoot up the library", "shoot up this library",
        "shoot up the place", "shoot up this place", "shoot up the branch", "mass shooting",
        "school shooting", "a bomb", "the bomb", "bomb threat*", "bombs", "bombing*",
        "bombed", "pipe bomb*", "blow up the", "blow up this", "blow this place up",
        "blow the place up", "hurt you", "hurt her", "hurt him", "hurt them", "hurt staff",
        "hurt someone", "hurt somebody", "hurt people", "hurt everyone", "harm you",
        "harm her", "harm him", "harm them", "harm staff", "harm someone", "harm people",
        "harm others", "stab you", "stab her", "stab him", "stab them", "stab someone",
        "stab staff", "stab people", "wait for * outside", "waiting for * outside",
        "wait for * in the parking lot", "waiting for * in the parking lot",
        "know where * live*", "find out where * live*", "watch your back", "you'll regret",
        "you will regret", "you'll be sorry", "you will be sorry", "see what happens",
        "come after you", "come after her", "come after him", "come after them",
        "come after staff", "coming after you", "coming after her", "coming after him",
        "coming after them", "get even", "you'll pay for this", "you will pay for this",
        "gonna pay for this", "going to pay for this", "make you pay",
        "come back with a gun", "come back with a weapon", "come back with a knife",
        "come back and shoot", "come back and kill", "come back and hurt",
        "be back with a gun", "terroriz*", "terrorist*", "terrorism", "massacre*",
        "retaliat*",
        # From the Southglenn letters
        "wish* harm", "wish* * harm", "harm upon", "wish* * dead", "wish* * were dead",
        "wish* * death", "hope * die", "hope * dies", "drop dead", "go die", "feared for",
        "fearing for", "in fear", "fearful", "felt unsafe", "feel unsafe", "feeling unsafe",
        "for their safety", "request* an escort", "secure the building",
        "secured the building", "lockdown", "locked down", "lock down",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "knock * out", "knock * ass out", "beat you", "beat your", "whoop * ass",
        "kick your ass", "kick * ass", "i'll get you", "get you back", "regret it",
        "you're dead", "you are dead", "dead meat", "end you", "fight you", "fight me",
        "meet me outside", "catch you outside", "see you outside",
        "pull up on", "my homies", "my boys will", "send someone", "burn * down",
        "burn the library", "shooter", "active shooter", "slit", "cut you", "break your",
        "break * neck", "snap * neck", "hunt * down", "track * down", "doxx*", "dox",
        "intimidating statement*", "threatening statement*", "threatening gesture*",
        "threatening manner", "afraid for * safety", "physical harm", "bodily harm",
    ],
    # ---- Code: "The open carry [and] The concealed carry of a knife, firearm or other object
    #      that could be used as a weapon"
    "weapons": [
        "weapon*", "firearm*", "gun", "guns", "gunfire", "gunpoint", "handgun*", "pistol*",
        "rifle", "rifles", "revolver*", "shotgun*", "ammunition", "ammo", "bullet",
        "bullets", "holster*", "taser*", "pepper spray", "bear spray", "mace",
        "brass knuckle*", "knife", "knives", "pocketknife", "pocket knife", "switchblade*",
        "box cutter*", "boxcutter*", "blade*", "machete*", "dagger*", "sword*",
        "baseball bat*", "crowbar*", "hammer", "hatchet*", "axe", "nunchuck*", "nunchaku*",
        "throwing star*", "brandish*", "armed with", "concealed carry", "open carry",
        "sharp object*", "blunt object*", "explosives", "explosive device*",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "glock*", "ar-15", "ak-47", "airsoft", "pellet gun*", "bb gun*", "nightstick*",
        "baton*", "metal pipe", "lead pipe", "tire iron", "katana*", "bowie", "shank",
        "shiv", "as a weapon", "makeshift weapon", "carry permit", "gun permit",
        "plow stake", "a bat", "with a bat", "loaded gun", "loaded firearm",
    ],
    # ==== Not separate rules in ALD's code, but common reasons in suspension letters ====
    "harassment/stalking": [
        "harass*", "stalk*", "cyberstalk*", "cyberbull*", "bully", "bullying", "bullied",
        "bullies", "followed her", "followed him", "followed them", "followed a patron",
        "followed a staff", "followed a woman", "followed a man", "followed a child",
        "followed a girl", "followed a boy", "followed a teen", "followed a young",
        "followed patrons", "followed staff members", "followed another",
        "following another patron", "follow* * around", "follow* * home", "follow* * into",
        "follow* * to * car", "follow* * out to", "stared at", "staring at", "stares at",
        "leer", "leered", "leering", "lurk*", "unwanted attention", "unwelcome attention",
        "unwanted advance*", "unwelcome advance*", "flirt*", "romantic*",
        "asked * on a date", "asked * for a date", "asked * out on a date",
        "asked * for * number", "asking * for * number", "personal questions",
        "personal space", "photographing", "photographed patrons", "photographed staff",
        "photographed children", "photographed people", "photographed other*",
        "photo* of her", "photo* of him", "photo* of them", "photo* of children",
        "photo* of a child", "photo* of patrons", "photo* of a patron", "photo* of staff",
        "photo* of a staff", "photo* of people", "photo* of women", "photo* of other*",
        "picture* of her", "picture* of him", "picture* of them", "picture* of children",
        "picture* of a child", "picture* of patrons", "picture* of a patron",
        "picture* of staff", "picture* of a staff", "picture* of people",
        "picture* of women", "picture* of other*", "video* of her", "video* of him",
        "video* of them", "video* of children", "video* of a child", "video* of patrons",
        "video* of a patron", "video* of staff", "video* of a staff", "video* of people",
        "video* of women", "video* of other*", "filming", "filmed patrons", "filmed staff",
        "filmed children", "filmed people", "filmed other*", "videotap*",
        "recording patrons", "recording staff", "recording children", "recording people",
        "recording other*", "recorded patrons", "recorded staff", "without * consent",
        "without consent", "repeatedly approach*", "approached * repeatedly",
        "leave her alone", "leave him alone", "leave them alone", "leave staff alone",
        "leave patrons alone", "leave people alone", "leave other* alone", "pester*",
        "badger*", "bothering", "bothered patrons", "bothered staff", "bothered other*",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "accost*", "uncomfortable", "creepy", "creeping", "creep", "hovering", "too close",
        "invading * space", "watching female", "watching women", "watching young",
        "watching children", "confronted female", "confronted women", "followed female",
        "about her appearance", "about her body", "about his appearance",
        "comments about * appearance", "obsess*", "fixat*", "infatuat*", "love letter*",
        "repeatedly contacted", "repeated messages", "repeatedly messag*",
        "showed up at * home", "showed up at * work",
        "unwanted contact with staff", "prolonged staring", "lingering near",
        "lingering outside", "lingering around",
    ],
    "refusing directions": [
        "refus*", "fail* to comply", "fail* to follow", "noncomplian*", "non-complian*",
        "did not comply", "didn't comply", "would not comply", "wouldn't comply",
        "would not leave", "wouldn't leave", "did not leave", "didn't leave",
        "declined to leave", "ignored", "ignoring", "disregard*", "defian*", "defied",
        "uncooperative", "non-cooperative", "noncooperative", "after being asked",
        "after being told", "after being directed", "after being instructed",
        "after repeated requests", "after multiple requests", "repeated requests",
        "multiple requests", "staff direction*", "direction* of staff",
        "staff instruction*", "instruction* of staff", "staff request", "staff requests",
        "request of staff", "requests of staff", "resist*",
        # From the Southglenn letters
        "despite this", "despite these", "despite * warning*", "despite being asked",
        "despite being told", "despite being directed", "despite being instructed",
        "despite being informed", "despite being advised", "despite being warned",
        "despite staff", "despite multiple", "despite repeated", "despite numerous",
        "despite several", "despite prior", "despite previous", "despite * request*",
        "despite * direction*", "despite * instruction*", "after being advised",
        "after being informed", "after being warned", "remained inside",
        "remained in the building", "stayed after closing", "stayed past closing",
        "remain* after closing", "remain* past closing", "fail* to vacate",
        "would not vacate", "did not vacate", "fail* to leave",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "redirection*", "would not stop", "did not stop", "didn't stop", "wouldn't stop",
        "disobey*", "brushed off", "evad*", "hid in * restroom", "hiding in * restroom",
        "reentered", "re-entered", "came back inside", "returned to the building",
        "would not cooperate", "failed to cooperate", "not cooperate",
        "dismissed the concern", "dismissed staff", "talked back",
    ],
    "returning while suspended": [
        "while suspended", "while * suspended", "while * * suspended",
        "while under suspension", "while banned", "while * banned", "during * suspension",
        "violat* * suspension", "violat* the terms of", "terms of * suspension",
        "despite being suspended", "despite your suspension", "despite the suspension",
        "despite being banned", "trespass*",
        # From the Southglenn letters
        "current ban", "active ban", "existing ban", "during * ban", "violat* * ban",
        "violat* * * ban", "while under * ban", "ban was in effect", "banned at the time",
        "suspended at the time", "suspension was in effect", "current suspension",
        "active suspension",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "after being banned", "after being suspended", "after your ban", "violat* * restriction*", "while restricted", "while * restricted", "ban evasion",
        "evading * ban", "no trespass*", "no-trespass*", "trespass notice*",
    ],
    "soliciting/panhandling": [
        "solicit", "solicits", "soliciting", "solicited", "solicitation*", "panhandling",
        "panhandler", "panhandlers", "panhandled", "begging", "beg for", "begged for money",
        "begged * for money", "asked * for money", "asking * for money", "asked for money",
        "asking for money", "asked * for change", "asking * for change", "spare change",
        "asked * for cash", "asking * for cash", "asked for cash", "asking for cash",
        "selling", "asked for donation*", "asking for donation*", "asked * for donation*",
        "asking * for donation*", "collecting donation*", "sold items", "sold goods",
        "peddl*", "fundrais*", "petitioning", "gathering signatures",
        "collecting signatures", "campaigning", "* out flyers", "* out fliers", "distribut* flyer*",
        "distribut* flier*", "post* flyer*", "post* flier*", "leaflet*", "pamphlet*",
        "handing out", "proselytiz*", "preaching",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "asking for food", "asked * for food", "asking * for food", "asking patrons for",
        "asked patrons for", "door-to-door", "preached", "religious material*", "recruit*",
        "hawking", "offered to sell", "offering to sell", "selling * to patrons",
    ],
    "loitering/belongings": [
        "loiter*", "camping", "camped", "campsite*", "encampment*", "set up camp", "tent",
        "tents", "tarp", "tarps", "bedding", "blanket*", "sleeping bag*", "pillow*",
        "bedroll*", "shopping cart*", "unattended belongings", "unattended bag*",
        "unattended item*", "unattended propert*", "excessive belongings",
        "excess belongings", "large bags", "number of bags", "amount of belongings",
        "too many bags", "too many belongings", "bag limit", "spread out * belongings",
        "belongings spread", "items spread", "storing * belongings", "stored * belongings",
        "living in the library", "living at the library",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "luggage", "suitcase*", "bags of belongings", "trash bags full", "spent the night",
        "stayed overnight", "overnight on", "living out of", "living in * vehicle",
        "living in your car", "parking space", "parked your vehicle", "parked * vehicle",
        "hoarding", "storing items", "stored items", "abandoned * belongings",
        "left * belongings",
    ],
    "bodily waste": [
        "urinat*", "pee", "peed", "peeing", "pissing", "defecat*", "excrement", "poop",
        "pooped", "pooping", "feces on", "feces in", "smeared feces", "fecal matter",
        "human waste", "bodily waste", "bodily fluid*", "body fluid*", "bowel movement*",
        "reliev* yourself", "reliev* himself", "reliev* herself", "reliev* themselves",
        "vomit*", "threw up on", "threw up in", "threw up all over", "throwing up in",
        "throwing up on", "puked", "puking", "spit* on the floor", "spat on the floor",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "urine on", "urine in", "puddle of urine", "pool of urine", "puddle of vomit",
        "spitting on the", "snot", "smeared * on", "soiled * pants", "wet * pants",
        "relieving yourself",
    ],
    # ---- Taking a study or meeting room without booking it (Southglenn letters)
    "study/meeting room misuse": [
        "without booking", "without * booking", "without reserving",
        "without * reservation", "without reservation", "properly booked",
        "properly reserved", "booked the room", "reserved the room", "book the room*",
        "booking the room*", "reserve the room*", "reserving the room*", "channels to book",
        "method to book", "reserved by another", "reserved by other*",
        "reserved by someone", "booked by another", "booked by other*", "booked by someone",
        "someone else's reservation", "another * reservation", "another's reservation",
        "room reservation*", "room booking*", "reservation system", "booking system",
        "unbooked", "unreserved", "not booked", "not reserved", "took over * study room*",
        "took over * meeting room*", "improperly taken", "improperly took",
        "study room without", "meeting room without", "study rooms without",
        "meeting rooms without", "overstay* * reservation", "past * reservation",
        "beyond * reservation", "exceed* * reservation",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "squatting in", "occupied a reserved", "occupying a reserved", "occupy* a reserved",
        "someone else's room", "another patron's room", "double-booked",
        "multiple reservations", "booked multiple", "reserved multiple", "no-show*",
        "refused to give up * room", "refused to vacate * room",
    ],
    # ---- Fireworks and setting fires (fire-setting words moved here from vandalism)
    "fire/fireworks": [
        "firecracker*", "fire cracker*", "firework*", "bottle rocket*", "m-80*", "m80*",
        "smoke bomb*", "cherry bomb*", "sparkler*", "roman candle*", "detonat*",
        "set * on fire", "lit * on fire", "light * on fire", "lighting * on fire",
        "caught fire", "catch* fire", "fire hazard*", "open flame*", "flames", "arson",
        "set fire", "set a fire", "started a fire", "starting a fire",
        # Added Oct 15: more wording (brainstormed, and from the other branches' letters)
        "lighter fluid", "burning paper", "burning * trash", "lit a candle", "lit candles",
        "lighting candles", "burning candle*", "burning incense", "incense", "lit a match",
        "lighting matches", "striking matches", "fire starter", "kindling", "propane",
        "camp stove*", "cooking on", "burn mark*", "scorch*", "road flare*", "smoldering",
        "embers", "set * ablaze",
    ],
    # ---- Eating or drinking where it isn't allowed (added Dec 12: two sample letters
    # about eating at the public computers matched nothing before)
    "food/drink": [
        "eating", "ate", "food", "pizza", "soup", "snack*", "meal", "meals", "lunch",
        "sandwich*", "chips", "soda", "open drink*", "spilled * drink",
        "spilled soda", "spilled coffee", "spilling broth", "spilled broth", "crumbs",
    ],
}


# ======================== CONTEXT RULES ========================
# Some keywords describe behavior that was only threatened, or aimed at an
# object. "Threatened to punch him" is a threat, and "punched the computer
# monitor" is property damage, not physical abuse. For the groups below, a
# keyword match is ignored when one of these words comes BEFORE it in the same
# clause, or within the 3 words AFTER it in the same clause (the check stops at
# a comma or period).
NOT_IF_BEFORE = {
    "violence/touching": ["threatened to", "threatening to", "threatens to", "threaten to",
                          "threat to", "threats to", "threat of", "threats of",
                          "threatened * with", "threatened * * with", "entice*", "potential", "going to", "gonna", "would", "i'll", "i will", "will",
                          "want to", "wanted to", "about to"],
    "weapons": ["retrieve", "go get", "get a", "bring a", "come back with",
                "coming back with", "be back with"],
}
# A keyword is also ignored, for every group, when one of these words is among the
# 3 words just before it in the same clause: "you did not [threaten] anyone" or
# "staff never saw you [smoking]" don't count. (Added Dec 12.)
NEGATIONS = ["not", "never", "didn't", "did not", "wasn't", "weren't", "no evidence of", "nor"]

NOT_IF_AFTER = {
    "violence/touching": ["computer*", "monitor*", "laptop*", "keyboard*", "screen*", "tv",
                          "desk*", "wall", "walls", "door", "doors", "window*", "glass",
                          "table*", "chair*", "trash", "garbage", "machine*", "display*",
                          "shelf", "shelves", "furniture", "flyers", "scooter*",
                          "book drop*", "book return*", "car", "vehicle*"],
}


# ============================ SEVERITY ============================
# Each letter counts ONCE, under the most serious policy category it matches.
# Listed from MOST to LEAST serious, following the policy's tiers (Severe,
# Serious, Minor). Within a tier, the order is by legal seriousness and danger
# to people: if someone hit a person and then pulled out a gun, the letter
# counts as Weapons. Every group in KEYWORDS above must appear here once.
# Each line: (policy category, tier, [keyword groups that belong to it])
SEVERITY = [
    ("Weapons",                    "Severe",  ["weapons"]),
    ("Physical Abuse",             "Severe",  ["violence/touching", "fire/fireworks"]),
    ("Sexual Misconduct",          "Severe",  ["sexual conduct"]),
    ("Threats",                    "Severe",  ["threats"]),
    ("Property Damage",            "Severe",  ["vandalism"]),
    ("Verbal Abuse",               "Serious", ["language/gestures", "harassment/stalking"]),
    ("Theft",                      "Serious", ["theft"]),
    ("Alcohol/Drugs/Intoxication", "Serious", ["alcohol", "drugs", "intoxication", "marijuana"]),
    ("Disorderly Conduct",         "Serious", ["disruption", "study/meeting room misuse"]),
    ("Identity Theft",             "Serious", ["another's card/ID"]),
    ("Misuse of Computers",        "Serious", ["explicit material", "computer misuse"]),
    ("Inappropriate Activities",   "Serious", ["loud behavior", "smoking/vaping", "gambling",
                                               "soliciting/panhandling"]),
    ("Inappropriate Activities",   "Minor",   ["bathing/grooming", "sleeping", "attire/exposure",
                                               "hygiene/odor", "bodily waste",
                                               "loitering/belongings", "food/drink"]),
    # Not in the policy's tiers, so these only count when nothing above matched
    ("Failure to Comply",          "Below Minor", ["refusing directions"]),
    ("Trespassing While Banned",   "Below Minor", ["returning while suspended"]),
]
