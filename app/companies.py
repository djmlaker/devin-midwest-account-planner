"""Fortune 500 companies headquartered in MN, IL, WI and IA (2026 Fortune 500 list).

Rank sources: Star Tribune (MN, 2026), Illinois DCEO (IL, 2026), BizTimes/Dealroom (WI), Fortune (IA).
`workday` = (tenant, cluster, site) for the public Workday careers API, when the company uses one.
"""

COMPANIES = [
    # Minnesota
    dict(id="unh", name="UnitedHealth Group", state="MN", hq="Minnetonka, MN", rank=3, ticker="UNH", cik=731766, industry="Health care & insurance"),
    dict(id="tgt", name="Target", state="MN", hq="Minneapolis, MN", rank=42, ticker="TGT", cik=27419, industry="Retail", workday=("target", "wd5", "targetcareers")),
    dict(id="usb", name="U.S. Bancorp", state="MN", hq="Minneapolis, MN", rank=110, ticker="USB", cik=36104, industry="Banking", workday=("usbank", "wd1", "US_Bank_Careers")),
    dict(id="bby", name="Best Buy", state="MN", hq="Richfield, MN", rank=113, ticker="BBY", cik=764478, industry="Retail"),
    dict(id="chs", name="CHS Inc.", state="MN", hq="Inver Grove Heights, MN", rank=130, ticker="CHSCP", cik=823277, industry="Agriculture & energy"),
    dict(id="mmm", name="3M", state="MN", hq="St. Paul, MN", rank=183, ticker="MMM", cik=66740, industry="Industrial manufacturing", workday=("3m", "wd1", "Search")),
    dict(id="gis", name="General Mills", state="MN", hq="Minneapolis, MN", rank=227, ticker="GIS", cik=40704, industry="Consumer packaged goods", workday=("genmills", "wd1", "GMI_External_Careers")),
    dict(id="amp", name="Ameriprise Financial", state="MN", hq="Minneapolis, MN", rank=230, ticker="AMP", cik=820027, industry="Financial services", workday=("ameriprise", "wd5", "Ameriprise")),
    dict(id="lol", name="Land O'Lakes", state="MN", hq="Arden Hills, MN", rank=273, ticker=None, cik=None, industry="Agriculture cooperative", workday=("landolakes", "wd1", "LandOLakes")),
    dict(id="chrw", name="C.H. Robinson", state="MN", hq="Eden Prairie, MN", rank=277, ticker="CHRW", cik=1043277, industry="Logistics", workday=("chrobinson", "wd5", "chrobinson")),
    dict(id="ecl", name="Ecolab", state="MN", hq="St. Paul, MN", rank=280, ticker="ECL", cik=31462, industry="Chemicals & services", workday=("ecolab", "wd1", "Ecolab_External")),
    dict(id="xel", name="Xcel Energy", state="MN", hq="Minneapolis, MN", rank=306, ticker="XEL", cik=72903, industry="Utilities", workday=("xcelenergy", "wd1", "External")),
    dict(id="hrl", name="Hormel Foods", state="MN", hq="Austin, MN", rank=363, ticker="HRL", cik=48465, industry="Consumer packaged goods"),
    dict(id="thrivent", name="Thrivent", state="MN", hq="Minneapolis, MN", rank=387, ticker=None, cik=None, industry="Insurance & financial services", workday=("thrivent", "wd5", "External")),
    dict(id="securian", name="Securian Financial", state="MN", hq="St. Paul, MN", rank=457, ticker=None, cik=None, industry="Insurance & financial services", workday=("hq", "wd12", "Securian_External")),
    dict(id="solv", name="Solventum", state="MN", hq="Maplewood, MN", rank=468, ticker="SOLV", cik=1964738, industry="Medical technology", workday=("healthcare", "wd1", "Search")),
    dict(id="fast", name="Fastenal", state="MN", hq="Winona, MN", rank=475, ticker="FAST", cik=815556, industry="Industrial distribution"),
    dict(id="apg", name="APi Group", state="MN", hq="New Brighton, MN", rank=486, ticker="APG", cik=1796209, industry="Safety & specialty services"),
    # Illinois
    dict(id="statefarm", name="State Farm", state="IL", hq="Bloomington, IL", rank=32, ticker=None, cik=None, industry="Insurance"),
    dict(id="adm", name="Archer Daniels Midland", state="IL", hq="Chicago, IL", rank=58, ticker="ADM", cik=7084, industry="Agriculture & food processing"),
    dict(id="all", name="Allstate", state="IL", hq="Northbrook, IL", rank=64, ticker="ALL", cik=899051, industry="Insurance", workday=("allstate", "wd5", "allstate_careers")),
    dict(id="abbv", name="AbbVie", state="IL", hq="North Chicago, IL", rank=77, ticker="ABBV", cik=1551152, industry="Pharmaceuticals"),
    dict(id="ual", name="United Airlines", state="IL", hq="Chicago, IL", rank=81, ticker="UAL", cik=100517, industry="Airlines", workday=("uaa", "wd12", "EXT")),
    dict(id="de", name="Deere & Company", state="IL", hq="Moline, IL", rank=102, ticker="DE", cik=315189, industry="Industrial machinery"),
    dict(id="abt", name="Abbott Laboratories", state="IL", hq="Abbott Park, IL", rank=107, ticker="ABT", cik=1800, industry="Medical technology", workday=("abbott", "wd5", "abbottcareers")),
    dict(id="usfd", name="US Foods", state="IL", hq="Rosemont, IL", rank=121, ticker="USFD", cik=1665918, industry="Food distribution", workday=("usfoods", "wd1", "usfoodscareersExternal")),
    dict(id="mdlz", name="Mondelez International", state="IL", hq="Chicago, IL", rank=122, ticker="MDLZ", cik=1103982, industry="Consumer packaged goods", workday=("mdlz", "wd3", "External")),
    dict(id="mdln", name="Medline", state="IL", hq="Northfield, IL", rank=159, ticker="MDLN", cik=2046386, industry="Medical supplies", workday=("medline", "wd5", "Medline")),
    dict(id="mcd", name="McDonald's", state="IL", hq="Chicago, IL", rank=170, ticker="MCD", cik=63908, industry="Restaurants"),
    dict(id="jll", name="Jones Lang LaSalle", state="IL", hq="Chicago, IL", rank=175, ticker="JLL", cik=1037976, industry="Real estate services", workday=("jll", "wd1", "jllcareers")),
    dict(id="khc", name="Kraft Heinz", state="IL", hq="Chicago, IL", rank=184, ticker="KHC", cik=1637459, industry="Consumer packaged goods", workday=("heinz", "wd1", "KraftHeinz_Careers")),
    dict(id="exc", name="Exelon", state="IL", hq="Chicago, IL", rank=189, ticker="EXC", cik=1109357, industry="Utilities"),
    dict(id="cdw", name="CDW", state="IL", hq="Vernon Hills, IL", rank=205, ticker="CDW", cik=1402057, industry="IT solutions", workday=("cdw", "wd5", "Careers")),
    dict(id="gehc", name="GE HealthCare", state="IL", hq="Chicago, IL", rank=217, ticker="GEHC", cik=1932393, industry="Medical technology", workday=("gehc", "wd5", "GEHC_ExternalSite")),
    dict(id="gww", name="W.W. Grainger", state="IL", hq="Lake Forest, IL", rank=248, ticker="GWW", cik=277135, industry="Industrial distribution"),
    dict(id="itw", name="Illinois Tool Works", state="IL", hq="Glenview, IL", rank=281, ticker="ITW", cik=49826, industry="Industrial manufacturing", workday=("itw", "wd5", "External")),
    dict(id="ntrs", name="Northern Trust", state="IL", hq="Chicago, IL", rank=317, ticker="NTRS", cik=73124, industry="Banking & wealth management", workday=("ntrs", "wd1", "northerntrust")),
    dict(id="ajg", name="Arthur J. Gallagher", state="IL", hq="Rolling Meadows, IL", rank=327, ticker="AJG", cik=354190, industry="Insurance brokerage"),
    dict(id="ulta", name="Ulta Beauty", state="IL", hq="Bolingbrook, IL", rank=355, ticker="ULTA", cik=1403568, industry="Retail"),
    dict(id="msi", name="Motorola Solutions", state="IL", hq="Chicago, IL", rank=378, ticker="MSI", cik=68505, industry="Communications technology", workday=("motorolasolutions", "wd5", "Careers")),
    dict(id="cag", name="Conagra Brands", state="IL", hq="Chicago, IL", rank=381, ticker="CAG", cik=23217, industry="Consumer packaged goods", workday=("conagrabrands", "wd1", "Careers_US")),
    dict(id="bax", name="Baxter International", state="IL", hq="Deerfield, IL", rank=382, ticker="BAX", cik=10456, industry="Medical technology", workday=("baxter", "wd1", "baxter")),
    dict(id="tap", name="Molson Coors", state="IL", hq="Chicago, IL", rank=390, ticker="TAP", cik=24545, industry="Beverages"),
    dict(id="ace", name="Ace Hardware", state="IL", hq="Oak Brook, IL", rank=419, ticker=None, cik=None, industry="Retail cooperative", workday=("acehardware", "wd1", "External")),
    dict(id="ori", name="Old Republic International", state="IL", hq="Chicago, IL", rank=439, ticker="ORI", cik=74260, industry="Insurance"),
    dict(id="pkg", name="Packaging Corp. of America", state="IL", hq="Lake Forest, IL", rank=445, ticker="PKG", cik=75677, industry="Packaging"),
    dict(id="dov", name="Dover", state="IL", hq="Downers Grove, IL", rank=484, ticker="DOV", cik=29905, industry="Industrial manufacturing", workday=("dover", "wd103", "Dover")),
    # Wisconsin
    dict(id="nm", name="Northwestern Mutual", state="WI", hq="Milwaukee, WI", rank=109, ticker=None, cik=None, industry="Insurance & financial services", workday=("northwesternmutual", "wd5", "CORPORATE-CAREERS")),
    dict(id="amfam", name="American Family Insurance", state="WI", hq="Madison, WI", rank=202, ticker=None, cik=None, industry="Insurance", workday=("amfam", "wd1", "Careers")),
    dict(id="fisv", name="Fiserv", state="WI", hq="Milwaukee, WI", rank=204, ticker="FISV", cik=798354, industry="Financial technology", workday=("fiserv", "wd5", "EXT")),
    dict(id="man", name="ManpowerGroup", state="WI", hq="Milwaukee, WI", rank=232, ticker="MAN", cik=871763, industry="Workforce solutions"),
    dict(id="kss", name="Kohl's", state="WI", hq="Menomonee Falls, WI", rank=261, ticker="KSS", cik=885639, industry="Retail", workday=("kohls", "wd504", "kohlscareers")),
    dict(id="osk", name="Oshkosh", state="WI", hq="Oshkosh, WI", rank=393, ticker="OSK", cik=775158, industry="Industrial machinery", workday=("oshkoshcorporation", "wd5", "Oshkosh")),
    dict(id="wec", name="WEC Energy Group", state="WI", hq="Milwaukee, WI", rank=424, ticker="WEC", cik=783325, industry="Utilities"),
    dict(id="rok", name="Rockwell Automation", state="WI", hq="Milwaukee, WI", rank=461, ticker="ROK", cik=1024478, industry="Industrial automation", workday=("rockwellautomation", "wd1", "External_Rockwell_Automation")),
    # Iowa
    dict(id="pfg", name="Principal Financial Group", state="IA", hq="Des Moines, IA", rank=263, ticker="PFG", cik=1126328, industry="Insurance & financial services"),
    dict(id="casy", name="Casey's General Stores", state="IA", hq="Ankeny, IA", rank=282, ticker="CASY", cik=726958, industry="Retail"),
]

