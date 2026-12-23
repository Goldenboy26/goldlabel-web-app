from fastapi import HTTPException
from sqlalchemy.exc import OperationalError

from app.database import SessionLocal
from app.models.models import SupermarketMapping
from converter.clasess.ever_plus_class import EverPlus
from converter.clasess.sm_class import SM
from converter.clasess.super8_class import Super8
from converter.clasess.suysing_class import SuySing
from converter.clasess.ultramega import Ultramega



def get_supermarket_rows(market: str):
    try:
        with SessionLocal() as db:
            return (
                db.query(SupermarketMapping)
                .filter(SupermarketMapping.is_active == True)
                .filter(SupermarketMapping.market == market.upper())
                .order_by(SupermarketMapping.updated_at.desc())
                .all()
            )
    except OperationalError:
        raise HTTPException(status_code=500, detail="Database is unreachable")

SUPER_8 = Super8.get_super8_stores(get_supermarket_rows("SUPER8"))

SUPER_8 = {
    'AXIS': {
        'cardcode': 'C14-10752',
        'cardname': 'SUPER 8 RETAIL SYSTEMS INC.',
        'address': 'WAREHOUSE #7-10 AXIS ROAD, KALAWAAN SUR, PASIG CITY 1602',
    },
    'CANLUBANG': {
        'cardcode': 'C14-10752',
        'cardname': 'SUPER 8 RETAIL SYSTEMS INC.',
        'address': 'SITIO CERES 3, SILANGAN INDUSTRIAL PARK RD, CANLUBANG, CALAMBA, LAGUNA 4027',
    },
    'North DC Malolos': {
        'cardcode': 'C14-10752',
        'cardname': 'SUPER 8 RETAIL SYSTEMS INC.',
        'address': '135 CALLE MALUSAC, BRGY. SAN PABLO , MALOLOS, BULACAN 3000',
    }
}

EVER_PLUS_STORES = EverPlus.get_ever_stores(get_supermarket_rows("EVER"))

