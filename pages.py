"""
pages.py: the web site's pages, and the text on its "Why it matters" and
"Get the records" tabs.

The pages are Jinja templates kept in Python strings (TEMPLATES at the bottom),
so the whole project is .py files. app.py fills them in with the analysis
results. The facts on the two information tabs are kept as Python lists near
the top of this file, each with the source it came from, so they are easy to
check and update.
"""

# The tabs across the top of every page: (name, address, label, accent color)
NAV = [
    ("analyze", "/", "Analyze letters", "green"),
    ("why", "/why", "Why it matters", "coral"),
    ("records", "/records", "Get the records", "amber"),
    ("findings", "/findings", "Community Findings", "teal"),
    ("how", "/how", "How it works", "violet"),
]

# ============================== WHY IT MATTERS ==============================

# Shootings inside or at libraries in the U.S. that news reports confirm.
# killed: people killed, not counting the shooter. hurt: people killed or wounded.
# staff_killed: library workers among those killed.
# The list is not complete: no national database sorts shootings by building type.
INCIDENTS = [
    {"date": "April 15, 1999", "place": "Family History Library, Salt Lake City, Utah",
     "killed": 2, "hurt": 6, "staff_killed": 1,
     "summary": "A gunman opened fire inside the genealogy library, killing the library's security guard "
                "and a patron and wounding four others (reports range from three to five) before police shot him.",
     "sources": [("Wikipedia", "https://en.wikipedia.org/wiki/1999_Family_History_Library_shooting"),
                 ("Deseret News", "https://www.deseret.com/1999/4/15/19440335/lds-library-shooting-leaves-three-dead-including-suspect")]},
    {"date": "September 28, 2010", "place": "Perry-Castañeda Library, University of Texas at Austin",
     "killed": 0, "hurt": 0, "staff_killed": 0,
     "summary": "A student fired a rifle on campus, then went into the library and killed himself on its "
                "sixth floor. The university reported no other injuries.",
     "sources": [("UT News", "https://news.utexas.edu/2010/09/28/alert-update-campus-shooter-confirmed-dead-no-other-injuries-reported/")]},
    {"date": "November 20, 2014", "place": "Strozier Library, Florida State University, Tallahassee",
     "killed": 0, "hurt": 3, "staff_killed": 0,
     "summary": "Just after midnight, with hundreds of students studying for exams inside, a former student "
                "shot three people at the library. Campus police shot and killed him outside.",
     "sources": [("NPR", "https://www.npr.org/sections/thetwo-way/2014/11/20/365402196/florida-state-gunman-shot-dead-by-campus-police")]},
    {"date": "August 28, 2017", "place": "Clovis-Carver Public Library, Clovis, New Mexico",
     "killed": 2, "hurt": 6, "staff_killed": 2,
     "summary": "A 16-year-old opened fire inside the library, killing circulation assistant Wanda Walters and "
                "youth services librarian Kristina Carter and wounding four others.",
     "sources": [("NBC News", "https://www.nbcnews.com/news/us-news/clovis-new-mexico-library-shooting-leaves-two-dead-four-wounded-n797011"),
                 ("Library Journal", "https://libraryjournal.com/story/two-killed-four-injured-in-nm-library-shooting")]},
    {"date": "December 11, 2018", "place": "North Natomas Library, Sacramento, California",
     "killed": 1, "hurt": 1, "staff_killed": 1,
     "summary": "Branch supervisor Amber Clark was shot and killed in her car in the library parking lot. She had "
                "issued the man a notice of trespass after he repeatedly broke the code of conduct; he had a history "
                "of disturbances at libraries in other states. He waited for her to leave work, and was convicted "
                "of first-degree murder in 2022.",
     "sources": [("Sacramento County DA", "https://sacda.org/2022/06/defendant-sentenced-for-1st-degree-murder-of-natomas-library-branch-supervisor/"),
                 ("American Libraries", "https://americanlibrariesmagazine.org/2019/04/23/keep-library-workers-safe/")]},
    {"date": "April 30, 2025", "place": "Jackson County Public Library, Seymour, Indiana",
     "killed": 0, "hurt": 1, "staff_killed": 0,
     "summary": "An 18-year-old fired a long gun toward two employees, injuring one. A patron tackled him and "
                "held him until police arrived; the whole incident took about two minutes.",
     "sources": [("WRTV", "https://www.wrtv.com/news/local-news/crime/one-injured-in-shooting-incident-at-jackson-county-library-isp-says"),
                 ("KTVZ / CNN", "https://ktvz.com/cnn-regional/2025/05/01/shooter-opens-fire-inside-indiana-library-gets-tackled-by-heroic-patron/")]},
    {"date": "June 22, 2026", "place": "Chico Branch, Butte County Library, California",
     "killed": 2, "hurt": 3, "staff_killed": 0,
     "summary": "An 18-year-old walked through the library, went back to his car for a shotgun, and shot three "
                "patrons, killing two. Police say he was influenced by Columbine-type attacks. Officers arrested "
                "him four minutes after the first call.",
     "sources": [("CNN", "https://www.cnn.com/2026/06/23/us/chico-library-shooting"),
                 ("CBS News", "https://www.cbsnews.com/sacramento/news/shooting-chico-library-updates/")]},
]

# The reading list from the supplemental brief: (topic, title, link, takeaway)
BRIEF_SOURCES = [
    ("Operational systems & design", "Public Libraries and Physical Security: Why Libraries Are Unlike Any Other Public Facility (Carlos Baffigo, May 2026)", None,
     "Open-access libraries protect staff through zero tolerance for crime, consistent rules, cross-training and sightline / escape-route design."),
    ("Targeted staff homicide", "Keep Library Workers Safe (Kelly Clark, American Libraries, Apr. 2019)", "https://americanlibrariesmagazine.org/2019/04/23/keep-library-workers-safe/",
     "Written by Amber Clark's husband: track threats, protect parking lots and closing routines, back staff up."),
    ("Targeted staff homicide", "ALA Statement on the Death of Amber Clark (InfoDocket / ALA, Dec. 2018)", "https://www.infodocket.com/2018/12/21/ala-statement-library-community-grieves-tragic-loss-of-amber-clark-of-sacramento-public-library/",
     "The library profession's response to the killing of a branch supervisor by a patron she had banned."),
    ("Active shooter incident", "Jim Neal Statement on the Clovis-Carver Shooting (ALA / Wyoming State Library, Aug. 2017)", "https://library.wyo.gov/?p=12181",
     "The ALA president's response to the killing of two library staff, with crisis and trauma resources."),
    ("Worker safety & trauma", "A Conversation about Library Safety and Well-being (ALA, June 2019)", "https://www.ala.org/news/node/15612",
     "A national ALA forum on workplace violence, staff trauma and the duty to protect workers."),
    ("Firearms & active threats", "Resolution on Gun Violence Affecting Libraries (ALA Council, Jan. 2017)", "https://www.ala.org/advocacy/intfreedom/statementspols/ifresolutions/gunviolence",
     "Cites FBI active-shooter data and urges libraries to train staff with local agencies."),
    ("Firearms & policy", "Council III Addresses Gun Violence (American Libraries, Jan. 2017)", "https://americanlibrariesmagazine.org/blogs/the-scoop/council-iii-addresses-gun-violence/",
     "The debate over firearm limits near library and educational spaces."),
    ("Firearms & state law", "Guns and Libraries (American Libraries, June 2017)", "https://americanlibrariesmagazine.org/blogs/the-scoop/guns-and-libraries/",
     "Resources on state gun laws, open and concealed carry, and writing a legally sound firearm policy."),
    ("Floor-level security", "New Trends in Library Security (Steve Albrecht, American Libraries, June 2017)", "https://americanlibrariesmagazine.org/2017/06/01/new-trends-library-security/",
     "Practical scripts for exposed weapons, overdoses and code-of-conduct updates."),
    ("Critical view of policing", "No Holds Barred: Policing & Security in the Library (Ben Robinson, Lead Pipe, Dec. 2019)", "https://www.inthelibrarywiththeleadpipe.org/2019/no-holds-barred",
     "Questions relying on guards and police, and calls for approaches that protect every patron."),
    ("Police presence", "Rethinking Police Presence (Cass Balzer, American Libraries, July 2020)", "https://americanlibrariesmagazine.org/2020/07/08/rethinking-police-presence/",
     "Why some large systems moved from on-site police to social workers, training and calibrated response."),
    ("Hate & threats", "Hateful Conduct in Libraries (ALA Office for Intellectual Freedom, 2019)", "https://www.ala.org/advocacy/hatefulconduct",
     "Where protected speech ends and actionable harassment or threats begin."),
    ("Inclusive safe spaces", "Council Resolution on Libraries as Responsible Spaces (ALA, July 2017)", "https://www.ala.org/news/member-news/2017/07/council-resolution-calls-libraries-create-responsible-spaces",
     "Calls for conduct policies that deter hate, intimidation and hostility."),
    ("Security benchmarking", "Keeping Students Safe: Using Benchmarking (Schilf & Redd, Clemson / ALA Annual, 2018)", "https://open.clemson.edu/lib_pres/145",
     "Comparing institutions to find physical and operational security gaps objectively."),
    ("Recovery after violence", "Cultivating Protective Factors for Safe Libraries (WebJunction webinar, Mar. 2020)", "https://www.webjunction.org/events/webjunction/protective-factors-safe-libraries.html",
     "Sacramento's library director and a social-work team on rebuilding safety after a killing."),
    ("Recovery after violence", "Slides: Cultivating Protective Factors (WebJunction, Mar. 2020, PDF)", "https://www.webjunction.org/content/dam/WebJunction/Documents/webJunction/2020-03/slides-cultivating-protective-factors.pdf",
     "A trauma-informed framework that pairs protective factors with clear crisis protocols."),
]

# ============================== GET THE RECORDS ==============================