BY_ID = {c["id"]: c for c in COMPANIES}

# Search phrase + required title tokens for news, where the plain name is ambiguous.
NEWS_ALIAS = {
    "tgt": ("Target Corp", ["target"]), "chs": ("CHS Inc", ["chs"]), "dov": ("Dover Corporation", ["dover"]),
    "pfg": ("Principal Financial", ["principal"]), "abt": ("Abbott", ["abbott"]), "osk": ("Oshkosh Corporation", ["oshkosh"]),
    "bax": ("Baxter International", ["baxter"]), "de": ("John Deere", ["deere"]), "ual": ("United Airlines", ["united"]),
    "mmm": ("3M", ["3m"]), "gww": ("Grainger", ["grainger"]), "usb": ("U.S. Bank", ["bank"]), "mcd": ("McDonald's", ["mcdonald"]),
    "amfam": ("American Family Insurance", ["american family"]), "nm": ("Northwestern Mutual", ["northwestern mutual"]),
    "man": ("ManpowerGroup", ["manpower"]), "casy": ("Casey's", ["casey"]), "kss": ("Kohl's", ["kohl"]),
    "jll": ("JLL", ["jll"]), "tap": ("Molson Coors", ["molson"]), "msi": ("Motorola Solutions", ["motorola"]),
    "lol": ("Land O'Lakes", ["land"]), "ace": ("Ace Hardware", ["ace"]), "pkg": ("Packaging Corporation of America", ["packaging"]),
    "ori": ("Old Republic", ["old republic"]), "ajg": ("Gallagher", ["gallagher"]), "apg": ("APi Group", ["api group"]),
    "gehc": ("GE HealthCare", ["ge healthcare"]), "unh": ("UnitedHealth", ["unitedhealth"]), "mdlz": ("Mondelez", ["mondelez"]),
    "khc": ("Kraft Heinz", ["kraft heinz"]), "itw": ("Illinois Tool Works", ["illinois tool works", "itw"]), "fisv": ("Fiserv", ["fiserv"]),
    "rok": ("Rockwell Automation", ["rockwell"]), "wec": ("WEC Energy", ["wec"]), "xel": ("Xcel Energy", ["xcel"]),
    "usfd": ("US Foods", ["us foods"]), "solv": ("Solventum", ["solventum"]), "securian": ("Securian", ["securian"]),
}