# EVER_PLUS_STORES = {
#     "C11-08358": "EVER COMMONWEALTH CENTER, INC. - COMMONWEALTH",
#     "C17-22864": "EVER PLUS SUPERSTORE , INC. - BAESA",
#     "C22-01547": "EVER PLUS SUPERSTORE INC - BAGBAG",
#     "C25-02476": "EVER PLUS SUPERSTORE INC. - CATMON",
#     "C23-01905": "EVER PLUS SUPERSTORE INC. - GAGALANGIN",
#     "C23-01904": "EVER PLUS SUPERSTORE INC. - MUZON",
#     "C18-23101": "EVER PLUS SUPERSTORE, INC. - ARLEGUI",
#     "C22-01197": "EVER PLUS SUPERSTORE, INC. - BAGONG SILANG",
#     "C19-00255": "EVER PLUS SUPERSTORE, INC. - BAGUMBAYAN",
#     "C19-00278": "EVER PLUS SUPERSTORE, INC. - BAGUMBONG",
#     "C22-01198": "EVER PLUS SUPERSTORE, INC. - DALANDANAN",
#     "C14-10353": "EVER PLUS SUPERSTORE, INC. - FOREST HILL",
#     "C15-10980": "EVER PLUS SUPERSTORE, INC. - MAYPAJO",
#     "C21-00875": "EVER PLUS SUPERSTORE, INC. - MAYSAN",
#     "C24-02002": "EVER PLUS SUPERSTORE, INC. - METRO PLAZA",
#     "C21-00848": "EVER PLUS SUPERSTORE, INC. - MORNING BREEZE",
#     "C15-11074": "EVER PLUS SUPERSTORE, INC. - PENAFRANCIA",
#     "C19-00259": "EVER PLUS SUPERSTORE, INC. - PINAGBUHATAN",
#     "C17-22874": "EVER PLUS SUPERSTORE, INC. - RETIRO",
#     "C15-11223": "EVER PLUS SUPERSTORE, INC. - SAUYO",
#     "C16-12513": "EVER PLUS SUPERSTORE, INC. - TALIPAPA",
#     "C14-10181": "EVER PLUS SUPERSTORE, INC. - TRECE MARTIRES",
#     "C16-12288": "EVER PLUS SUPERSTORE, INC. - VICAS",
#     "C19-00257": "EVER PLUS SUPERSTORE, INC. - YUSECO",
#     "C19-00258": "EVER PLUS SUPERSTORE, INC. - ZAPOTE",
#     "C13-09812": "EVER PLUS SUPERSTORE, INC. - 10TH AVE.",
#     "C14-10868": "EVER PLUS SUPERSTORE, INC.- 4TH ESTATE",
#     "C12-09108": "EVER PLUS SUPERSTORE, INC. -CAINTA",
#     "C16-11757": "EVER PLUS SUPERSTORE, INC.- CAVITE",
#     "C12-09105": "EVER PLUS SUPERSTORE, INC. - GEN. T DE LEON",
#     "C11-08360": "EVER PLUS SUPERSTORE, INC. - KAYBIGA",
#     "C13-09866": "EVER PLUS SUPERSTORE, INC.- LANGARAY",
#     "C16-12223": "EVER PLUS SUPERSTORE, INC.- MALIGAYA",
#     "C12-09102": "EVER PLUS SUPERSTORE, INC. - MARULAS",
#     "C11-08356": "EVER PLUS SUPERSTORE, INC. - MASANGKAY",
#     "C12-09104": "EVER PLUS SUPERSTORE, INC. - NAVOTAS",
#     "C12-09107": "EVER PLUS SUPERSTORE, INC. - PACO",
#     "C12-09109": "EVER PLUS SUPERSTORE, INC. - PANDACAN",
#     "C12-09101": "EVER PLUS SUPERSTORE, INC. - PANGHULO",
#     "C11-08355": "EVER PLUS SUPERSTORE, INC. - PARANG",
#     "C13-09817": "EVER PLUS SUPERSTORE, INC. - PATEROS",
#     "C14-10849": "EVER PLUS SUPERSTORE, INC. - POLO",
#     "C13-09863": "EVER PLUS SUPERSTORE, INC. -QUIRINO",
#     "C13-09394": "EVER PLUS SUPERSTORE, INC. - SAN MATEO",
#     "C12-09106": "EVER PLUS SUPERSTORE, INC. - SAPANG PALAY",
#     "C11-08363": "EVER PLUS SUPERSTORE, INC. - SUCAT",
#     "C13-09452": "EVER PLUS SUPERSTORE, INC. - TONDO",
#     "C11-08359": "EVER PLUS SUPERSTORE, INC. - TRABAJO",
#     "C13-09621": "EVER PLUS SUPERSTORE, INC. - 11TH AVE",
#     "C13-09618": "EVER PLUS SUPERSTORE, INC. - BANGKAL",
#     "C13-09623": "EVER PLUS SUPERSTORE, INC. - CONCEPCION",
#     "C13-09624": "EVER PLUS SUPERSTORE, INC. - HERMOSA",
#     "C13-09620": "EVER PLUS SUPERSTORE, INC. - PALIPARAN",
#     "C13-09622": "EVER PLUS SUPERSTORE, INC. - PEARL DRIVE",
#     "C13-09619": "EVER PLUS SUPERSTORE, INC. - ROCES",
#     "C13-09625": "EVER PLUS SUPERSTORE, INC. - SANTOLAN"
# }

SUY_SING_STORES = SuySing.get_suysing_stores(get_supermarket_rows("SYSNG"))

# SUY_SING_STORES = {
#     'cardcode': 'C14-10364',
#     'cardname': 'SUY SING COMMERCIAL CORP.',
#     'BINONDO': 'SUY SING COMMERCIAL CORP. - BINONDO',
#     'MEYCAUAYAN': 'SUY SING COMMERCIAL CORP. - MEYCAUAYAN',
#     'PANGASINAN': 'SUY SING COMMERCIAL CORP. - PANGASINAN',
#     'PARANAQUE': 'SUY SING COMMERCIAL CORP. - PARAÑAQUE',
#     'TAGUIG': 'SUY SING COMMERCIAL CORP. - TAGUIG'
# }

SM_STORES = SM.get_sm_stores(rows=get_supermarket_rows("SM"))