# Who handles public records requests for each library in the sample letters
# (plus one large system not in it yet). Links checked December 2026.
COLORADO_CONTACTS = [
    {"library": "Anythink Libraries (Adams County)", "who": "Anythink Libraries",
     "how": "Online open records request", "url": "https://www.anythinklibraries.org/open-records-request/",
     "note": "Requests after 3 p.m. count as received the next working day."},
    {"library": "Aurora Public Library", "who": "City of Aurora, City Clerk",
     "how": "NextRequest online portal", "url": "https://www.auroragov.org/city_hall/public_records",
     "note": "Name the library in the request: the portal serves every city department."},
    {"library": "Bemis Public Library", "who": "City of Littleton, City Clerk",
     "how": "Open records request", "url": "https://www.littletonco.gov/Government/City-Policies/Open-Records-Request",
     "note": "Littleton won't start a new request until earlier ones are paid for."},
    {"library": "Boulder Public Library", "who": "Boulder Public Library District, Library Director",
     "how": "The library's CORA request form, or by mail: 1001 Arapahoe Ave., Boulder, CO 80302", "url": "https://boulderlibrary.org/",
     "note": "The library is its own district now: don't send it to the City of Boulder."},
    {"library": "Denver Public Library", "who": "Denver Public Library",
     "how": "The library's CORA request form", "url": "https://www.denverlibrary.org/cora",
     "note": "Fees follow the City and County of Denver's CORA rules."},
    {"library": "Douglas County Libraries", "who": "Douglas County Libraries",
     "how": "The library's CORA request page", "url": "https://dcl.org/board/cora-request",
     "note": "Separate from Douglas County government, which has its own process."},
    {"library": "Englewood Public Library", "who": "City of Englewood, City Clerk",
     "how": "The city's online records portal", "url": "https://englewoodco.gov/government/city-departments/city-clerk/records",
     "note": "You'll get a cost estimate by email before records are released."},
    {"library": "Jefferson County Public Library", "who": "Jefferson County Public Library",
     "how": "The library's own records request form (not the county's portal)", "url": "https://jeffcolibrary.org/policies/open-records-request/",
     "note": "Aims to answer within 3 working days; first 5 pages free, then 25¢ a page."},
    {"library": "Longmont Public Library", "who": "City of Longmont, City Clerk",
     "how": "Online open records request form", "url": "https://longmontcolorado.gov/city-clerk/records-management-records-requests/open-records-request-form",
     "note": "If the clerk asks a question and you don't answer in 3 business days, the request is closed."},
    {"library": "Louisville Public Library", "who": "City of Louisville, City Clerk",
     "how": "Public records request form", "url": "https://www.louisvilleco.gov/departments/city-clerks-office/request-a-public-record/",
     "note": "A deposit of half the estimate if the work will take over two hours."},
    {"library": "Westminster Public Library", "who": "City of Westminster",
     "how": "Public Records Portal", "url": "https://www.westminsterco.gov/565/Public-Records-Request",
     "note": "May ask for a 50% deposit on large requests."},
    {"library": "Pikes Peak Library District (Colorado Springs)", "who": "Pikes Peak Library District",
     "how": "The district's records request policy and procedure", "url": "https://ppld.org/requests-records-policy-and-procedures-colorado-open-records-act",
     "note": "Not in the sample letters yet: one of Colorado's largest library systems."},
]

# Other states worth requesting from: (state, law, how fast they must first answer, why look here)
STATES = [
    ("New Mexico", "Inspection of Public Records Act (IPRA)", "15 days", "Clovis-Carver Public Library shooting, 2017"),
    ("California", "California Public Records Act", "10 days, plus up to 14 more", "Sacramento (2018) and Chico (2026) attacks; many large systems"),
    ("Indiana", "Access to Public Records Act", "24 hours in person; 7 days by email or mail", "Seymour library shooting, 2025"),
    ("Utah", "Government Records Access and Management Act (GRAMA)", "10 business days", "Family History Library shooting, 1999"),
    ("Florida", "Public Records Act (Chapter 119)", "No fixed number: a \"reasonable time\"", "FSU library shooting, 2014; a strong open-records tradition"),
    ("Texas", "Public Information Act", "\"Promptly\"; to withhold, the agency must ask the Attorney General within 10 business days", "Several big-city library systems"),
    ("Washington", "Public Records Act", "5 business days", "Library user records are exempt (RCW 42.56.310): ask for redactions"),
    ("Oregon", "Public Records Law", "5 business days to acknowledge", "Large county library systems"),
    ("Illinois", "Freedom of Information Act", "5 business days", "Big-city and suburban library systems"),
    ("Pennsylvania", "Right-to-Know Law", "5 business days", "Many county library systems"),
    ("New York", "Freedom of Information Law (FOIL)", "5 business days to acknowledge", "Check who runs the library: some are private nonprofits"),
    ("Arizona", "Public Records Law", "\"Promptly\"", "Fast-growing metro library systems"),
]

# The request letter on the "Get the records" tab. The page fills in the [BRACKETS].
REQUEST_LETTERS = {
    "colorado": """Subject: Colorado Open Records Act request: patron suspension letters

Dear Records Custodian,

Under the Colorado Open Records Act, C.R.S. 24-72-201 et seq., I request copies of the following public records held by [LIBRARY]:

All letters or notices issued to library patrons that suspended, banned, trespassed or otherwise excluded them from library property or services, dated [FROM] through [TO]. If the library keeps a log or spreadsheet of suspensions for that period, I request a copy of it as well.

I understand that information identifying library users is confidential under C.R.S. 24-90-119. Rather than withholding these records, please redact patron names, addresses, card numbers, photos and other identifying details, and release the rest of each letter: the date, the branch, the description of the incident, the policy cited and the length of the suspension.

Please send the records electronically, as PDF files, to this email address. If the fees will be more than $[AMOUNT], please send me an estimate before you begin. If you deny any part of this request, please give me a written statement of the grounds for the denial, citing the law that applies, as provided in C.R.S. 24-72-204(4).

Thank you for your help.

[YOUR NAME]
[YOUR EMAIL OR PHONE]""",
    "other": """Subject: Public records request: patron suspension letters

Dear Records Custodian,

Under [YOUR STATE'S PUBLIC RECORDS LAW], I request copies of the following public records held by [LIBRARY]:

All letters or notices issued to library patrons that suspended, banned, trespassed or otherwise excluded them from library property or services, dated [FROM] through [TO]. If the library keeps a log or spreadsheet of suspensions for that period, I request a copy of it as well.

I understand that state law may keep information identifying library users confidential. Rather than withholding these records, please redact patron names, addresses, card numbers, photos and other identifying details, and release the rest of each letter: the date, the branch, the description of the incident, the policy cited and the length of the suspension.

Please send the records electronically, as PDF files, to this email address. If the fees will be more than $[AMOUNT], please send me an estimate before you begin. If you deny any part of this request, please tell me in writing which exemption you are relying on.

Thank you for your help.

[YOUR NAME]
[YOUR EMAIL OR PHONE]""",
}

# ============================== PICTURES ==============================

# The small logo in the top bar: a book and a magnifying glass
LOGO = """<svg viewBox="0 0 32 32" width="30" height="30" aria-hidden="true">
<rect x="3" y="5" width="18" height="23" rx="3" fill="#34d399"/><rect x="6" y="9" width="12" height="2.5" rx="1" fill="#0b1512"/>
<rect x="6" y="14" width="8" height="2.5" rx="1" fill="#0b1512"/><circle cx="21" cy="19" r="6.5" fill="#0b1512" stroke="#f5b94a" stroke-width="2.6"/>
<line x1="25.6" y1="23.6" x2="29.5" y2="27.5" stroke="#f5b94a" stroke-width="3" stroke-linecap="round"/></svg>"""

# The picture at the top of the Analyze page: a library at night, a group of
# patrons, and an investigator looking at them through a magnifying glass. Drawn
# in SVG, so it needs no image file and stays sharp at any size.
ILLUSTRATION = """
<svg viewBox="0 0 520 300" role="img" aria-label="An investigator with a magnifying glass looking at a group of library patrons in front of a library building" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#0d2a20"/><stop offset="1" stop-color="#12382a"/>
    </linearGradient>
    <linearGradient id="stone" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#2c5a47"/><stop offset="1" stop-color="#1d4234"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="#f5b94a" stop-opacity="0.55"/><stop offset="1" stop-color="#f5b94a" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="lens" cx="0.35" cy="0.35" r="0.7">
      <stop offset="0" stop-color="#bff5dc" stop-opacity="0.55"/><stop offset="1" stop-color="#34d399" stop-opacity="0.12"/>
    </radialGradient>
    <clipPath id="lensclip"><circle cx="300" cy="178" r="34"/></clipPath>
  </defs>
  <rect width="520" height="300" rx="18" fill="url(#sky)"/>
  <!-- moon and stars -->
  <circle cx="455" cy="48" r="20" fill="#e8f5d0"/><circle cx="463" cy="42" r="18" fill="#0f2d22"/>
  <g fill="#cfeee0"><circle cx="60" cy="34" r="1.6"/><circle cx="140" cy="22" r="1.2"/><circle cx="390" cy="28" r="1.4"/>
    <circle cx="230" cy="16" r="1.1"/><circle cx="500" cy="90" r="1.2"/><circle cx="30" cy="80" r="1.1"/></g>
  <!-- library building -->
  <ellipse cx="170" cy="150" rx="150" ry="70" fill="url(#glow)"/>
  <polygon points="40,98 170,44 300,98" fill="#34d399"/>
  <polygon points="58,94 170,52 282,94" fill="#1d4234"/>
  <rect x="48" y="98" width="244" height="16" fill="#2c5a47"/>
  <text x="170" y="110.5" text-anchor="middle" font-family="Georgia, serif" font-size="11" letter-spacing="4" fill="#d9f7e8">LIBRARY</text>
  <rect x="56" y="114" width="228" height="106" fill="url(#stone)"/>
  <g fill="#3f7a61">
    <rect x="66" y="114" width="12" height="106"/><rect x="106" y="114" width="12" height="106"/>
    <rect x="222" y="114" width="12" height="106"/><rect x="262" y="114" width="12" height="106"/>
  </g>
  <g fill="#f5b94a"><rect x="84" y="132" width="16" height="22" rx="8"/><rect x="240" y="132" width="16" height="22" rx="8"/>
    <rect x="84" y="170" width="16" height="22" rx="2"/><rect x="240" y="170" width="16" height="22" rx="2"/></g>
  <path d="M146 220 V170 a24 24 0 0 1 48 0 V220 Z" fill="#f5b94a" opacity="0.9"/>
  <line x1="170" y1="150" x2="170" y2="220" stroke="#1d4234" stroke-width="2"/>
  <!-- book on the door arch -->
  <path d="M158 160 q12 -6 12 0 q0 -6 12 0 v10 q-12 -6 -12 0 q0 -6 -12 0 Z" fill="#1d4234"/>
  <rect x="44" y="220" width="252" height="8" fill="#3f7a61"/><rect x="36" y="228" width="268" height="8" fill="#2c5a47"/>
  <rect x="0" y="236" width="520" height="64" rx="0" fill="#0e2219"/>
  <!-- patrons -->
  <g>
    <circle cx="232" cy="190" r="10" fill="#f0c7a0"/><path d="M216 236 q0 -34 16 -34 q16 0 16 34 Z" fill="#f07560"/>
    <circle cx="268" cy="186" r="11" fill="#8d5a3c"/><path d="M250 236 q0 -38 18 -38 q18 0 18 38 Z" fill="#a78bfa"/>
    <circle cx="304" cy="192" r="9.5" fill="#d9a47a"/><path d="M289 236 q0 -32 15 -32 q15 0 15 32 Z" fill="#22b8c4"/>
    <circle cx="338" cy="188" r="10.5" fill="#5e3b28"/><path d="M321 236 q0 -36 17 -36 q17 0 17 36 Z" fill="#f5b94a"/>
    <!-- a patron holding a book -->
    <rect x="262" y="210" width="14" height="10" rx="1.5" fill="#e3efe8"/><line x1="269" y1="210" x2="269" y2="220" stroke="#a78bfa" stroke-width="1.2"/>
  </g>
  <!-- what the magnifying glass shows: the patron, drawn bigger and highlighted -->
  <g clip-path="url(#lensclip)">
    <rect x="260" y="140" width="80" height="80" fill="#0f3a2a"/>
    <circle cx="304" cy="176" r="13" fill="#d9a47a"/><path d="M283 236 q0 -44 21 -44 q21 0 21 44 Z" fill="#22b8c4"/>
    <circle cx="299" cy="174" r="1.6" fill="#0b1512"/><circle cx="309" cy="174" r="1.6" fill="#0b1512"/>
  </g>
  <!-- investigator: trench coat, hat, magnifying glass -->
  <g>
    <path d="M392 262 l-6 -70 q0 -18 22 -18 h14 q22 0 22 18 l-6 70 Z" fill="#c9a56a"/>
    <path d="M412 176 l-6 86 h-6 l-5 -72 Z" fill="#a98953"/>
    <rect x="393" y="214" width="58" height="6" fill="#6b5330"/>
    <circle cx="416" cy="160" r="13" fill="#e2b48c"/>
    <path d="M396 152 h40 l-4 -4 h-32 Z" fill="#1d3b2f"/><path d="M402 148 q2 -18 14 -18 q12 0 14 18 Z" fill="#1d3b2f"/>
    <rect x="402" y="144" width="28" height="4" fill="#34d399"/>
    <!-- arm reaching to the glass -->
    <path d="M396 196 q-30 -8 -54 -6" stroke="#c9a56a" stroke-width="11" stroke-linecap="round" fill="none"/>
    <circle cx="340" cy="190" r="6" fill="#e2b48c"/>
    <line x1="337" y1="198" x2="326" y2="204" stroke="#6b5330" stroke-width="7" stroke-linecap="round"/>
  </g>
  <circle cx="300" cy="178" r="34" fill="url(#lens)" stroke="#e3efe8" stroke-width="5"/>
  <path d="M282 164 a22 22 0 0 1 14 -10" stroke="#ffffff" stroke-opacity="0.7" stroke-width="3" fill="none" stroke-linecap="round"/>
  <line x1="325" y1="202" x2="336" y2="196" stroke="#e3efe8" stroke-width="5" stroke-linecap="round"/>
  <!-- floating letters being analyzed -->
  <g transform="translate(470 150) rotate(8)"><rect width="34" height="42" rx="4" fill="#e3efe8"/>
    <rect x="6" y="8" width="22" height="3" fill="#93ab9f"/><rect x="6" y="15" width="18" height="3" fill="#93ab9f"/>
    <rect x="6" y="22" width="20" height="3" fill="#f07560"/><circle cx="25" cy="33" r="6" fill="#34d399"/>
    <path d="M22 33 l2.2 2.2 l4 -4.4" stroke="#0b1512" stroke-width="1.8" fill="none"/></g>
  <g transform="translate(18 170) rotate(-10)"><rect width="30" height="38" rx="4" fill="#e3efe8"/>
    <rect x="5" y="7" width="20" height="3" fill="#93ab9f"/><rect x="5" y="14" width="15" height="3" fill="#f5b94a"/>
    <rect x="5" y="21" width="18" height="3" fill="#93ab9f"/></g>
</svg>"""