SM_STORES = {}
def refresh_sm_stores():
    rows = get_supermarket_rows("SM")
    SM_STORES.clear()
    SM_STORES.update(SM.get_sm_stores(rows))

refresh_sm_stores()

# SM_STORES = {
#     "PSI FREE CHOICE MART": {
#         "CardCode": "C16-12092",
#         "CardName": "PASIG SUPERMARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo ACACIA EST": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo AIR MALL": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo ALAMINOS PANGASINAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo ALAPAN IMUS CAVITE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo AMADEO CAVITE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo AMANG RODRIGUEZ": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo AMIGO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo AMULUNG CAGAYAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo ANGONO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo ANGONO 2": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo ANONAS": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo ANTIPOLO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo CHERRY SUMULONG": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo APALIT": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo APARRI CAGAYAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo ARANETACNTR": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo ARCC BACOOR": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo ARDI CAINTA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo ARINGAY LA UNION": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo ASINGAN PANGASINAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo BACACAY ALBAY": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#
#     "SMCo BAGBAGUIN CALOOCAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo BALIWAG": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo BAMBANG, NUEVA VIZCAYA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo BANAWE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo BANKERS VILLAGE CALOOCAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo BANLIC LAGUNA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo BAYOMBONG": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo BERKELY": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo BINALONAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo BINANGONAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo BINAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo BROADWAY": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo BULAN SORSOGON": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo CABAGAN ISABELA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCO DECA ORTIGAS": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo CABIAO NUEVA ECIJA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo CABUYAO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo CALASIAO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo CAMALANIUGAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo CAMAMBUGAN DAET CAMARINES NORTE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo CAMARIN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo CAMILING": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo CANDON": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo CARTIMAR": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo CAUAYAN ISABELA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo CEDAR PEAK": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo CITYMALL STA. ROSA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo CITYMALL TIAONG QUEZON": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo CITYWALK TARLAC": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo CYBERWEST QC": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo DC NCR": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "DC ASINAN",
#         "ItemWarehouse": "M-GLM"
#     },
#     "SMCo DDC PALIPARAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo DEL MONTE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo DINALUPIHAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCO CM RECTO LUCENA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo THE PARKWAY GENERAL TRIAS CAVITE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCO DAS-SALITRAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo EB TOWN CENTRE SJDM": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo ECHAGUE ISABELA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo EPZA GENERAL TRIAS CAVITE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo FAME MALL": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo FESTIVAL MALL": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo FIESTA CASTILLEJOS ZAMBALES": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo FRANCIS MARKET": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo GAPAN NUEVA ECIJA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo GARDEN STA ROSA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo GIGA PLAZA SAN SIMON": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo GOLAND MARILAO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo GREEN RESIDENCE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCO VICTORY MALL GUAGUA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo GUAGUA PAMPANGA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo HARVEST MARKETPLACE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo HOTEL SUPREME BAGUIO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo IBA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo ILAGAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo ILAGAN CITY MALL": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo ILAGAN2": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo IMALL ANTIPOLO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo JAEN NUEVA ECIJA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo KANLAON QC": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo KAWIT CVTE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo KINGHOME TANZA CAVITE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo LA TRINIDAD": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo LAOAG1": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo LAONGLAAN2": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo LB CENTRO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo LGZSLVRSCRN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo LIGHT RESIDENCES": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo LINGAYEN PANGASINAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo M. ALVAREZ LAS PINAS": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo MALHACAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo MARIKINA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo MARULAS": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo MD FUENTE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo MEGA CENTER": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo MENDEZ": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo MERIDIAN TAGAYTAY": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo MEZZA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo MORONG": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo MPLACE SOUTH TRIANGLE RESIDENCE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo MUNTINLUPA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo MUZON 2": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo MUZON SAN JOSE DEL MONTE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo NAGA 101 SHOPPING CENTER": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo NAGTAHAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo NASUGBU BATANGAS": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo NAUJAN ORIENTAL MINDORO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo NEPA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo NOVALICHES": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo ONE MALL VALENZUELA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo P. TUAZON": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo PANIQUI TARLAC": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo PASEO REALE MALL": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo PEDRO GIL": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo PICAS TACLOBAN CITY LEYTE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "DC ASINAN",
#         "ItemWarehouse": "M-GLM"
#     },
#     "SMCo PILI CAMSUR": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo PORTAL GMA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo POZORRUBIO PANGASINAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo PRIMARK AURORA ISABELA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo PRIMARK CAINTA RIZAL": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo PRIMARK CORDON ISABELA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo PRIMARK DEPARO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo PRIMARK GERONA TARLAC": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo PRIMARK GUIMBA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo PRIMARK MACABEBE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo PRIMARK NOVELETA CAVITE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo PRIMARK PLARIDEL": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo PRIMARK ROSARIO CAVITE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo PRIMARK TAYABAS QUEZON": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo PROJECT 8 QC": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo ROXAS ISABELA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo SALAWAG": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo SAN ANDRES MARKET MALATE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo SAN FERNANDO LA UNION": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo SAN FERNANDO PAMPANGA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo SAN ILDEFONSO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo SAN ISIDRO RODRIGUEZ": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo SAN JOSE BATANGAS": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo SAN JOSE NE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo SAN NICOLAS": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo SAN PEDRO LAGUNA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo SANTIAGO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo SANTIAGO 2": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo SANTIAGO 3": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo SHOE AVENUE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo SILANG CAVITE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo SINILOAN TOWN CENTER": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo SKY 360 PLAZA VALENZUELA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo SOLANO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo SOLANO 2": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo SORSOGON": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo SORSOGON 2": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo STA CRUZ LAGUNA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo STA MARIA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo STA MARIA ILOCOS": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo STA. ANA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo STA. ANA PAMPANGA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo STA. CRUZ ILOCOS SUR": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo STAR J MALABON": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo STO. TOMAS BATANGAS": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo SUBIC": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo TALAVERA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo TANAUAN BATANGAS": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo TANAY": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo TERNATE CAVITE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo TM CENTERPOINT": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo TUGUEGARAO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo TUMAUINI2": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo UNITOP BALIWAG": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo UNITOP MALL DASMARINAS CAVITE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo VENTURA MALL DASMARIÑAS CAVITE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo VISAYAS": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCO VISTA MALL STA MARIA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo XENTRO MALL ANTIPOLO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo XENTRO MALL BATANGAS": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo XENTRO MALL MALOLOS": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo XENTRO MALL MONTALBAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SMCo YSPACIO CREATIVE PARK GREENGATE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCo ZABARTE TOWN CENTER": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SMCo ZAPOTE": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SSM ALABANG ZAPOTE ROAD": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM ANTIPOLO": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM BALIWAG": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SSM BATANGAS": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SSM BICUTAN": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM CAINTA": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM CLARK": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SSM CUBAO": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM DAET": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SSM DAGUPAN": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SSM DC SUCAT": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM DECA MALL": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SSM ETON": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM FAIRVIEW": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SSM FORTUNEKING PASINAYA": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SSM FTI": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM HEROES HALL LAOAG": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SSM IMUS": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SSM JAZZ RESIDENCES": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM THE VILLAGE SQUARE": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM LAPU-LAPU": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM LAS PINAS": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM LEMERY": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SSM MAKATI": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM MANDALUYONG": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM MARILAO": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SSM MKTMALL DSM": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SSM MALL OF ASIA": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SSM MOLINO": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SSM MONUMENTO": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SSM MUNTINLUPA": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SSM NORTH EDSA": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SSM NOVALICHES": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SSM PAMPANGA": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SSM PASIG": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM PULILAN": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SSM ROSALES": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SSM ROSARIO BATANGAS 2": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SSM SAN PEDRO LAGUNA": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SSM SUCAT": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM SUCAT LOPEZ": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM SUN RESIDENCES": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM TAGAYTAY CAVITE": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SSM TAYTAY": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM TAYTAY 2": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM THE STADIUM NAIC CAVITE": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SSM TUGUEGARAO": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SSM URBAN CENTRO EAST IMUS": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SSM URBAN DECA HOMES MARILAO": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SSM VALENZUELA": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SSM XENTRO MALL POLANGUI": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SSM  CONGRESSIONAL": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI AURA PREMIER": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI BACOOR": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI BAGUIO": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SVI BATAAN": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SVI BATANGAS": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI BF PARANAQUE": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI BUCANDALA IMUS": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI CABANATUAN": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SVI CALAMBA": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI CALOOCAN": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SVI CAUAYAN CITY ISABELA": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SVI COGEO ANTIPOLO": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI CUBAO": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI DAET": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI DC-ASINAN": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI DASMARINAS": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI FAIRVIEW": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SVI GRAND CENTRAL CALOOCAN": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SVI LA UNION": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SVI LAOAG": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SVI LEGAZPI": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI LIPA": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI LUCENA": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI MAKATI": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI MANILA": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI MARIKINA": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI MASINAG": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI MEGAMALL": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI MEGAMALL A": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI NAGA": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI NORTH EDSA": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SVI NUVALI": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI NOVALICHES": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SVI OLONGAPO": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SVI OLONGAPO CENTRAL": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SVI ORTIGAS": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI PAMPANGA": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SVI ROSARIO": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI SAN FERNANDO": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SVI SAN JOSE DEL MONTE BULACAN": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SVI SAN LAZARO": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI SAN MATEO RIZAL": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI SAN PABLO": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI SHAW": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI SM CENTER SANGANDAAN": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SVI SORSOGON": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI SOUTHMALL": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI STA. MESA": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SVI STA. ROSA": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI STO TOMAS": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI TANZA": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI TARLAC": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SVI TELABASTAGAN": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SVI TRECE MARTIRES": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI TUGUEGARAO": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SVI URDANETA": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo CAIBAAN TACLOBAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "DC ASINAN",
#         "ItemWarehouse": "M-GLM"
#     },
#     "SMCo TUMAUINI": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCO STARPLAZA AGRO MUNTINLUPA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SVI IMUS": {
#         "CardCode": "C16-12279",
#         "CardName": "SUPERVALUE INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCO CATANAUAN QUEZON": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCO LAKEFRONT BOARDWALK MUNTINLUPA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM PASIG",
#         "ItemWarehouse": "WHDMP"
#     },
#     "SSM FORTUNE KING SABANG NAIC": {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCO TELABASTAGAN": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM VALENZUELA",
#         "ItemWarehouse": "WHDMV"
#     },
#     "SSM VISTAMALL NAGA" : {
#         "CardCode": "C16-12278",
#         "CardName": "SUPER SHOPPING MARKET INC.",
#         "Warehouse": "MGM CAVITE",
#         "ItemWarehouse": "WHDMC"
#     },
#     "SMCO UNITOP TUGUEGARAO": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     },
#     "SMCo MAGIC MALL URDANETA": {
#         "CardCode": "C16-12280",
#         "CardName": "SANFORD MARKETING CORPORATION",
#         "Warehouse": "MGM TARLAC",
#         "ItemWarehouse": "WHDMT"
#     }
# }



WALTERMART_STORES = {
  "C19-00234": "WALTERMART SUPERMARKET INC."
  # ,"C22-01465": "WALTERMART SUPERMARKET INC. - ALTARAZA",
  # "C21-00921": "WALTERMART SUPERMARKET INC. - ANTIPOLO",
  # "C25-02575": "WALTERMART SUPERMARKET INC. - ARAYAT",
  # "C21-00922": "WALTERMART SUPERMARKET INC. - BACOOR",
  # "C19-00260": "WALTERMART SUPERMARKET INC. - BALANGA BATAAN",
  # "C17-22778": "WALTERMART SUPERMARKET INC. - BALAYAN",
  # "C22-01501": "WALTERMART SUPERMARKET INC. - BALIUAG",
  # "C19-00290": "WALTERMART SUPERMARKET INC. - BATANGAS CITY",
  # "C13-09321": "WALTERMART SUPERMARKET INC. - BICUTAN",
  # "C15-11637": "WALTERMART SUPERMARKET INC. - CABANATUAN",
  # "C13-09855": "WALTERMART SUPERMARKET INC. - CABUYAO",
  # "C12-09201": "WALTERMART SUPERMARKET INC. - CALAMBA",
  # "C23-01676": "WALTERMART SUPERMARKET INC. - CALOOCAN",
  # "C20-00564": "WALTERMART SUPERMARKET INC. - CANDELARIA QUEZON",
  # "C20-00562": "WALTERMART SUPERMARKET INC. - CAPAS",
  # "C12-09211": "WALTERMART SUPERMARKET INC. - CARMONA",
  # "C16-12484": "WALTERMART SUPERMARKET INC. - CARMONA DEPOT",
  # "C17-22847": "WALTERMART SUPERMARKET INC. - CONCEPCION",
  # "C12-09198": "WALTERMART SUPERMARKET INC. - DASMARIÑAS",
  # "C21-00923": "WALTERMART SUPERMARKET INC. - E. RODRIGUEZ",
  # "C12-09207": "WALTERMART SUPERMARKET INC. - GAPAN",
  # "C12-09212": "WALTERMART SUPERMARKET INC. - GEN. TRIAS",
  # "C12-09214": "WALTERMART SUPERMARKET INC. - GUIGUINTO BULACAN",
  # "C12-09210": "WALTERMART SUPERMARKET INC. - IMUS",
  # "C22-01314": "WALTERMART SUPERMARKET INC. - JUNCTION",
  # "C17-22884": "WALTERMART SUPERMARKET INC. - KAWIT",
  # "C12-09202": "WALTERMART SUPERMARKET INC. - LOS BAÑOS",
  # "C12-09203": "WALTERMART SUPERMARKET INC. - MAKATI",
  # "C12-09194": "WALTERMART SUPERMARKET INC. - MAKILING",
  # "C20-00563": "WALTERMART SUPERMARKET INC. - MALOLOS BULACAN",
  # "C22-01514": "WALTERMART SUPERMARKET INC. - MEXICO DEPOT",
  # "C22-01467": "WALTERMART SUPERMARKET INC. - MUNTINLUPA",
  # "C17-22873": "WALTERMART SUPERMARKET INC. - NASUGBU",
  # "C12-09208": "WALTERMART SUPERMARKET INC. - NORTH EDSA",
  # "C18-22944": "WALTERMART SUPERMARKET INC. - PANIQUI TARLAC",
  # "C12-09206": "WALTERMART SUPERMARKET INC. - PLARIDEL",
  # "C12-09213": "WALTERMART SUPERMARKET INC. - QUEZON CITY",
  # "C12-09196": "WALTERMART SUPERMARKET INC. - SAN FERNANDO",
  # "C18-23051": "WALTERMART SUPERMARKET INC. - SAN JOSE",
  # "C23-01903": "WALTERMART SUPERMARKET INC. - SAN PASCUAL",
  # "C15-11378": "WALTERMART SUPERMARKET INC. - STA ROSA BEL AIR",
  # "C12-09204": "WALTERMART SUPERMARKET INC. - STA. CRUZ",
  # "C12-09195": "WALTERMART SUPERMARKET INC. - STA. MARIA",
  # "C12-09200": "WALTERMART SUPERMARKET INC. - STA. ROSA",
  # "C19-00130": "WALTERMART SUPERMARKET INC. - SUBIC",
  # "C12-09197": "WALTERMART SUPERMARKET INC. - SUCAT",
  # "C15-11119": "WALTERMART SUPERMARKET INC. - TAGAYTAY",
  # "C17-22747": "WALTERMART SUPERMARKET INC. - TALAVERA",
  # "C12-09205": "WALTERMART SUPERMARKET INC. - TANAUAN",
  # "C16-12541": "WALTERMART SUPERMARKET INC. - TAYTAY",
  # "C12-09209": "WALTERMART SUPERMARKET INC. - TRECE MARTIRES",
  # "C20-00565": "WALTERMART SUPERMARKET INC. - VISAYAS AVE.",
  # "C18-22942": "WALTERMART SUPERMARKET INC. - W.MALL PASAY",
  # "C25-02766": "WALTERMART SUPERMARKET INCORPORATED",
  # "C24-02277": "WALTERMART SUPERMARKET INCORPORATED - SILANG",
  # "C24-02332": "WALTERMART SUPERMARKET, INC. - NAIC"
}