# ============================== TEMPLATES ==============================

# Shared by every page: colors, layout, the tab bar and the footer.
LAYOUT = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{% block title %}{% endblock %} &middot; Library Suspension Letter Analyzer</title>
<link rel="icon" type="image/svg+xml" href="/favicon.svg"><link rel="icon" type="image/png" sizes="64x64" href="/favicon.png">
<style>
  :root {
    --bg: {{ c.background }}; --card: {{ c.card }}; --line: {{ c.line }}; --text: {{ c.text }}; --muted: {{ c.muted }};
    --green: {{ c.green }}; --deep: {{ c.deep_green }}; --teal: {{ c.teal }}; --amber: {{ c.amber }};
    --coral: {{ c.coral }}; --violet: {{ c.violet }};
  }
  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; }
  body { font-family: -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; margin: 0; color: var(--text);
         background: radial-gradient(1200px 600px at 80% -10%, #2a2a2e 0%, var(--bg) 60%) fixed; line-height: 1.5; }
  a { color: var(--green); }
  code { background: #18181a; padding: 1px 5px; border-radius: 4px; color: var(--amber); }

  /* tab bar */
  .topbar { position: sticky; top: 0; z-index: 20; background: rgba(28, 28, 30, .88); backdrop-filter: blur(10px);
            border-bottom: 1px solid var(--line); }
  .topin { max-width: 1140px; margin: 0 auto; padding: 10px 32px; display: flex; align-items: center; gap: 22px; flex-wrap: wrap; }
  .brand { display: flex; align-items: center; gap: 10px; text-decoration: none; color: var(--text); font-weight: 800;
           font-size: 13px; line-height: 1.15; letter-spacing: .02em; }
  .tabs { display: flex; flex-wrap: wrap; gap: 6px; }
  .tab { padding: 7px 13px; border-radius: 99px; color: var(--muted); text-decoration: none; font-size: 14px; font-weight: 600;
         border: 1px solid transparent; display: inline-flex; align-items: center; gap: 7px; }
  .tab i { width: 8px; height: 8px; border-radius: 50%; background: var(--c); opacity: .6; }
  .tab:hover { color: var(--text); background: rgba(255,255,255,.04); }
  .tab.on { color: var(--c); background: #2a2a2e; border-color: color-mix(in srgb, var(--c) 45%, transparent); }
  .tab.on i { opacity: 1; box-shadow: 0 0 10px var(--c); }

  /* page headers */
  .hero { max-width: 1140px; margin: 0 auto; padding: 32px 32px 12px; display: grid;
          grid-template-columns: 1.05fr 1fr; gap: 32px; align-items: center; }
  .pagehead { max-width: 1140px; margin: 0 auto; padding: 36px 32px 8px; }
  .eyebrow { display: inline-block; font-size: 12px; letter-spacing: .14em; text-transform: uppercase;
             color: var(--accent, var(--green)); border: 1px solid #1f5a42; background: #1f2b25; padding: 4px 10px; border-radius: 99px; }
  .hero h1, .pagehead h1 { font-size: 40px; line-height: 1.1; margin: 14px 0 12px; letter-spacing: -.02em; }
  .pagehead h1 { max-width: 860px; }
  h1 span.glow { background: linear-gradient(90deg, var(--accent, var(--green)), var(--teal)); -webkit-background-clip: text;
                 background-clip: text; color: transparent; }
  .hero p, .pagehead p.lead { color: var(--muted); font-size: 17px; margin: 0 0 18px; max-width: 760px; }
  .chips { display: flex; flex-wrap: wrap; gap: 8px; }
  .chip { font-size: 13px; padding: 5px 11px; border-radius: 99px; background: #2a2a2e; border: 1px solid var(--line); }
  .chip i { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; }
  .hero svg { width: 100%; height: auto; filter: drop-shadow(0 18px 40px rgba(0,0,0,.45)); }

  main { max-width: 1140px; margin: 0 auto; padding: 16px 32px 60px; }
  section { background: linear-gradient(180deg, #2a2a2d, var(--card)); border: 1px solid var(--line);
            border-radius: 16px; padding: 22px 26px; margin-bottom: 22px; position: relative; overflow: hidden; }
  section::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: var(--accent, var(--green)); }
  h2 { margin: 0 0 12px; font-size: 20px; display: flex; align-items: center; gap: 10px; }
  h2 .dot { width: 12px; height: 12px; border-radius: 4px; background: var(--accent, var(--green)); flex: none; }
  h3 { font-size: 15px; color: var(--muted); margin: 4px 0 8px; }
  h4 { font-size: 13px; text-transform: uppercase; letter-spacing: .08em; color: var(--muted); margin: 12px 0 6px; }
  .muted { color: var(--muted); font-size: 14px; }
  .small { font-size: 13px; }

  /* forms and buttons */
  .upload { display: grid; grid-template-columns: 1fr auto; gap: 18px; align-items: center; }
  .drop { border: 2px dashed #48484d; border-radius: 12px; padding: 16px; background: #202023; }
  input[type=file] { color: var(--muted); font-size: 14px; }
  input[type=file]::file-selector-button { background: #333336; color: var(--text); border: 1px solid #48484d;
       border-radius: 8px; padding: 8px 14px; margin-right: 12px; cursor: pointer; }
  input[type=text], input[type=password], input[type=date], input[type=number], select, textarea {
       background: #18181a; color: var(--text); border: 1px solid #48484d; border-radius: 9px; padding: 9px 11px;
       font: inherit; font-size: 14px; width: 100%; }
  textarea { font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 13px; line-height: 1.55; }
  label { display: block; font-size: 13px; color: var(--muted); margin: 10px 0 4px; }
  .button { display: inline-block; background: linear-gradient(135deg, var(--green), var(--deep)); color: #04130d; font-weight: 700;
            border: 0; border-radius: 10px; padding: 11px 18px; font-size: 15px; cursor: pointer; text-decoration: none;
            box-shadow: 0 6px 18px rgba(52, 211, 153, .25); }
  .button:hover { filter: brightness(1.08); }
  .button.secondary { background: transparent; color: var(--teal); border: 1px solid var(--teal); box-shadow: none; }
  .button.amber { background: linear-gradient(135deg, var(--amber), #c98a1c); box-shadow: 0 6px 18px rgba(245, 185, 74, .22); }
  .button.small { padding: 6px 11px; font-size: 13px; }
  .button.danger { background: transparent; color: var(--coral); border: 1px solid #7a2e22; box-shadow: none; }
  .row { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; margin-top: 12px; }
  .error { background: #3a1712; color: #ffb4a6; border: 1px solid #7a2e22; padding: 10px 14px; border-radius: 10px; }
  .notice { background: #0d2a2c; color: #bdeff3; border: 1px solid #1d5c62; padding: 10px 14px; border-radius: 10px; font-size: 14px; }
  .good { background: #1f2b25; color: #b9f5da; border: 1px solid #1f5a42; padding: 10px 14px; border-radius: 10px; font-size: 14px; }

  /* number cards: one accent color per card */
  .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }
  .card { background: #202023; border: 1px solid var(--line); border-top: 3px solid var(--c); border-radius: 12px;
          padding: 14px 16px; color: var(--muted); font-size: 14px; }
  .card b { display: block; font-size: 30px; color: var(--c); line-height: 1.1; margin-bottom: 4px; }
  .card b.words { font-size: 20px; line-height: 1.2; overflow-wrap: anywhere; }
  .card:nth-child(5n+1) { --c: var(--green); } .card:nth-child(5n+2) { --c: var(--teal); }
  .card:nth-child(5n+3) { --c: var(--amber); } .card:nth-child(5n+4) { --c: var(--violet); }
  .card:nth-child(5n+5) { --c: var(--coral); }
  .download { display: inline-block; margin-top: 14px; padding: 8px 14px; border-radius: 9px; text-decoration: none;
              background: #1f2b25; border: 1px solid #1f5a42; color: var(--green); font-weight: 600; }

  /* tiles: text cards in a grid */
  .tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px; }
  .tile { background: #202023; border: 1px solid var(--line); border-left: 3px solid var(--c, var(--green)); border-radius: 12px;
          padding: 14px 16px; font-size: 14px; color: var(--muted); }
  .tile b { display: block; color: var(--text); font-size: 15px; margin-bottom: 4px; }
  .tile .big { display: block; font-size: 22px; font-weight: 800; color: var(--c, var(--green)); margin-bottom: 2px; }
  .tiles > :nth-child(5n+1) { --c: var(--green); } .tiles > :nth-child(5n+2) { --c: var(--teal); }
  .tiles > :nth-child(5n+3) { --c: var(--amber); } .tiles > :nth-child(5n+4) { --c: var(--coral); }
  .tiles > :nth-child(5n+5) { --c: var(--violet); }

  /* call to action banner */
  .cta { background: linear-gradient(120deg, #2a2a24, #1f2b25 55%, #1f2a2e); display: flex; gap: 20px; align-items: center;
         justify-content: space-between; flex-wrap: wrap; }
  .cta p { margin: 4px 0 0; color: var(--muted); max-width: 640px; }
  .cta h2 { margin: 0; }

  /* timeline */
  .timeline { margin: 6px 0 0 8px; border-left: 2px solid var(--line); }
  .event { position: relative; padding: 0 0 20px 24px; }
  .event::before { content: ""; position: absolute; left: -8px; top: 5px; width: 14px; height: 14px; border-radius: 50%;
                   background: var(--c, var(--coral)); box-shadow: 0 0 0 4px var(--card); }
  .event.staff { --c: var(--coral); } .event.patrons { --c: var(--amber); } .event.none { --c: var(--teal); }
  .event .when { color: var(--c); font-weight: 700; font-size: 13px; letter-spacing: .04em; text-transform: uppercase; }
  .event b { display: block; font-size: 16px; margin: 2px 0 4px; }
  .event p { margin: 0 0 4px; color: var(--muted); font-size: 14px; max-width: 820px; }
  .event .src { font-size: 12px; }

  /* tables */
  table { border-collapse: collapse; width: 100%; font-size: 14px; margin: 8px 0; }
  th, td { border: 0; border-bottom: 1px solid var(--line); padding: 7px 10px; text-align: left; vertical-align: top; }
  thead th { background: #1f2b25; color: var(--green); font-weight: 600; position: sticky; top: 0; }
  tbody th { color: var(--text); font-weight: 600; }
  tbody tr:nth-child(even) { background: rgba(255,255,255,.02); }
  tbody tr:hover { background: rgba(52, 211, 153, .07); }
  table.dataframe { border: 0; }
  .scroll { overflow-x: auto; border-radius: 10px; }
  .tall { max-height: 640px; overflow: auto; }
  img.chart { width: 100%; border-radius: 10px; border: 1px solid var(--line); }
  .two { display: grid; grid-template-columns: 1fr 1fr; gap: 22px; }
  .legend { display: flex; flex-wrap: wrap; gap: 14px; font-size: 13px; color: var(--muted); margin: 6px 0 12px; }
  .legend i { display: inline-block; width: 11px; height: 11px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }

  /* shared findings */
  /* progress toward every Colorado library */
  .progress { background: #202023; border: 1px solid var(--line); border-radius: 14px; padding: 16px 18px; }
  .progress .track { height: 16px; border-radius: 99px; background: #161618; border: 1px solid var(--line); overflow: hidden; margin: 10px 0 6px; }
  .progress .fill { height: 100%; border-radius: 99px; background: linear-gradient(90deg, var(--green), var(--teal));
                    box-shadow: 0 0 14px rgba(61, 220, 151, .45); min-width: 6px; }
  .progress .big { font-size: 26px; font-weight: 800; color: var(--green); }
  /* the Community Board */
  .board { list-style: none; padding: 0; margin: 0; }
  .board li { display: grid; grid-template-columns: 1fr auto; gap: 4px 16px; padding: 12px 0; border-bottom: 1px solid var(--line); }
  .board .who { font-weight: 700; color: var(--teal); }
  .board .what { color: var(--text); }
  .board .when { color: var(--muted); font-size: 13px; text-align: right; }
  .board .libs { grid-column: 1 / -1; color: var(--muted); font-size: 13px; }
  .meter { display: inline-block; width: 70px; height: 8px; border-radius: 99px; background: #161618;
           border: 1px solid var(--line); vertical-align: middle; overflow: hidden; }
  .meter i { display: block; height: 100%; background: var(--coral); }
  .fields { display: grid; grid-template-columns: 1fr 1fr; gap: 0 14px; grid-column: 1 / -1; }
  .posts { display: grid; grid-template-columns: repeat(auto-fit, minmax(420px, 1fr)); gap: 16px; }
  .post { background: #202023; border: 1px solid var(--line); border-radius: 14px; padding: 16px 18px; }
  .post.example { border-style: dashed; }
  .post header { display: flex; justify-content: space-between; gap: 10px; align-items: flex-start; }
  .post h3 { color: var(--text); font-size: 17px; margin: 0; }
  .post .meta { margin: 2px 0 10px; font-size: 13px; color: var(--muted); }
  .badge { font-size: 11px; text-transform: uppercase; letter-spacing: .08em; padding: 3px 8px; border-radius: 99px;
           border: 1px solid var(--violet); color: var(--violet); white-space: nowrap; }
  .nums { display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: 13px; color: var(--muted); margin-bottom: 10px; }
  .nums b { color: var(--text); font-size: 15px; }
  .stack { display: flex; height: 12px; border-radius: 6px; overflow: hidden; background: var(--line); }
  .bars { list-style: none; padding: 0; margin: 0; font-size: 13px; }
  .bars li { display: grid; grid-template-columns: minmax(0, 1.2fr) 1fr 32px; gap: 8px; align-items: center; padding: 3px 0; }
  .bars .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .bars .bar { height: 8px; background: #161618; border-radius: 4px; overflow: hidden; }
  .bars .bar i { display: block; height: 100%; border-radius: 4px; }
  .bars .n { text-align: right; color: var(--muted); }
  .bars .more { display: block; color: var(--muted); font-size: 12px; }

  /* How it works */
  .steps { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin: 6px 0 18px; }
  .step { background: #202023; border: 1px solid var(--line); border-radius: 12px; padding: 14px; font-size: 14px; color: var(--muted); }
  .step b { display: block; color: var(--text); margin: 6px 0 4px; font-size: 15px; }
  .step .num { display: inline-grid; place-items: center; width: 26px; height: 26px; border-radius: 50%;
               background: var(--c); color: #04130d; font-weight: 800; font-size: 13px; }
  .step code { font-size: 12px; }
  .step:nth-child(5n+1) { --c: var(--green); } .step:nth-child(5n+2) { --c: var(--teal); }
  .step:nth-child(5n+3) { --c: var(--amber); } .step:nth-child(5n+4) { --c: var(--coral); }
  .step:nth-child(5n+5) { --c: var(--violet); }
  details.file { border: 1px solid var(--line); border-radius: 12px; margin-bottom: 10px; background: #202023; overflow: hidden; }
  details.file summary { cursor: pointer; padding: 12px 16px; display: flex; gap: 12px; align-items: baseline; flex-wrap: wrap; }
  details.file summary:hover { background: rgba(52, 211, 153, .06); }
  details.file summary .fname { font-family: ui-monospace, Menlo, monospace; color: var(--green); font-weight: 700; }
  details.file summary .lines { font-size: 12px; color: var(--amber); }
  details.file summary .desc { color: var(--muted); font-size: 14px; flex-basis: 100%; }
  .codebox { max-height: 560px; overflow: auto; border-top: 1px solid var(--line); font-size: 12.5px; }
  .codebox .raw { display: block; padding: 8px 16px; font-size: 13px; }
  .navlink { display: inline-block; margin-top: 16px; color: var(--green); text-decoration: none; font-weight: 600; }
  footer { text-align: center; color: var(--muted); font-size: 13px; padding: 10px 0 40px; }
  footer a { color: var(--muted); }
  {% block css %}{% endblock %}
  @media (max-width: 860px) {
    .hero, .two, .upload, .fields { grid-template-columns: 1fr; } .hero h1, .pagehead h1 { font-size: 30px; }
    .posts { grid-template-columns: 1fr; } .topin, .hero, .pagehead, main { padding-left: 18px; padding-right: 18px; }
  }
</style></head><body>
<nav class="topbar"><div class="topin">
  <a class="brand" href="/">{{ logo|safe }}<span>Library Suspension<br>Letter Analyzer</span></a>
  <div class="tabs">{% for key, href, label, color in nav %}
    <a class="tab{% if key == active %} on{% endif %}" style="--c: var(--{{ color }})" href="{{ href }}"><i></i>{{ label }}</a>{% endfor %}
  </div>
</div></nav>
{% block body %}{% endblock %}
<footer>Library Suspension Letter Analyzer &middot; Python, Flask, pandas &amp; Matplotlib &middot;
  <a href="/how">Read the code</a> &middot; <a href="/admin">Admin</a></footer>
</body></html>"""

# A shared finding, and the small bar lists inside it. Used on Community Findings
# and in the "Share" preview on the report, so the preview shows exactly what gets shared.
MACROS = """
{% macro bars(counts, n, tier_of=None) %}
{% set top = (counts.values()|list|max) if counts else 1 %}
<ul class="bars">{% for name, count in (counts.items()|list)[:n] %}
  <li><span class="name" title="{{ name }}">{{ name }}</span>
      <span class="bar"><i style="width: {{ (100 * count / top)|round(1) }}%; background: {{ tier_colors.get(tier_of.get(name), c.green) if tier_of else c.green }}"></i></span>
      <span class="n">{{ count }}</span></li>{% endfor %}
  {% if counts|length > n %}<li class="more">+ {{ counts|length - n }} more</li>{% endif %}
</ul>
{% endmacro %}

{% macro progress_bar(p) %}
<div class="progress">
  <div class="row" style="margin: 0; justify-content: space-between">
    <span><span class="big">{{ p.reached }}</span> <span class="muted">of {{ p.goal }} Colorado public library systems have letters here</span></span>
    <b style="color: var(--teal)">{{ p.percent }}%</b>
  </div>
  <div class="track" role="progressbar" aria-valuemin="0" aria-valuemax="{{ p.goal }}" aria-valuenow="{{ p.reached }}"
       aria-label="Colorado library systems reached"><div class="fill" style="width: {{ p.percent }}%"></div></div>
  <p class="muted small" style="margin: 0">Goal: suspension letters from every public library system in Colorado.
  {% if p.names %}Reached so far: {{ p.names|join(", ") }}.{% else %}No library reached yet: be the first to upload letters.{% endif %}</p>
</div>
{% endmacro %}

{% macro post_card(p) %}
{% set s = p.summary %}
<article class="post{% if p.example %} example{% endif %}" id="post-{{ p.id }}">
  <header>
    <div><h3>{{ p.title }}</h3>
      <p class="meta">{% if p.place %}{{ p.place }} &middot; {% endif %}{{ p.author or "Anonymous" }}{% if p.created_at %} &middot; posted {{ p.created_at[:10] }}{% endif %}</p></div>
    {% if p.example %}<span class="badge">Example &middot; made-up letters</span>{% endif %}
  </header>
  <div class="nums"><span><b>{{ s.letters }}</b> letters</span><span><b>{{ s.libraries|length }}</b> {{ "library" if s.libraries|length == 1 else "libraries" }}</span>
    <span><b>{{ s.counted }}</b> with a reason found</span>
    {% if s.first_month %}<span><b>{{ s.first_month }}</b>{% if s.last_month != s.first_month %} to <b>{{ s.last_month }}</b>{% endif %}</span>{% endif %}</div>
  <div class="stack" title="Letters per severity tier">{% for tier, n in s.tiers.items() if n %}<i style="flex: {{ n }}; background: {{ tier_colors[tier] }}" title="{{ tier }}: {{ n }}"></i>{% endfor %}</div>
  <div class="legend small">{% for tier, n in s.tiers.items() if n %}<span><i style="background: {{ tier_colors[tier] }}"></i>{{ tier }} {{ n }}</span>{% endfor %}</div>
  <div class="two">
    <div><h4>Top reasons</h4>{{ bars(s.reasons, 6, s.tier_of) }}</div>
    <div><h4>Libraries</h4>{{ bars(s.libraries, 6) }}</div>
  </div>
</article>
{% endmacro %}
"""

ANALYZE = """{% extends "layout.html" %}{% from "macros.html" import post_card, progress_bar with context %}
{% block title %}Analyze letters{% endblock %}
{% block body %}
<header class="hero">
  <div>
    <span class="eyebrow">Library patron conduct analytics</span>
    <h1>Why are patrons <span class="glow">suspended</span> from public libraries?</h1>
    <p>Upload suspension and ban letters, by the hundreds, and get a report on the reasons behind them and
       which libraries issue the most. Every upload adds to the running totals on
       <a href="/findings">Community Findings</a>, which shows what everyone has found.</p>
    <div class="chips">
      <span class="chip"><i style="background: var(--green)"></i>Reads PDF &amp; TXT letters</span>
      <span class="chip"><i style="background: var(--teal)"></i>31 behavior groups</span>
      <span class="chip"><i style="background: var(--amber)"></i>Severity tiers</span>
      <span class="chip"><i style="background: var(--violet)"></i>Word frequency</span>
      <span class="chip"><i style="background: var(--coral)"></i>Counts kept, letters deleted</span>
    </div>
    <a class="navlink" href="/records">No letters yet? Learn how to request them &rarr;</a>
  </div>
  {{ illustration|safe }}
</header>

<main>
<section style="--accent: var(--green)">
  <h2><span class="dot"></span>Analyze letters</h2>
  <form action="/analyze" method="post" enctype="multipart/form-data" class="upload">
    <div class="drop">
      <input type="file" name="letters" multiple accept=".pdf,.txt,.zip">
      <p class="muted" style="margin: 10px 0 0">PDF or TXT suspension letters, or a ZIP of many (up to {{ max_mb }} MB).
       Each letter's library is read from the letter itself (its letterhead), so files can have any name.</p>
    </div>
    <button class="button" type="submit">Analyze uploaded letters</button>
    <div class="fields">
      <div><label for="name">Your name or nickname, shown on the Community Board (optional)</label>
        <input type="text" id="name" name="name" maxlength="40" value="{{ contributor }}" placeholder="Anonymous"></div>
      <div><label for="upload-title">Title for this upload (optional)</label>
        <input type="text" id="upload-title" name="title" maxlength="90" placeholder="e.g. Pueblo letters from a 2025 records request"></div>
    </div>
  </form>
  <p class="notice" style="margin-top: 14px"><b>What happens to your letters:</b> they are analyzed, then deleted right
   away. Nothing is saved from them except counts (letters per library, reason, severity tier and month), which are
   added to the totals on <a href="/findings">Community Findings</a>. Your report is held in the server's memory only
   so the CSV download and the Share form work, until newer reports replace it or the site restarts. Upload only
   letters you obtained lawfully, for example through a public records request.</p>
  <form action="/sample" method="post" class="row">
    <button class="button secondary" type="submit">Analyze the {{ sample_count }} sample letters</button>
    <span class="muted">Mock letters from {{ sample_libraries }} Colorado library systems (never added to the totals)</span>
  </form>
  {% if error %}<p class="error">{{ error }}</p>{% endif %}
  <div style="margin-top: 16px">{{ progress_bar(progress) }}</div>
</section>

{% if stats %}
<section style="--accent: var(--teal)" id="report">
  <h2><span class="dot"></span>Overview</h2>
  <div class="cards">{% for label, value in stats.overview.items() %}<div class="card"><b{% if value is string %} class="words"{% endif %}>{{ value }}</b>{{ label }}</div>{% endfor %}</div>
  <p class="muted">Each letter is counted once, under its most serious reason, using the Severe / Serious / Minor
  tiers in keywords.py. Only the incident description is searched for libraries with a known letter layout.</p>
  {% if counted %}{% set old = counted.letters - counted.new %}<p class="good">{% if counted.new %}{{ counted.new }}
  {{ "letter was" if counted.new == 1 else "letters were" }} added to the <a href="/findings">Community Findings</a>
  totals{% else %}Nothing new was added to the <a href="/findings">Community Findings</a> totals{% endif %}{% if old %};
  {{ old }} {{ "was" if old == 1 else "were" }} already counted or {{ "is a sample letter" if old == 1 else "are sample letters" }}{% endif %}.
  The uploaded files have been deleted.</p>{% endif %}
  {% if skipped %}<p class="notice">{{ skipped }}</p>{% endif %}
  <a class="download" href="/download/{{ run_id }}.csv">&#8595; Download the full results (CSV, one row per letter)</a>
  <a class="download" href="#share" style="color: var(--teal); border-color: #1d5c62">&#9733; Share these results on Community Findings</a>
</section>

<section style="--accent: var(--green)">
  <h2><span class="dot"></span>Which libraries suspend the most?</h2>
  <img class="chart" src="{{ images.library }}" alt="Bar chart of letters per library">
  <div class="scroll">{{ stats.by_library.to_html(index_names=False)|safe }}</div>
</section>

{% if images.reason %}
<section style="--accent: var(--coral)">
  <h2><span class="dot"></span>Why are patrons suspended? (most serious reason per letter)</h2>
  <div class="legend">{% for tier, color in tier_colors.items() %}<span><i style="background: {{ color }}"></i>{{ tier }}</span>{% endfor %}</div>
  <div class="two">
    <div><img class="chart" src="{{ images.reason }}" alt="Bar chart of most serious reasons"></div>
    <div><img class="chart" src="{{ images.tier }}" alt="Bar chart of letters per severity tier">
         {{ stats.by_reason.to_html(index=False)|safe }}</div>
  </div>
</section>
{% endif %}

{% if images.behaviors %}
<section style="--accent: var(--teal)">
  <h2><span class="dot"></span>Every reason mentioned (a letter can mention several)</h2>
  <p class="muted">One letter often describes several behaviors (for example, intoxication and threats).
  This counts every reason with a keyword in the incident description; the chart above counts only each letter's most serious one.</p>
  <img class="chart" src="{{ images.behaviors }}" alt="Bar chart of reasons mentioned">
</section>
{% endif %}

{% if stats.crosstab is not none and stats.crosstab|length %}
<section style="--accent: var(--amber)">
  <h2><span class="dot"></span>Reasons by library</h2>
  <div class="scroll">{{ stats.crosstab.to_html(index_names=False)|safe }}</div>
</section>
{% endif %}

{% if images.words %}
<section style="--accent: var(--violet)">
  <h2><span class="dot"></span>Most frequently used words in incident descriptions</h2>
  <div class="two">
    <div><img class="chart" src="{{ images.words }}" alt="Bar chart of most frequent words"></div>
    <div><h3>Most frequent two-word phrases</h3>
      {{ stats.phrases.rename("times used").to_frame().to_html(index_names=False)|safe }}</div>
  </div>
</section>
{% endif %}

{% if images.month %}
<section style="--accent: var(--green)">
  <h2><span class="dot"></span>Letters per month</h2>
  <img class="chart" src="{{ images.month }}" alt="Line chart of letters per month">
</section>
{% endif %}

{% if stats.review|length %}
<section style="--accent: var(--amber)">
  <h2><span class="dot"></span>Letters to read by hand ({{ stats.review|length }})</h2>
  <p class="muted">These letters had no keyword matches, or their text could not be read. Keyword
  matching can miss behaviors that keywords.py doesn't list.</p>
  <div class="scroll">{{ stats.review.fillna("").to_html(index=False)|safe }}</div>
</section>
{% endif %}

<section style="--accent: var(--teal)" id="share">
  <h2><span class="dot"></span>Share these results on Community Findings</h2>
  <p class="muted">The totals on Community Findings already include these letters. Sharing also shows this upload
  as its own finding, with your title, so others can see what one library or collection looks like.</p>
  {% if share.sample %}
    <p class="muted">These are the made-up sample letters, so they can't be shared.
    <a href="/findings">Community Findings</a> already shows them as its example.</p>
  {% elif summary.counted < min_post %}
    <p class="muted">At least {{ min_post }} letters with a reason found are needed to share, so that a small group of
    letters can't point to anyone. This upload has {{ summary.counted }}.</p>
  {% else %}
    <p>Sharing publishes <b>only the numbers shown in this preview</b>: how many letters, which libraries, which
    reasons and tiers, and the months they span. No names, letter text, file names or exact dates are shared.
    Please don't put anyone's name in the title.</p>
    <div class="two">
      <div><h4>Preview of what will be shared</h4>{{ post_card({"title": "Your title", "place": "", "author": "", "summary": summary, "example": 0, "id": "preview"}) }}</div>
      <form method="post" action="/findings/share">
        <input type="hidden" name="run_id" value="{{ run_id }}">
        <label for="title">Title (required)</label>
        <input type="text" id="title" name="title" maxlength="90" required placeholder="e.g. Denver Public Library letters, 2024&ndash;2025">
        <label for="place">Where are the letters from? (optional)</label>
        <input type="text" id="place" name="place" maxlength="90" placeholder="e.g. Denver, Colorado">
        <label for="author">Your name or nickname (optional; leave blank to post as Anonymous)</label>
        <input type="text" id="author" name="author" maxlength="40">
        <div class="row"><button class="button" type="submit">Share on Community Findings</button></div>
      </form>
    </div>
  {% endif %}
</section>
{% endif %}
</main>
{% endblock %}"""

WHY = """{% extends "layout.html" %}
{% block title %}Why it matters{% endblock %}
{% block body %}
<header class="pagehead" style="--accent: var(--coral)">
  <span class="eyebrow">Why it matters</span>
  <h1>Libraries are open to everyone. <span class="glow">That's what makes them worth protecting.</span></h1>
  <p class="lead">A public library lets anyone walk in and stay for hours without proving who they are. City halls,
  police stations and offices can screen visitors or turn them away; libraries choose not to, which makes them
  daytime shelters for people in distress as well as everyone else (Baffigo, 2026). Almost all of the time that
  openness works. This page is about the rare times it doesn't, and why the records of who gets suspended, and why,
  are worth collecting.</p>
</header>
<main>

<section style="--accent: var(--coral)">
  <h2><span class="dot"></span>Shootings at U.S. libraries</h2>
  <div class="cards">
    <div class="card"><b>{{ incidents|length }}</b>shootings inside or at libraries listed below, 1999&ndash;2026</div>
    <div class="card"><b>{{ incidents|sum(attribute="killed") }}</b>people killed (not counting the shooters)</div>
    <div class="card"><b>{{ incidents|sum(attribute="staff_killed") }} of {{ incidents|sum(attribute="killed") }}</b>of those killed were library workers, including a security guard</div>
    <div class="card"><b>{{ incidents|selectattr("hurt", "ge", 4)|list|length }}</b>meet the Gun Violence Archive's definition of a mass shooting (4 or more people shot)</div>
    <div class="card"><b>None</b>of the national shooting datasets counts libraries separately, so there is no official total</div>
  </div>
  <p class="muted">Mass shootings inside libraries are rare. Most of the violence library workers face is smaller:
  threats, assaults, stalking, weapons and overdoses. But the attacks below show two patterns that matter for this
  project: staff are usually the first people on the scene, and some attacks follow from enforcing the code of
  conduct. This list covers incidents confirmed in news reports and is not complete.</p>
  <div class="legend"><span><i style="background: var(--coral)"></i>Library workers killed</span>
    <span><i style="background: var(--amber)"></i>Patrons killed or hurt</span>
    <span><i style="background: var(--teal)"></i>No one else hurt</span></div>
  <div class="timeline">
  {% for e in incidents %}
    <div class="event {{ 'staff' if e.staff_killed else ('patrons' if e.hurt else 'none') }}">
      <span class="when">{{ e.date }}</span>
      <b>{{ e.place }}</b>
      <p>{{ e.summary }}</p>
      <span class="src muted">Sources: {% for name, url in e.sources %}<a href="{{ url }}" target="_blank" rel="noopener">{{ name }}</a>{% if not loop.last %}, {% endif %}{% endfor %}</span>
    </div>
  {% endfor %}
  </div>
</section>

<section style="--accent: var(--amber)">
  <h2><span class="dot"></span>Library workers are the first responders</h2>
  <p>Before police arrive, library staff handle the first minutes of any crisis. Workplace-violence surveys cited by
  Baffigo (2026) show that nearly half of public library workers have had to step in directly during overdoses or
  traumatic incidents, alongside rising exposure to fights, stalking, weapons and threats. Many of them were hired for
  their knowledge of books and research and given little more than customer-service training. Four risks stand out:</p>
  <div class="tiles">
    <div class="tile"><b>Active shooters in open buildings</b>With no entry screening, an armed attacker can walk in
      like anyone else, as in Clovis in 2017 and Chico in 2026.</div>
    <div class="tile"><b>Retaliation for enforcing the rules</b>Amber Clark was killed by a man she had issued a notice
      of trespass. Her husband later urged libraries to protect parking lots and closing routines, track trespass
      orders, and share threat warnings (Clark, 2019).</div>
    <div class="tile"><b>Firearms in the stacks</b>Changing concealed- and open-carry laws bring guns into reading rooms
      and children's areas (American Libraries, 2017; Albrecht, 2017).</div>
    <div class="tile"><b>Normalizing threats</b>Out of compassion or fear of criticism, libraries can come to treat
      stalking, intimidation or repeated aggression as "part of the job" (ALA, 2019; Baffigo, 2026).</div>
  </div>
</section>

<section style="--accent: var(--green)">
  <h2><span class="dot"></span>What keeps people safe without turning libraries into fortresses</h2>
  <div class="tiles">
    <div class="tile"><span class="big">1</span><b>Consistent, behavior-based rules</b>Zero tolerance for violence,
      threats, stalking, weapons and sexual misconduct, applied the same way at every branch. Inconsistency, where one
      supervisor tolerates what another punishes, drives backlash and lawsuits (Baffigo, 2026).</div>
    <div class="tile"><span class="big">2</span><b>Training to de-escalate and disengage</b>Practice in recognizing
      triggers and, for real threats, knowing exactly when to stop engaging, clear the area and call for help.</div>
    <div class="tile"><span class="big">3</span><b>Safer buildings</b>Audits of sightlines, isolated desks, staff escape
      routes, rear entrances, panic hardware and parking-lot lighting.</div>
    <div class="tile"><span class="big">4</span><b>Knowing the responders first</b>Cross-training with police, fire, EMS,
      emergency management, risk management, legal counsel and outreach teams before anything happens.</div>
  </div>
</section>

<section style="--accent: var(--teal)">
  <h2><span class="dot"></span>Where suspension letters come in</h2>
  <div class="tiles">
    <div class="tile"><b>They're the record of the rules in action</b>Each letter says what happened, which rule it
      broke and how long the person is kept out. Together they show what libraries actually suspend people for.</div>
    <div class="tile"><b>They show whether enforcement is consistent</b>If one library suspends for sleeping and another
      only for threats, the letters show it, library by library.</div>
    <div class="tile"><b>They show where the serious risks are</b>How often letters involve weapons, threats or assaults,
      and at which libraries, points training and building changes where they're needed most.</div>
    <div class="tile"><b>Nobody is counting yet</b>There's no national count of what happens in libraries. Collecting
      letters from many libraries is how to build one. This site counts behaviors; it never tracks individuals.</div>
  </div>
  <div class="row">
    <a class="button amber" href="/records">Request your library's records &rarr;</a>
    <a class="button secondary" href="/">Upload letters</a>
  </div>
</section>

<section style="--accent: var(--violet)">
  <h2><span class="dot"></span>Reading list</h2>
  <p class="muted">Adapted from the supplemental brief <i>Serious Security Risks in Libraries</i> by Nathaniel Merriott (2026).</p>
  <div class="scroll"><table>
    <thead><tr><th>Topic</th><th>Source</th><th>Takeaway</th></tr></thead>
    <tbody>{% for topic, title, url, takeaway in sources %}
      <tr><td class="muted">{{ topic }}</td>
          <td>{% if url %}<a href="{{ url }}" target="_blank" rel="noopener">{{ title }}</a>{% else %}{{ title }}{% endif %}</td>
          <td class="muted">{{ takeaway }}</td></tr>{% endfor %}
    </tbody></table></div>
</section>
</main>
{% endblock %}"""

RECORDS = """{% extends "layout.html" %}
{% block title %}Get the records{% endblock %}
{% block body %}
<header class="pagehead" style="--accent: var(--amber)">
  <span class="eyebrow">Get the records</span>
  <h1>The data exists. <span class="glow">Ask for it.</span></h1>
  <p class="lead">Suspension letters sit in library files across Colorado and the country, and public records laws
  give anyone the right to ask for them. This site is a call to action: request your library's suspension letters,
  upload them here, and their counts join the totals on <a href="/findings">Community Findings</a>. The more libraries
  people request from, the clearer the picture gets.</p>
</header>
<main>

<section style="--accent: var(--coral)">
  <h2><span class="dot"></span>Be ready to go back and forth</h2>
  <p>Records custodians read requests closely, and a vague request, or one that would reveal who a patron is, is easy
  to deny or delay. Expect several emails before you get letters: questions about dates, fee estimates, redactions.
  That's normal. A precise, polite and persistent request usually gets there. The tips below are aimed at the most
  common reasons for denial.</p>
  <div class="tiles">
    <div class="tile"><b>Ask for redactions, not secrecy</b>Colorado keeps information that identifies library users
      confidential (C.R.S. 24-90-119). Offer up front to accept letters with names, addresses and card numbers blacked out.</div>
    <div class="tile"><b>Ask for records that already exist</b>Custodians don't have to create new records. Ask for the
      letters themselves, or an existing suspension log, not for counts they'd have to compile.</div>
    <div class="tile"><b>Be specific</b>Name the library, the kind of record and a date range. "All patron suspension
      letters, January 2024 to December 2025" is easy to fill; "anything about bans" is not.</div>
    <div class="tile"><b>Ask about fees first</b>Ask for an estimate above an amount you choose, and narrow the dates
      if it's too high. Ask for PDFs by email to avoid copy fees.</div>
    <div class="tile"><b>Keep a log</b>Write down when you sent the request and every reply. If the deadline passes,
      send a polite follow-up that names the date.</div>
  </div>
</section>

<section style="--accent: var(--green)">
  <h2><span class="dot"></span>Colorado: the Colorado Open Records Act (CORA)</h2>
  <div class="tiles">
    <div class="tile"><span class="big">Anyone</span><b>can ask</b>Any person may inspect public records. You don't have
      to say why you want them.</div>
    <div class="tile"><span class="big">3 working days</span><b>to answer</b>The custodian can extend that by up to 7
      more working days for extenuating circumstances, but must tell you in writing within the first 3.</div>
    <div class="tile"><span class="big">First hour free</span><b>then up to $41.37 an hour</b>The statewide limit on research
      and retrieval fees since July 1, 2024. Copies cost up to 25&cent; a page, and a deposit may be required.</div>
    <div class="tile"><span class="big">Patron privacy</span><b>names stay confidential</b>Library user records are exempt
      from CORA (C.R.S. 24-90-119), which is why asking for redacted letters matters.</div>
    <div class="tile"><span class="big">If denied</span><b>ask why, in writing</b>You can request a written statement of
      the grounds, citing the law (C.R.S. 24-72-204(4)). To take it to district court you must first give the custodian
      written notice at least 14 days before filing.</div>
  </div>
  <p class="muted small" style="margin-top: 14px">Sources:
    <a href="https://content.leg.colorado.gov/sites/default/files/colorado-open-records-act-cora.pdf" target="_blank" rel="noopener">CORA summary (Colorado Legislative Council)</a>,
    <a href="https://colorado.public.law/statutes/crs_24-72-203" target="_blank" rel="noopener">C.R.S. 24-72-203</a>,
    <a href="https://leg.colorado.gov/publications/colorado-open-records-act-maximum-hourly-research-and-retrieval-fee" target="_blank" rel="noopener">2024 fee limit</a>,
    <a href="https://colorado.public.law/statutes/crs_24-90-119" target="_blank" rel="noopener">C.R.S. 24-90-119 (privacy of library user records)</a>,
    <a href="https://coloradofoic.org/" target="_blank" rel="noopener">Colorado Freedom of Information Coalition</a>.
    This is general information, not legal advice.</p>
</section>

<section style="--accent: var(--amber)">
  <h2><span class="dot"></span>Step by step</h2>
  <div class="steps">
    <div class="step"><span class="num">1</span><b>Pick a library</b>Find who handles its records in the contact list below.</div>
    <div class="step"><span class="num">2</span><b>Send the request</b>Fill in the template below and send it by email or through the library's form.</div>
    <div class="step"><span class="num">3</span><b>Follow up</b>No answer in 3 working days (Colorado)? Send a polite reminder with the date you sent it.</div>
    <div class="step"><span class="num">4</span><b>Work it out</b>Answer questions, approve or narrow the fee estimate, accept redactions.</div>
    <div class="step"><span class="num">5</span><b>Upload &amp; share</b><a href="/">Upload the letters</a>, then share your results on <a href="/findings">Community Findings</a>.</div>
  </div>
</section>

<section style="--accent: var(--teal)" id="template">
  <h2><span class="dot"></span>Request template</h2>
  <p class="muted">Fill in the boxes and the letter updates itself. Copy it into an email or the library's request form.</p>
  <div class="two">
    <div>
      <label for="law">State</label>
      <select id="law"><option value="colorado">Colorado (CORA)</option><option value="other">Another state</option></select>
      <label for="lib">Library</label>
      <input type="text" id="lib" list="libraries" placeholder="e.g. Denver Public Library">
      <datalist id="libraries">{% for x in contacts %}<option value="{{ x.library }}">{% endfor %}</datalist>
      <label for="from">Letters dated from</label><input type="date" id="from">
      <label for="to">through</label><input type="date" id="to">
      <label for="amount">Ask for an estimate if fees will be more than ($)</label><input type="number" id="amount" value="25" min="0">
    </div>
    <div>
      <label for="letter">Your request</label>
      <textarea id="letter" rows="24"></textarea>
      <div class="row"><button class="button" type="button" id="copy">Copy the request</button><span class="muted" id="copied"></span></div>
    </div>
  </div>
</section>

<section style="--accent: var(--violet)" id="tracker">
  <h2><span class="dot"></span>Who is requesting what</h2>
  <p class="muted">Planning a records request, or already sent one? Add it here so others can choose a different
  library, and update it when the letters arrive. No account needed.</p>
  {% if message %}<p class="error">{{ message }}</p>{% endif %}
  <form method="post" action="/records/track" class="fields" style="align-items: end">
    <div><label for="t-name">Your name or nickname (optional)</label>
      <input type="text" id="t-name" name="name" maxlength="40" value="{{ contributor }}" placeholder="Anonymous"></div>
    <div><label for="t-library">Library</label>
      <select id="t-library" name="library" required><option value="">Choose a library</option>
        {% for lib in all_libraries %}<option>{{ lib }}</option>{% endfor %}</select></div>
    <div><label for="t-status">Status</label>
      <select id="t-status" name="status">{% for st in statuses %}<option value="{{ st }}">{{ {"planning": "Planning to request", "requested": "Request sent", "received": "Letters received"}[st] }}</option>{% endfor %}</select></div>
    <div><button class="button" type="submit" style="margin-top: 10px">Save</button></div>
  </form>
  {% if requests %}<div class="scroll" style="margin-top: 14px"><table>
    <thead><tr><th>Who</th><th>Library</th><th>Status</th><th>Updated</th></tr></thead>
    <tbody>{% for r in requests %}<tr><td>{{ r.name }}</td><td>{{ r.library }}</td>
      <td>{{ {"planning": "Planning", "requested": "Request sent", "received": "Letters received"}[r.status] }}</td>
      <td>{{ r.updated_at[:10] }}</td></tr>{% endfor %}</tbody></table></div>
  {% else %}<p class="muted">Nobody has added a request yet.</p>{% endif %}
  <p class="muted small">Libraries not in the list can't be recognized in letters yet, so they aren't listed.</p>
</section>

<section style="--accent: var(--green)" id="contacts">
  <h2><span class="dot"></span>Where to send it: Colorado libraries</h2>
  <p class="muted">Library districts answer requests themselves; city libraries usually go through the city clerk.
  Links checked December 2026. If one moves, search the library's or city's website for "CORA" or "open records".</p>
  <div class="scroll"><table>
    <thead><tr><th>Library</th><th>Who handles requests</th><th>How</th><th>Good to know</th></tr></thead>
    <tbody>{% for x in contacts %}
      <tr><th>{{ x.library }}</th><td>{{ x.who }}</td>
          <td><a href="{{ x.url }}" target="_blank" rel="noopener">{{ x.how }}</a></td><td class="muted">{{ x.note }}</td></tr>{% endfor %}
    </tbody></table></div>
</section>

<section style="--accent: var(--violet)">
  <h2><span class="dot"></span>Other states to look into</h2>
  <p>Every state has a public records law. Forty-eight states and the District of Columbia also have laws that keep
  library user records confidential, and the other two protect them through attorney general opinions, so ask for
  redacted copies everywhere. Some library systems are run by private nonprofits that public records laws may not
  cover; check who runs yours.</p>
  <div class="scroll"><table>
    <thead><tr><th>State</th><th>Law</th><th>First answer due</th><th>Why look here</th></tr></thead>
    <tbody>{% for state, law, deadline, why in states %}
      <tr><th>{{ state }}</th><td>{{ law }}</td><td>{{ deadline }}</td><td class="muted">{{ why }}</td></tr>{% endfor %}
    </tbody></table></div>
  <p class="muted small">Deadlines are for the agency's first response; many can be extended. Check the current law
  before you send a request. Helpful guides:
    <a href="https://www.rcfp.org/open-government-guide/" target="_blank" rel="noopener">Reporters Committee Open Government Guide</a> (every state's law, section by section),
    <a href="https://www.muckrock.com/" target="_blank" rel="noopener">MuckRock</a> (files and tracks requests for you, and shows other people's),
    <a href="https://www.ala.org/advocacy/privacy/statelaws" target="_blank" rel="noopener">ALA: state privacy laws for library records</a>,
    <a href="https://ballotpedia.org/Request_response_times_by_state" target="_blank" rel="noopener">Ballotpedia: response times by state</a>.</p>
</section>

<section class="cta" style="--accent: var(--teal)">
  <div><h2>Got letters back?</h2><p>Upload them to see the report. Their counts are added to the totals on Community
  Findings, and you can share your results there so others can see what you found.</p></div>
  <div class="row" style="margin: 0"><a class="button" href="/">Upload letters</a><a class="button secondary" href="/findings">See Community Findings</a></div>
</section>
</main>
<script>
  // Fill the request letter in from the boxes above it
  const LETTERS = {{ letters|tojson }};
  const box = id => document.getElementById(id);
  const when = value => value ? new Date(value + "T00:00").toLocaleDateString("en-US", {month: "long", day: "numeric", year: "numeric"}) : "";
  function fill() {
    box("letter").value = LETTERS[box("law").value]
      .replace("[LIBRARY]", box("lib").value.trim() || "[LIBRARY NAME]")
      .replace("[FROM]", when(box("from").value) || "[START DATE]")
      .replace("[TO]", when(box("to").value) || "[END DATE]")
      .replace("[AMOUNT]", box("amount").value || "[AMOUNT]");
  }
  ["law", "lib", "from", "to", "amount"].forEach(id => box(id).addEventListener("input", fill));
  box("copy").addEventListener("click", async () => {
    box("letter").select();
    try { await navigator.clipboard.writeText(box("letter").value); box("copied").textContent = "Copied."; }
    catch (e) { document.execCommand("copy"); box("copied").textContent = "Copied."; }
  });
  fill();
</script>
{% endblock %}"""

FINDINGS = """{% extends "layout.html" %}{% from "macros.html" import post_card, progress_bar with context %}
{% block title %}Community Findings{% endblock %}
{% block body %}
<header class="pagehead" style="--accent: var(--teal)">
  <span class="eyebrow">Community Findings</span>
  <h1>What everyone's letters <span class="glow">add up to</span></h1>
  <p class="lead">Running totals from every suspension letter uploaded to this site, and findings people chose to
  share. Letters are deleted as soon as they're analyzed: only their counts are added here. No names, letter text,
  file names or exact dates are kept.</p>
</header>
<main>
{% if message %}<p class="error">{{ message }}</p>{% endif %}

<section style="--accent: var(--green)">
  <h2><span class="dot"></span>Progress: every library in Colorado</h2>
  {{ progress_bar(progress) }}
</section>

<section style="--accent: var(--violet)" id="board">
  <h2><span class="dot"></span>Community Board</h2>
  <p class="muted">Who has added letters, and from which libraries. {{ contributors }}
  {{ "person has" if contributors == 1 else "people have" }} contributed so far. Only counts are shown: the letters
  themselves are deleted after they're analyzed.</p>
  {% if board %}<ul class="board">{% for b in board %}
    <li id="upload-{{ b.id }}"><span><span class="who">{{ b.name }}</span>
        <span class="what"> added {{ b.letters }} {{ "letter" if b.letters == 1 else "letters" }}{% if b.title %}: &ldquo;{{ b.title }}&rdquo;{% endif %}</span></span>
      <span class="when">{{ b.created_at[:10] }}</span>
      <span class="libs">{% for lib, n in b.libraries.items() %}{{ lib }} ({{ n }}){{ ", " if not loop.last }}{% endfor %}</span></li>{% endfor %}
  </ul>{% else %}<p class="muted">Nobody has uploaded letters yet. <a href="/">Be the first</a>.</p>{% endif %}
</section>

{% if comparison %}
<section style="--accent: var(--coral)" id="compare">
  <h2><span class="dot"></span>Compare libraries</h2>
  <p class="muted">For each library with letters: its most common reason, and how many of its letters were for Severe
  behavior (weapons, physical abuse, sexual misconduct, threats, property damage). Libraries with only a few letters
  can look very different from each other just by chance.</p>
  <div class="scroll"><table>
    <thead><tr><th>Library</th><th>Letters</th><th>Most common reason</th><th>Severe</th></tr></thead>
    <tbody>{% for r in comparison %}
      <tr><td>{{ r.library }}</td><td>{{ r.letters }}</td><td>{{ r.top_reason }} ({{ r.top_count }})</td>
          <td><span class="meter"><i style="width: {{ r.severe_share }}%"></i></span> {{ r.severe_share }}%</td></tr>{% endfor %}
    </tbody></table></div>
</section>
{% endif %}

<section style="--accent: var(--amber)">
  <h2><span class="dot"></span>Records requests in progress</h2>
  {% set waiting = requests|rejectattr("status", "equalto", "received")|list %}
  {% if waiting %}<p class="muted">Letters people have asked for and are waiting on, so others can pick a different library.</p>
  <ul class="board">{% for r in waiting[:15] %}
    <li><span><span class="who">{{ r.name }}</span><span class="what"> {{ "is planning a request to" if r.status == "planning" else "requested letters from" }} {{ r.library }}</span></span>
      <span class="when">{{ r.updated_at[:10] }}</span></li>{% endfor %}
  </ul>{% else %}<p class="muted">No requests are being tracked yet.</p>{% endif %}
  <p><a href="/records#tracker">Add yours on the Get the records tab &rarr;</a></p>
</section>

<section class="cta" style="--accent: var(--amber)">
  <div><h2>Help build the picture</h2>
  <p>Every collection of letters makes these numbers more complete. Don't have letters yet? Public records laws let
  you request them: the Get the records tab shows how, with a request template and who to send it to.</p></div>
  <div class="row" style="margin: 0"><a class="button amber" href="/records">Get the records</a><a class="button" href="/">Upload letters</a></div>
</section>

{% set s = combined.summary %}
<section style="--accent: var(--teal)">
  <h2><span class="dot"></span>All letters so far</h2>
  {% if combined.preview %}<p class="notice">Nobody has uploaded letters yet, so this is a preview made from the
  {{ s.letters }} made-up sample letters. Real numbers replace it with the first upload.</p>
  {% elif combined.updated %}<p class="muted">Last updated {{ combined.updated[:10] }}.</p>{% endif %}
  <div class="cards">
    <div class="card"><b>{{ s.letters }}</b>letters</div>
    <div class="card"><b>{{ s.libraries|length }}</b>{{ "library" if s.libraries|length == 1 else "libraries" }}</div>
    <div class="card"><b>{{ combined.uploads }}</b>{{ "upload" if combined.uploads == 1 else "uploads" }}</div>
    <div class="card"><b class="words">{{ (s.reasons|list|first) or "-" }}</b>most common reason</div>
    <div class="card"><b>{{ s.tiers.get("Severe", 0) }}</b>letters for Severe behavior</div>
  </div>
  {% if combined.images.library %}
  <div class="two" style="margin-top: 16px">
    <div><h3>Letters per library</h3><img class="chart" src="{{ combined.images.library }}" alt="Bar chart of letters per library"></div>
    <div>{% if combined.images.reason %}<h3>Most serious reason per letter</h3><img class="chart" src="{{ combined.images.reason }}" alt="Bar chart of reasons">{% endif %}</div>
  </div>
  <div class="two" style="margin-top: 16px">
    <div>{% if combined.images.tier %}<h3>Letters per severity tier</h3><img class="chart" src="{{ combined.images.tier }}" alt="Bar chart of severity tiers">{% endif %}</div>
    <div>{% if combined.images.month %}<h3>Letters per month</h3><img class="chart" src="{{ combined.images.month }}" alt="Line chart of letters per month">{% endif %}</div>
  </div>
  {% endif %}
  <p class="muted">How these totals are kept: when letters are uploaded, the site analyzes them, adds their counts here
  (letters per library, reason, severity tier and month) and deletes the files. It remembers only a fingerprint of
  each file, a code that can't be turned back into the letter, so the same letter is never counted twice. The
  sample letters are never counted.</p>
</section>

<section style="--accent: var(--green)">
  <h2><span class="dot"></span>Shared findings ({{ posts|length }})</h2>
  <p class="muted">Shared from the report page by the person who uploaded the letters, so you can see what one library
  or collection looks like. Each collection of letters can be shared once.</p>
  <div class="posts">{% for p in posts %}{{ post_card(p) }}{% endfor %}</div>
</section>
</main>
{% endblock %}"""

HOW = """{% extends "layout.html" %}
{% block title %}How it works{% endblock %}
{% block css %}{{ code_css }}
  .code, .code pre, .codetable { background: #18181a !important; margin: 0; }
  .codetable { width: auto; border-collapse: collapse; }
  .codetable td { border: 0; padding: 0 12px; }
  .code pre { font-family: ui-monospace, Menlo, Consolas, monospace; line-height: 1.5; }
  .linenos pre, .linenos { color: #4e6a5d !important; background: #18181a !important; user-select: none; }
{% endblock %}
{% block body %}
<header class="pagehead" style="--accent: var(--violet)">
  <span class="eyebrow">How it works</span>
  <h1>From a stack of letters to <span class="glow">a report</span></h1>
  <p class="lead">Each letter goes through these steps. The function that does each step is named on it; open a file
  below to read its code.</p>
</header>
<main>
<section id="how" style="--accent: var(--violet)">
  <h2><span class="dot"></span>The steps</h2>
  <div class="steps">
    <div class="step"><span class="num">1</span><b>Read the letter</b>Text is pulled out of each PDF or TXT file. <code>get_text()</code></div>
    <div class="step"><span class="num">2</span><b>Find the library</b>The first library name in the letter, usually the letterhead. <code>find_library()</code></div>
    <div class="step"><span class="num">3</span><b>Cut to the incident</b>Only the incident description is kept, so standard wording isn't counted. <code>what_happened()</code></div>
    <div class="step"><span class="num">4</span><b>Match keywords</b>Regular expressions find the 31 behavior groups, with context rules. <code>reasons_in()</code></div>
    <div class="step"><span class="num">5</span><b>Rank severity</b>Each letter counts once, under its most serious reason. <code>most_serious()</code></div>
    <div class="step"><span class="num">6</span><b>Analyze &amp; chart</b>pandas builds the statistics; Matplotlib draws the charts. <code>statistics()</code>, <code>charts()</code></div>
    <div class="step"><span class="num">7</span><b>Count, then delete</b>Each new letter's counts join the Community Findings totals; the files are deleted. <code>findings.add()</code></div>
    <div class="step"><span class="num">8</span><b>Share safely</b>Only counts are kept or shared: no names, text or exact dates. <code>public_summary()</code></div>
  </div>
</section>
<section style="--accent: var(--green)">
  <h2><span class="dot"></span>The code</h2>
  {% for file in listings %}
  <details class="file">
    <summary><span class="fname">{{ file.name }}</span><span class="lines">{{ file.lines }} lines</span>
      <span class="desc">{{ file.description }}</span></summary>
    <div class="codebox">
      <a class="raw" href="/source/{{ file.name }}" target="_blank">Open as plain text</a>
      {{ file.html }}
    </div>
  </details>
  {% endfor %}
</section>
</main>
{% endblock %}"""

ADMIN_LOGIN = """{% extends "layout.html" %}
{% block title %}Admin{% endblock %}
{% block body %}
<header class="pagehead" style="--accent: var(--violet)">
  <span class="eyebrow">Administrator</span>
  <h1>Community Findings: admin</h1>
</header>
<main>
<section style="--accent: var(--violet); max-width: 520px">
  {% if not enabled %}
    <p>The admin pages are turned off because no admin password is set. Set the <code>ADMIN_PASSWORD</code>
    environment variable and restart the app to turn them on.</p>
  {% else %}
    <form method="post" action="/admin/login">
      <label for="password">Admin password</label>
      <input type="password" id="password" name="password" autocomplete="current-password" required autofocus>
      <div class="row"><button class="button" type="submit">Log in</button></div>
    </form>
  {% endif %}
  {% if error %}<p class="error">{{ error }}</p>{% endif %}
</section>
</main>
{% endblock %}"""

ADMIN = """{% extends "layout.html" %}
{% block title %}Admin{% endblock %}
{% block body %}
<header class="pagehead" style="--accent: var(--violet)">
  <span class="eyebrow">Administrator</span>
  <h1>Community Findings: admin</h1>
  <p class="lead">The running totals and the shared findings. No letters are kept, so there are none to see here:
  each upload is deleted as soon as its counts are added.</p>
  <form method="post" action="/admin/logout"><button class="button secondary small" type="submit">Log out</button></form>
</header>
<main>
{% if temporary %}<p class="error">The totals and shared findings are on temporary storage. On Render's free plan they
are erased whenever the site restarts, redeploys or goes to sleep. To keep them, move to a paid instance with a
persistent disk (see README.md).</p>{% endif %}

<section style="--accent: var(--violet)">
  <h2><span class="dot"></span>Totals</h2>
  <div class="cards">
    <div class="card"><b>{{ totals.letters }}</b>letters counted</div>
    <div class="card"><b>{{ totals.uploads }}</b>{{ "upload" if totals.uploads == 1 else "uploads" }}</div>
    <div class="card"><b>{{ totals.libraries|length }}</b>{{ "library" if totals.libraries|length == 1 else "libraries" }}</div>
    <div class="card"><b>{{ posts|length }}</b>{{ "shared finding" if posts|length == 1 else "shared findings" }}</div>
  </div>
  {% if unknown %}<p class="notice">{{ unknown }} {{ "letter" if unknown == 1 else "letters" }} came from a library the
  site doesn't recognize, so {{ "it doesn't" if unknown == 1 else "they don't" }} count toward the progress bar. To fix
  that, add the library's name to <code>colorado_libraries.py</code>. (The letters themselves aren't kept, so the site
  can't show which library they were from.)</p>{% endif %}
  <p class="muted">{% if totals.updated %}Last updated {{ totals.updated[:16]|replace("T", " ") }}.{% else %}Nothing has been uploaded yet.{% endif %}</p>
  <form method="post" action="/admin/start-over"
        onsubmit="return confirm('Set every total back to zero? Shared findings stay. This cannot be undone.')">
    <button class="button danger small" type="submit">Start the totals over</button>
    <span class="muted small">For example after test uploads. Also clears the Community Board; shared findings are not touched.</span>
  </form>
</section>

<section style="--accent: var(--green)">
  <h2><span class="dot"></span>Community Board</h2>
  {% if board %}<div class="scroll"><table>
    <thead><tr><th>Added</th><th>Name</th><th>Title</th><th>Letters</th><th></th></tr></thead>
    <tbody>{% for b in board %}
      <tr><td>{{ b.created_at[:16]|replace("T", " ") }}</td><td>{{ b.name }}</td><td>{{ b.title }}</td><td>{{ b.letters }}</td>
          <td><form method="post" action="/admin/board/{{ b.id }}/delete" onsubmit="return confirm('Take this upload off the Community Board? Its letters stay in the totals.')">
              <button class="button danger small" type="submit">Remove</button></form></td></tr>{% endfor %}
    </tbody></table></div>{% else %}<p class="muted">Nobody has uploaded letters yet.</p>{% endif %}
</section>

<section style="--accent: var(--amber)">
  <h2><span class="dot"></span>Request tracker</h2>
  {% if requests %}<div class="scroll"><table>
    <thead><tr><th>Updated</th><th>Who</th><th>Library</th><th>Status</th><th></th></tr></thead>
    <tbody>{% for r in requests %}
      <tr><td>{{ r.updated_at[:16]|replace("T", " ") }}</td><td>{{ r.name }}</td><td>{{ r.library }}</td><td>{{ r.status }}</td>
          <td><form method="post" action="/admin/request/{{ r.id }}/delete" onsubmit="return confirm('Take this line off the request tracker?')">
              <button class="button danger small" type="submit">Remove</button></form></td></tr>{% endfor %}
    </tbody></table></div>{% else %}<p class="muted">Nobody has added a request yet.</p>{% endif %}
</section>

<section style="--accent: var(--teal)">
  <h2><span class="dot"></span>Shared findings</h2>
  {% if posts %}<div class="scroll"><table>
    <thead><tr><th>Shared</th><th>Title</th><th>From</th><th>By</th><th>Letters</th><th></th></tr></thead>
    <tbody>{% for p in posts %}
      <tr><td>{{ p.created_at[:16]|replace("T", " ") }}</td><td>{{ p.title }}{% if p.example %} <span class="badge">example</span>{% endif %}</td>
          <td>{{ p.place }}</td><td>{{ p.author or "Anonymous" }}</td><td>{{ p.summary.letters }}</td>
          <td>{% if p.example %}<span class="muted small">always shown</span>{% else %}
              <form method="post" action="/admin/post/{{ p.id }}/delete" onsubmit="return confirm('Take this finding off Community Findings?')">
              <button class="button danger small" type="submit">Delete</button></form>{% endif %}</td></tr>{% endfor %}
    </tbody></table></div>{% else %}<p class="muted">Nothing shared yet.</p>{% endif %}
</section>
</main>
{% endblock %}"""

# Every template, by the name app.py asks for
TEMPLATES = {
    "layout.html": LAYOUT, "macros.html": MACROS, "analyze.html": ANALYZE, "why.html": WHY,
    "records.html": RECORDS, "findings.html": FINDINGS, "how.html": HOW,
    "admin_login.html": ADMIN_LOGIN, "admin.html": ADMIN,
}