ULTRAMEGA_STORES = Ultramega.get_ultramega_stores(get_supermarket_rows("UTMG"))


# ULTRAMEGA_STORES = {
#     "BALAGTAS Warehouse": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - BALAGTAS",
#     },
#     "BALIUAG Warehouse": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - BALIUAG",
#     },
#     "DASMARIÑAS Warehouse": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - DASMARIÑAS",
#     },
#     "MUNTINLUPA Warehouse": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - MUNTINLUPA",
#     },
#     "Ultra Mega ALFONSO Supermarket": {
#         "CardCode": "C13-09506",
#          "CardName": "LPT MARKETING COMPANY, INC. - MUNTINLUPA",
#     },
#     "Ultra Mega ANTIPOLO NEW Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - ANTIPOLO",
#     },
#     "Ultra Mega ANTIPOLO Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - ANTIPOLO",
#     },
#     "Ultra Mega ARAYAT Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - ARAYAT PAMPANGA",
#     },
#     "Ultra Mega GUIGUINTO Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - GUIGUINTO BULACAN"
#     },
#     "Ultra Mega ARITAO Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. - MUNTINLUPA",
#     },
#     "Ultra Mega BAGONGSILANG Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - BAGONG SILANG",
#     },
#     "Ultra Mega BALAGTAS NEW Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - BALAGTAS",
#     },
#     "Ultra Mega BALIBAGO Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - BALIBAGO",
#     },
#     "Ultra Mega BALIUAG Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - BALIUAG",
#     },
#     "Ultra Mega CABUYAO Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - CABUYAO",
#     },
#     "Ultra Mega CANDABA Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - CANDABA",
#     },
#     "Ultra Mega CANLUBANG I Grocery": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - CANLUBANG",
#     },
#     "Ultra Mega CANLUBANG II Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC - CANLUBANG 2",
#     },
#     "Ultra Mega CORDON Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "UNLAD PRIME RETAIL DISTRIBUTION",
#     },
#     "Ultra Mega DASMARIÑAS Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - DASMARIÑAS",
#     },
#     "Ultra Mega DEPARO Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - DEPARO",
#     },
#     "Ultra Mega GAGALANGIN Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - GAGALANGIN",
#     },
#     "Ultra Mega GEN. TRIAS Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC.-  GEN. TRIAS",
#     },
#     "Ultra Mega GUAGUA Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC.- GUAGUA",
#     },
#     "Ultra Mega LEMERY Grocery": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC - LEMERY BATANGAS",
#     },
#     "Ultra Mega MANILA Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - MANILA",
#     },
#     "Ultra Mega MONTALBAN Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - MONTALBAN",
#     },
#     "Ultra Mega MUNTINLUPA Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - MUNTINLUPA",
#     },
#     "Ultra Mega NAIC Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - NAIC",
#     },
#     "Ultra Mega NOVALICHES Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - NOVALICHES",
#     },
#     "Ultra Mega PADREGARCIA Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - PADRE GARCIA",
#     },
#     "Ultra Mega POBLACION BLG Grocery": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - POBLACION",
#     },
#     "Ultra Mega QUIRINO Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "UNLAD PRIME RETAIL DISTRIBUTION",
#     },
#     "Ultra Mega ROSARIO Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - ROSARIO BATANGAS",
#     },
#     "Ultra Mega SAN MATEO Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - SAN MATEO RIZAL",
#     },
#     "Ultra Mega SAN MIGUEL Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC -  SAN MIGUEL",
#     },
#     "Ultra Mega SANGANDAAN Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - SANGANDAAN",
#     },
#     "Ultra Mega SANTA CRUZ Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA",
#     },
#     "Ultra Mega SAPANG PALAY Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - SAPANG PALAY",
#     },
#     "Ultra Mega STA. IGNACIA Grocery": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - STA IGNACIA",
#     },
#     "Ultra Mega TAGAYTAY Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. -  TAGAYTAY",
#     },
#     "Ultra Mega TAGUIG Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - TAGUIG",
#     },
#     "Ultra Mega TANAUAN Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - MUNTINLUPA",
#     },
#     "Ultra Mega TANAY Grocery": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - TANAY",
#     },
#     "Ultra Mega BINANGONAN Supermarket": {
#         "CardCode": "C13-09506",
#         "CardName": "LPT MARKETING COMPANY, INC. -MUNTINLUPA TUNASAN",
#         "ShipToCode": "LPT MARKETING COMPANY, INC. - BINANGONAN",
#     },
# }