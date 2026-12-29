from fastapi import HTTPException
from sqlalchemy.exc import OperationalError

from app.database import SessionLocal
from app.models.models import SupermarketMappingRows
from converter.clasess.alfamart_class import AlfamartPriceItem
from converter.clasess.price_item_class import PriceItem
from converter.clasess.suysing_class import SuySingPriceItem

def get_price_rows(market: str):
    try:
        with SessionLocal() as db:
            return (
                db.query(SupermarketMappingRows)
                .filter(SupermarketMappingRows.market == market.upper())
                .order_by(SupermarketMappingRows.updated_at.desc())
                .all()
            )

        # row.ItemName: row.ItemCode
        # for row in (
        #     db.query(OITM.ItemCode, OITM.ItemName)
        #     .join(ITM1, OITM.ItemCode == ITM1.ItemCode)
        #     .join(OPLN, ITM1.PriceList == OPLN.ListNum)
        #     .filter(
        #         OITM.SellItem == 'Y',
        #         ITM1.Price != 0,
        #         OPLN.ListName.in_([
        #             'TIKTOK PRICE A',
        #             'TIKTOK PRICE B',
        #             'E-COMMERCE PRICE A',
        #             'E-COMMERCE PRICE B',
        #             'ONLINE PRICE A'
        #         ])
        #     )
        #     .all()
        # )
        # if row.ItemName
    except OperationalError:
        raise HTTPException(status_code=500, detail="Database is unreachable")

SHOPEE_PRICE = {
    "Delicious Special Carbonara Fettuccine Linguine 900g": 122.00,
    "Delicious Special Egg Noodles 200g": 42.00,
    "Delicious Special Mami Miki Molo 200g": 42.00,
    "Delicious Special Misua 100g": 20.00,
    "Delicious Special Misua 100g x 20": 446.00,
    "Delicious Special Misua 200g": 33.00,
    "Delicious Special Misua 50g x 20": 250.00,
    "Delicious Special O'dong 100g x 20": 510.00,
    "Delicious Special Odong 100g x 20": 546.00,
    "Delicious Special O'dong 50g x 20": 260.00,
    "Delicious Special Odong 50g x 20": 305.00,
    "Delicious Special Pancit Canton 400g": 105.00,
    "Delicious Special Pancit Canton 500g": 128.00,
    "Delicious Special Pansit Bihon 1kg": 128.00,
    "Delicious Special Pansit Bihon 400g": 88.00,
    "Delicious Special Pansit Malabon 1kg": 135.00,
    "Delicious Special Pansit Malabon 400g": 68.00,
    "Delicious Special Spaghetti 800g": 88.00,
    "Doreen Sweetened Condensed Creamer 1kg": 183.00,
    "Doreen Sweetened Condensed Creamer 390g": 78.00,
    "Doreen Sweetened Condensed Creamer 390g + DOREEN Eco Bag": 78.00,
    "Melody All Purpose Cream 250ml": 96.00,
    "Delicious Lasagna 250g": 128.00,
    # "Delicious Special Macaroni 400g": 40.00,
    # New Price List
    "Delicious Special Macaroni 400g": 45.00,
    # "Delicious Special Macaroni 1kg": 90.00,
    # New Price List
    "Delicious Special Macaroni 1kg": 105.00,
    'Delicious Lover T-Shirt': 318.00,
    'GILDAN Premium Company T-Shirt 4 (Delicious Lover Design) - Red Medium': '318.00',
    'GILDAN Premium Company T-Shirt 4 (Delicious Lover Design) - Red Small': '318.00',
    "DELICIOUS Bihon Special (Sun Dried) 1 kg x 10 + Delicious Spoon and Fork Collectibles": "935.000000",
    "DELICIOUS Carbonara Fettuccine Linguine 900 g x 10 + Delicious Spoon and Fork Collectibles + DELICIOUS Macaroni 150 g x 20 - Ridge Jumbo": "638.000000",
    "DELICIOUS Egg Noodles 200 g x 20 + Delicious Spoon and Fork Collectibles": "504.000000",
    "DELICIOUS Lasagna 250 g + Delicious Spoon and Fork Collectibles": "65.000000",
    "DELICIOUS Lasagna 250 g x 18 + Delicious Spoon and Fork Collectibles + DELICIOUS Macaroni 150 g x 20 - Ridge Jumbo": "1138.000000",
    "DELICIOUS Lasagna 250 g+ Delicious Macaroni 150g - Ridge Jumbo with Delicious Spoon and Fork Collectibles": "128.000000",
    "DELICIOUS Macaroni 1 kg x 5 - Ridge Big + Delicious Spoon and Fork Collectibles + DELICIOUS Macaroni 150 g x 20 - Ridge Jumbo": "316.000000",
    "DELICIOUS Macaroni 200 g x 30 -Ridge Big (BX) + Delicious Spoon and Fork Collectibles": "638.000000",
    "DELICIOUS Macaroni 400 g x 10 - Ridge Big + Delicious Spoon and Fork Collectibles + DELICIOUS Macaroni 150 g x 20 - Ridge Jumbo": "276.000000",
    "DELICIOUS Macaroni 400 g x 8 w/ Delicious Spaghetti Sauce Sweet Cheesy 500 g + Delicious Spoon and Fork Collectibles": "528.000000",
    "DELICIOUS Macaroni 5k Sulit Plus - Long Big + Delicious Spoon and Fork Collectibles": "266.000000",
    "DELICIOUS MACHARAP Macaroni 5 kilo - Elbow Giant + Delicious Spoon and Fork Collectibles": "296.000000",
    "DELICIOUS Mami Miki Molo 200 g x 20 + Delicious Spoon and Fork Collectibles": "504.000000",
    "DELICIOUS Misua (Asian Style) 200 g x 20 + Delicious Spoon and Fork Collectibles": "424.000000",
    "DELICIOUS Misua 100 g x 10 pcs x 2 + Delicious Spoon and Fork Collectibles": "446.000000",
    "DELICIOUS Misua Straight 50 g x 20 + Delicious Spoon and Fork Collectibles": "250.000000",
    "DELICIOUS Odong 100 g x 10 per pck x 2": "284.000000",
    "DELICIOUS Odong 100 g x 10 per pck x 2 + Delicious Spoon and Fork Collectibles": "546.000000",
    "DELICIOUS Odong 227 g x 20 + Delicious Spoon and Fork Collectibles": "504.000000",
    "DELICIOUS Odong 50 g x 20 + Delicious Spoon and Fork Collectibles": "305.000000",
    "DELICIOUS Pancit Canton 1 K + Delicious Spoon and Fork Collectibles": "126.000000",
    "DELICIOUS Pancit Canton 400 G X 5 + Delicious Spoon and Fork Collectibles": "270.000000",
    "Delicious Pancit Canton 500 g Gift Box + Delicious Spoon and Fork Collectibles": "148.000000", # p
    "DELICIOUS Pancit Canton 500 g x 15 Gift Box + Delicious Spoon and Fork Collectibles": "1938.000000",
    "DELICIOUS Pancit Canton 500 G X 5 + Delicious Spoon and Fork Collectibles": "334.000000",
    "DELICIOUS Pansit Bihon (Sun Dried) 400 g x 20 + Delicious Spoon and Fork Collectibles": "935.000000",
    "DELICIOUS Pansit Malabon 1 k x 15 + Delicious Spoon and Fork Collectibles": "1425.000000",
    "DELICIOUS Pansit Malabon 400 g x 30 + Delicious Spoon and Fork Collectibles": "1425.000000",
    "DELICIOUS Spaghetti 400g x 14 w/ Delicious Spaghetti Sauce Sweet Cheesy 500g + Delicious Spoon and Fork Collectibles + DELICIOUS Macaroni 150 g x 20 - Ridge Jumbo": "928.000000",
    "DELICIOUS Spaghetti 400g x 32 + Delicious Spoon and Fork Collectibles + DELICIOUS Macaroni 150 g x 20 - Ridge Jumbo": "1168.000000",
    "DELICIOUS Spaghetti 700 g x 11 w /  DELICIOUS Spaghetti Sauce Cheesy Meaty 800 g + Delicious Spoon and Fork Collectibles + DELICIOUS Macaroni 150 g x 20 - Ridge Jumbo": "1200.000000",
    "DELICIOUS Spaghetti 700 g x 11 w/ DELICIOUS Spaghetti Sauce Sweet Cheesy 800 g + Delicious Spoon and Fork Collectibles + DELICIOUS Macaroni 150 g x 20 - Ridge Jumbo": "1200.000000",
    "DELICIOUS Spaghetti 800 g x 15 + Delicious Spoon and Fork Collectibles + DELICIOUS Macaroni 150 g x 20 - Ridge Jumbo": "998.000000",
    "Delicious Spaghetti 888 g + Delicious Macaroni 150g - Ridge Jumbo with Delicious Spoon and Fork Collectibles": "128.000000",
    "Delicious Spaghetti 888 g + Delicious Spoon and Fork Collectibles": "125.000000",
    "DELICIOUS Spaghetti 888 G x 15 + Delicious Spoon and Fork Collectibles + DELICIOUS Macaroni 150 g x 20 - Ridge Jumbo": "1848.000000",
    # Labeling as regular or special to its given unit price in Excel
    "Delicious Special Carbonara Fettuccine Linguine 900g + Delicious Macaroni 150g - Ridge Jumbo with Delicious Spoon and Fork Collectibles": {
        "122.00": "regular",
        "110.00" : "special"
    },
    "Delicious Special Carbonara Fettuccine Linguine 900g + Delicious Spoon and Fork Collectibles": "65.000000",
    "Delicious Special Egg Noodles 200g + Delicious Spoon and Fork Collectibles": "48.000000",
    "Delicious Special Macaroni 1kg + Delicious Macaroni 150g - Ridge Jumbo with Delicious Spoon and Fork Collectibles":
    {
        "105.00": "regular",
        "95.00": "special",
      },
    "Delicious Special Macaroni 1kg + Delicious Spoon and Fork Collectibles": "65.000000",
    "Delicious Special Macaroni 200 g + Delicious Macaroni 150g - Ridge Jumbo with Delicious Spoon and Fork Collectibles": {
        "25.00": "regular",
        "23.00": "special",
    },
        # "Delicious Special Macaroni 200 g + Delicious Spoon and Fork Collectibles": "23.000000",
    # New Price List
    "Delicious Special Macaroni 200 g + Delicious Spoon and Fork Collectibles": "25.000000",
    "Delicious Special Macaroni 400 g & Delicious Spaghetti Sauce Sweet Cheesy 500g + Delicious Spoon and Fork Collectibles": "68.000000",
    # "Delicious Special Macaroni 400g + Delicious Macaroni 150g - Ridge Jumbo with Delicious Spoon and Fork Collectibles": "52.000000",
    # New Price List
    "Delicious Special Macaroni 400g + Delicious Macaroni 150g - Ridge Jumbo with Delicious Spoon and Fork Collectibles":
    {
        "45.00" : "regular",
        "40.00": "special",
    },

    "Delicious Special Macaroni 400g + Delicious Spoon and Fork Collectibles": "30.000000",
    "Delicious Special Mami Miki Molo 200g + Delicious Spoon and Fork Collectibles": "48.000000",
    "Delicious Special Misua 100 g + Delicious Spoon and Fork Collectibles": "25.000000",
    "Delicious Special Misua 200g + Delicious Spoon and Fork Collectibles": "40.000000",
    "Delicious Special Odong 227g + Delicious Spoon and Fork Collectibles": "26.000000",
    "Delicious Special Pancit Bihon 400 g + Delicious Spoon and Fork Collectibles": "48.000000",
    "Delicious Special Pancit Canton 400g + Delicious Spoon and Fork Collectibles": "115.000000",
    "Delicious Special Pancit Canton 500g + Delicious Spoon and Fork Collectibles": "140.000000",
    "Delicious Special Pansit Bihon 1kg + Delicious Spoon and Fork Collectibles": "178.000000",
    "Delicious Special Pansit Malabon 1kg + Delicious Spoon and Fork Collectibles": "176.000000",
    "Delicious Special Pansit Malabon 400g + Delicious Spoon and Fork Collectibles": "88.000000",
    "Delicious Special Spaghetti 400g & Delicious Spaghetti Sauce Sweet Cheesy 500g + Delicious Macaroni 150g - Ridge Jumbo with Delicious Spoon and Fork Collectibles":
    {
        "110.00": "regular",
        "100.00": "special"
    },

    # "Delicious Special Spaghetti 400g & Delicious Spaghetti Sauce Sweet Cheesy 500g + Delicious Spoon and Fork Collectibles": "68.000000",
    # New Pricelist
    "Delicious Special Spaghetti 400g & Delicious Spaghetti Sauce Sweet Cheesy 500g + Delicious Spoon and Fork Collectibles": "110.000000",
    "Delicious Special Spaghetti 400g + Delicious Macaroni 150g - Ridge Jumbo with Delicious Spoon and Fork Collectibles":
    {
        "62.00": "regular",
        "55.00": "special"
    },

    # "Delicious Special Spaghetti 400g + Delicious Spoon and Fork Collectibles": "38.000000",
    # New Pricelist
    "Delicious Special Spaghetti 400g + Delicious Spoon and Fork Collectibles": "62.000000",

    "Delicious Special Spaghetti 700g & Delicious Spaghetti Sauce Cheesy Meaty 800g + Delicious Spoon and Fork Collectibles": "110.000000",
    "Delicious Special Spaghetti 700g & Delicious Spaghetti Sauce Sweet Cheesy 800g + Delicious Macaroni 150g - Ridge Jumbo with Delicious Spoon and Fork Collectibles":
    {
        "180.00": "regular",
        "162.00": "special"
     },
    # "Delicious Special Spaghetti 700g & Delicious Spaghetti Sauce Sweet Cheesy 800g + Delicious Spoon and Fork Collectibles": "110.000000",
    # New Pricelist
    # "Delicious Special Spaghetti 700g & Delicious Spaghetti Sauce Sweet Cheesy 800g + Delicious Spoon and Fork Collectibles": "180.000000",

    "Delicious Special Spaghetti 800g + Delicious Macaroni 150g - Ridge Jumbo with Delicious Spoon and Fork Collectibles":
    {
        "115.00": "regular",
        "105.00": "special",
    },
    # "Delicious Special Spaghetti 800g + Delicious Spoon and Fork Collectibles": "115.000000",

    "Delicious Special Spaghetti 800g with FREE Delicious Special Macaroni 200g + Delicious Spoon and Fork Collectibles": "28.000000",
    "DELICIOUS Sulit Plus Spaghetti 5 Kilo + Delicious Spoon and Fork Collectibles": "296.000000",
    "DOREEN Sweetened Condensed Creamer 1 K X 24 + Doreen Squeeze Bottle": "2498.000000",
    "DOREEN Sweetened Condensed Creamer 1 Kilo X 24 Promo + Doreen Squeeze Bottle": "2488.000000",
    "DOREEN Sweetened Condensed Creamer 390 G X 48 + Doreen Squeeze Bottle": "2118.000000",
    "MELODY All Purpose Cream 250 ml x 24 + MELODY CAP": "1388.000000",
    "Melody All Purpose Cream 250ml + MELODY CAP": "96.000000",
    "Delicious Special Pansit Bihon 400g + Delicious Spoon and Fork Collectibles": "88.00",
    "DELICIOUS Plate 8 inches": "25.00",  # Just in case na kailanganin
    "DELICIOUS Plate 8 inches - Pink + Delicious Spoon and Fork Collectibles": "25.00",
    "DELICIOUS Plate 8 inches - Blue + Delicious Spoon and Fork Collectibles": "25.00",
    "DELICIOUS Plate 8 inches - Green + Delicious Spoon and Fork Collectibles": "25.00",
    "Doreen Sweetened Condensed Creamer 1kg + DOREEN Eco Bag": "183.00",
    "Delicious Special Carbonara Fettuccine Linguine 900g + Delicious Macaroni 150g - Ridge Jumbo": "122.00",
    "Delicious Special Spaghetti 800g + Delicious Macaroni 150g - Ridge Jumbo": "115.00",
    "Delicious Special Macaroni 400g + Delicious Macaroni 150g - Ridge Jumbo": "45.00",
    "Delicious Special Spaghetti 400g + Delicious Macaroni 150g - Ridge Jumbo": "62.00",
    "Delicious Special Macaroni 200 g + Delicious Macaroni 150g - Ridge Jumbo": "25.00",
    "MILKITA Candy Assorted Bag 30 x 30": {
        "1500.00": "regular",
        "1100.00": "special"
    },
    "MILKITA Candy Assorted Refill 8 x 125": {
        "1616.00": "regular",
        "1100.00": "special"
    },
    "MILKITA Candy Chocolate Bag 30 x 30": "1500.00",
    "MILKITA Candy Milk Bag 30 x 30": "1500.00",
    "MILKITA Candy Melon Bag 30 x 30": "1500.00",
    "MILKITA Candy Strawberry Bag 30 x 30": "1500.00",
    "MILKITA Candy ChMeMiSt Jar 6 x 200": "2088.00",
    "MILKITA Lollipop Assorted Bag": "2280.00",
    "MILKITA Lollipop Chocolate Hanger 12 x 10": "900.00",
    "MILKITA Lollipop Mango Hanger 12 x 10": "900.00",
    "MILKITA Lollipop Melon Hanger 12 x 10": "900.00",
    "MILKITA Lollipop Strawberry Hanger 12 x 10": "900.00",
    "MILKITA Lollipop ChMeSt Jar 6 x 50": "2208.00",
    "MILKITA Lollipop ChMeSt Refill 6 x 50" :"2148.00",
    "SUPER ZUPER Candy Bag 20 x 40": {
        "1300.00": "regular",
        "1100.00": "special"
    }
}

LAZADA_PRICE = SHOPEE_PRICE
TIKTOK_PRICE = SHOPEE_PRICE

SM_PRICE = PriceItem.get_price_items(get_price_rows("SM"))

# SM_PRICE = {
#     '20371584': {
#         'platform_item_code': 'DMS2G(BX)',
#         'platform_item_name': 'DELICIOUS Misua 200 G X 24',
#         'unit_price': '728.00',
#         'regular_discount': 10 / 100,
#         'regular_discount_remarks': '10%',
#     },
#     '20371585': {
#         'platform_item_code': 'DPC8Z(BX)',
#         'platform_item_name': 'DELICIOUS Pancit Canton 227 G X 15',
#         'unit_price': '853.20',
#         'regular_discount': 10 / 100,
#         'regular_discount_remarks': '10%'
#     },
#     '20371586': {
#         'platform_item_code': 'DPC5G(BX)',
#         'platform_item_name': 'DELICIOUS Pancit Canton 500 G X 10',
#         'unit_price': '1,188.80',
#         'regular_discount': 10 / 100,
#         'regular_discount_remarks': '10%'
#     },
#     '20495986': {
#         'platform_item_code': 'SMBMS180',
#         'platform_item_name': 'SM BONUS Special Misua 180 g x 48',
#         'unit_price': '928.00',
#         'regular_discount': 0,
#         'regular_discount_remarks': '0'
#     }
# }

ALFAMART_PRICE = AlfamartPriceItem.get_alfamart_items(get_price_rows("AFMT"))

# ALFAMART_PRICE = {
#     '11094120': {
#         'sku_at_adre': '1109412',
#         'platform_item_code': 'DPC8Z(BX)',
#         'platform_item_name': 'DELICIOUS Pancit Canton 227 G X 15',
#         'unit_price': '853.20',
#         'regular_discount': 10 / 100,
#         'regular_discount_remarks': '10%'
#     },
#     '11094020': {
#         'sku_at_adre': '1109402',
#         'platform_item_code': 'DMS2G(BX)',
#         'platform_item_name': 'DELICIOUS Misua 200 G X 24',
#         'unit_price': '728.00',
#         'regular_discount': 10 / 100,
#         'regular_discount_remarks': '10%'
#     }
# }

PUREGOLD_ITEMS = PriceItem.get_price_items(get_price_rows("PRGD"))
PUREGOLD_ITEMS = {
    '818442': {
        'platform_item_code': 'DCFL9G(BX)',
        'platform_item_name': 'DELICIOUS Carbonara Fettuccine Linguine 900 g x 15',
        'unit_price': '1,228.20',
        'regular_discount': 10 / 100,
        'regular_discount_remarks': '10%'
    },
    '818445': {
        'platform_item_code': 'DEN2G(BX)',
        'platform_item_name': 'DELICIOUS Egg Noodles 200 g x 24',
        'unit_price': '933.12',
        'regular_discount': 10 / 100,
        'regular_discount_remarks': '10%'
    },
    '477839': {
        'platform_item_code': 'DMC4G-RB(BX)',
        'platform_item_name': 'DELICIOUS Macaroni 400 g x 20 - Ridge Big',
        'unit_price': '737.60',
        'regular_discount': 10 / 100,
        'regular_discount_remarks': '10%'
    },
    '818444': {
        'platform_item_code': 'DMMM2G(BX)',
        'platform_item_name': 'DELICIOUS Mami Miki Molo 200 g x 24',
        'unit_price': '933.12',
        'regular_discount': 10 / 100,
        'regular_discount_remarks': '10%'
    },
    '817782': {
        'platform_item_code': 'DMS100(BX)',
        'platform_item_name': 'DELICIOUS Misua 100 g x 50',
        'unit_price': '868.00',
        'regular_discount': 10 / 100,
        'regular_discount_remarks': '10%'
    },
    '550623': {
        'platform_item_code': 'DMS2G(BX)',
        'platform_item_name': 'DELICIOUS Misua 200 G X 24',
        'unit_price': '800.00',
        'regular_discount': 10 / 100,
        'regular_discount_remarks': '10%'
    },
    '477841': {
        'platform_item_code': 'DPC8Z(BX)',
        'platform_item_name': 'DELICIOUS Pancit Canton 227 G X 15',
        'unit_price': '853.20',
        'regular_discount': 10 / 100,
        'regular_discount_remarks': '10%'
    },
    '550511': {
        'platform_item_code': 'DPC5G(BX)',
        'platform_item_name': 'DELICIOUS Pancit Canton 500 G X 10',
        'unit_price': '1,188.80',
        'regular_discount': 10 / 100,
        'regular_discount_remarks': '10%'
    },
    '477844': {
        'platform_item_code': 'DSP4G(BX)',
        'platform_item_name': 'DELICIOUS Spaghetti 400g x 32',
        'unit_price': '1,244.16',
        'regular_discount': 10 / 100,
        'regular_discount_remarks': '10%'
    },
    '792757': {
        'platform_item_code': 'DSP7G-WDSSPS8G',
        'platform_item_name': 'DELICIOUS Spaghetti 700 g x 11 w / DELICIOUS Spaghetti Sauce Pinoy Style 800 g',
        'unit_price': '1,273.80',
        'regular_discount': 10 / 100,
        'regular_discount_remarks': '10%'
    },
    '425703': {
        'platform_item_code': 'DSP8G(BX)',
        'platform_item_name': 'DELICIOUS Spaghetti 800 g x 15',
        'unit_price': '1,033.20',
        'regular_discount': 10 / 100,
        'regular_discount_remarks': '10%'
    },
    '677311': {
        'platform_item_code': 'DCON1K',
        'platform_item_name': 'DOREEN Sweetened Condensed Creamer 1 K X 24',
        'unit_price': '2,798.00',
        'regular_discount': 3 / 100,
        'regular_discount_remarks': '3%'
    },
    '427671': {
        'platform_item_code': 'DCON',
        'platform_item_name': 'DOREEN Sweetened Condensed Creamer 390 G X 48',
        'unit_price': '2,348.00',
        'regular_discount': 3 / 100,
        'regular_discount_remarks': '3%'
    },
    '860993': {
        'platform_item_code': 'DOD100(BX)',
        'platform_item_name': 'DELICIOUS Odong 100 g x 10 per pck x 5',
        'unit_price': '1,098.00',
        'regular_discount': 10 / 100,
        'regular_discount_remarks': '10%'
    },
    '860992': {
        'platform_item_code': 'DMC1K-RB(BX)',
        'platform_item_name': 'DELICIOUS Macaroni 1 kg x 12 - Ridge Big',
        'unit_price': '921.60',
        'regular_discount': 10 / 100,
        'regular_discount_remarks': '10%'
    },
    '837100': {
        'platform_item_code': 'MCS30',
        'platform_item_name': 'MILKITA Candy Strawberry Bag 30 x 30',
        'unit_price': '888.00',
        'regular_discount': 5 / 100,
        'regular_discount_remarks': '5%'
    },
    '426369': {
        'platform_item_code': 'MCM30',
        'platform_item_name': 'MILKITA Candy Milk Bag 30 x 30',
        'unit_price': '888.00',
        'regular_discount': 5 / 100,
        'regular_discount_remarks': '5%'
    },
    '426369': {
        'platform_item_code': 'MCCJ',
        'platform_item_name': 'MILKITA Candy ChMeMiSt Jar 6 x 200',
        'unit_price': '1242.00',
        'regular_discount': 5 / 100,
        'regular_discount_remarks': '5%'
    },
    '340681': {
        'platform_item_code': 'MLMEH',
        'platform_item_name': 'MILKITA Lollipop Melon Hanger 12 x 10',
        'unit_price': '538.00',
        'regular_discount': 5 / 100,
        'regular_discount_remarks': '5%'
    },
    '211422': {
        'platform_item_code': 'MLCJ',
        'platform_item_name': 'MILKITA Lollipop ChMeSt Jar 6 x 50',
        'unit_price': '1,323.00',
        'regular_discount': 5 / 100,
        'regular_discount_remarks': '5%'
    },
    '844085': {
        'platform_item_code': 'MLA',
        'platform_item_name': 'MILKITA Lollipop Assorted Bag',
        'unit_price': '1,350.00',
        'regular_discount': 5 / 100,
        'regular_discount_remarks': '5%'
    },
    '479033': {
        'platform_item_code': 'MLCR',
        'platform_item_name': 'MILKITA Lollipop ChMeSt Refill 6 x 50',
        'unit_price': '1,298.00',
        'regular_discount': 5 / 100,
        'regular_discount_remarks': '5%'
    },
    '340680': {
        'platform_item_code': 'MLSH',
        'platform_item_name': 'MILKITA LOLLIPOP STRAW HANGER',
        'unit_price': '538.00',
        'regular_discount': 5 / 100,
        'regular_discount_remarks': '5%'
    },
    '340679': {
        'platform_item_code': 'MLCH',
        'platform_item_name': 'MILKITA Lollipop Chocolate Hanger 12 x 10',
        'unit_price': '538.00',
        'regular_discount': 5 / 100,
        'regular_discount_remarks': '5%'
    },
}

ULTRAMEGA_ITEMS = PriceItem.get_price_items(get_price_rows("UTMG"))
# ULTRAMEGA_ITEMS = {
#     '19557727929872': {
#         'platform_item_code': 'DCON1K',
#         'platform_item_name': 'DOREEN Sweetened Condensed Creamer 1 K X 24',
#         'unit_price': '2,848.00',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '19557727929209': {
#         'platform_item_code': 'DCON',
#         'platform_item_name': 'DOREEN Sweetened Condensed Creamer 390 G X 48',
#         'unit_price': '2,388.00',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '14806500476214': {
#         'platform_item_code': 'DSP4G(BX)',
#         'platform_item_name': 'DELICIOUS Spaghetti 400g x 32',
#         'unit_price': '1,244.16',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '14806500474210': {
#         'platform_item_code': 'DMS2G(BX)',
#         'platform_item_name': 'DELICIOUS Misua 200 G X 24',
#         'unit_price': '708.00',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '14806500473275': {
#         'platform_item_code': 'DMC4G-RB(BX)',
#         'platform_item_name': 'DELICIOUS Macaroni 400 g x 20 - Ridge Big',
#         'unit_price': '737.60',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '14806500473121': {
#         'platform_item_code': 'DMC2G-RB(BX)',
#         'platform_item_name': 'DELICIOUS Macaroni 200 g x 30 -Ridge Big (BX)',
#         'unit_price': '598.00',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '14806500472131': {
#         'platform_item_code': 'DPC4G(BX)',
#         'platform_item_name': 'DELICIOUS Pancit Canton 400 G X 10',
#         'unit_price': '938.00',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '14806500471134': {
#         'platform_item_code': 'DPC8Z(BX)',
#         'platform_item_name': 'DELICIOUS Pancit Canton 227 G X 15',
#         'unit_price': '853.20',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '14806500471097': {
#         'platform_item_code': 'DBS4G(BX)',
#         'platform_item_name': 'DELICIOUS Pansit Bihon (Sun Dried) 400 g x 12',
#         'unit_price': '621.60',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '14806500470991': {
#         'platform_item_code': 'DSP4G-WDSSPS5G2',
#         'platform_item_name': 'DELICIOUS Spaghetti 400 g x 14 w / DELICIOUS Spaghetti Sauce Pinoy Style 500g',
#         'unit_price': '888.00',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '14806500470724': {
#         'platform_item_code': 'DSP7G-WDSSPS8G',
#         'platform_item_name': 'DELICIOUS Spaghetti 700 g x 11 w / DELICIOUS Spaghetti Sauce Pinoy Style 800 g',
#         'unit_price': '1,273.80',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '14806500470847': {
#         'platform_item_code': 'DSP8G(BX)',
#         'platform_item_name': 'DELICIOUS Spaghetti 800 g x 15',
#         'unit_price': '1,033.20',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '14806500470755': {
#         'platform_item_code': 'UMSMC4G',
#         'platform_item_name': 'ULTRA SULIT Macaroni 400 g x 15',
#         'unit_price': '377.70',
#         'regular_discount': 0,
#         'regular_discount_remarks': ''
#     },
#     '14806500470458': {
#         'platform_item_code': 'UMSP1K',
#         'platform_item_name': 'ULTRA Sulit Spaghetti 1 kl x 15',
#         'unit_price': '902.70',
#         'regular_discount': 0,
#         'regular_discount_remarks': ''
#     }
# }

SUY_SING_PRICE = SuySingPriceItem.get_suysing_items(get_price_rows("SYSG"))
# print(SUY_SING_PRICE)
# SUY_SING_PRICE = {
#     '19557727929209': {
#         'platform_item_code': 'DCON',
#         'platform_item_name': 'DOREEN Sweetened Condensed Creamer 390 G X 48',
#         'unit_price': '2,368.00',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%',
#         'regular_discount_2': 3 / 100,
#         'regular_discount_remarks_2': '3%',
#     },
#     '19557727929872': {
#         'platform_item_code': 'DCON1K',
#         'platform_item_name': 'DOREEN Sweetened Condensed Creamer 1 K X 24',
#         'unit_price': '2,808.00',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%',
#         'regular_discount_2': 3 / 100,
#         'regular_discount_remarks_2': '3%',
#     }
# }

SUPER8_ITEMS    = PriceItem.get_price_items(get_price_rows("SPR8"))
# SUPER8_ITEMS = {
#     'DELICIOUS MISUA 200G': {
#         'platform_item_code': 'DMS2G(BX)',
#         'platform_item_name': 'DELICIOUS Misua 200 G X 24',
#         'unit_price': '708.00',
#         'regular_discount': 3 / 100,
#         'regular_discount_remarks': '3%'
#     },
#     'DELICIOUS PANCIT CANTON 400G': {
#         'platform_item_code': 'DPC4G(BX)',
#         'platform_item_name': 'DELICIOUS Pancit Canton 400 G X 10',
#         'unit_price': '938.00',
#         'regular_discount': 3 / 100,
#         'regular_discount_remarks': '3%'
#     },
#     'DELICIOUS PANCIT CANTON 227G': {
#         'platform_item_code': 'DPC8Z(BX)',
#         'platform_item_name': 'DELICIOUS Pancit Canton 227 G X 15',
#         'unit_price': '853.20',
#         'regular_discount': 3 / 100,
#         'regular_discount_remarks': '3%'
#     },
#     # 'DELICIOUS SPAG 700G+ SAUCE800G': {
#     'DELICIOUS SPAG700G+SAUCE800G-N' : {
#         'platform_item_code': 'DSP7G-WDSSPS8G',
#         'platform_item_name': 'DELICIOUS Spaghetti 700 g x 11 w / DELICIOUS Spaghetti Sauce Pinoy Style 800 g',
#         'unit_price': '1,273.80',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     'DOREEN CONDENSADA MILK 390G': {
#         'platform_item_code': 'DCON',
#         'platform_item_name': 'DOREEN Sweetened Condensed Creamer 390 G X 48',
#         'unit_price': '2,418.00',
#         'regular_discount': 3 / 100,
#         'regular_discount_remarks': '3%'
#     },
#     'DOREEN CONDENSED MILK 1KG': {
#         'platform_item_code': 'DCON1K',
#         'platform_item_name': 'DOREEN Sweetened Condensed Creamer 1 K X 24',
#         'unit_price': '2,848.00',
#         'regular_discount': 3 / 100,
#         'regular_discount_remarks': '3%'
#     }
# }

WALTERMART_ITEMS = PriceItem.get_price_items(get_price_rows("WTMT"))
# WALTERMART_ITEMS = {
#     '162981': {
#         'platform_item_code': 'DBS4G(BX)',
#         'platform_item_name': 'DELICIOUS Pansit Bihon (Sun Dried) 400 g x 12',
#         'unit_price': '621.60',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '151280': {
#         'platform_item_code': 'DPC5G(BX)',
#         'platform_item_name': 'DELICIOUS Pancit Canton 500 G X 10',
#         'unit_price': '1,188.80',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '318855': {
#         'platform_item_code': 'DEN2G(BX)',
#         'platform_item_name': 'DELICIOUS Egg Noodles 200 g x 24',
#         'unit_price': '933.12',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '318854': {
#         'platform_item_code': 'DMMM2G(BX)',
#         'platform_item_name': 'DELICIOUS Mami Miki Molo 200 g x 24',
#         'unit_price': '933.12',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '159580': {
#         'platform_item_code': 'DMS2G(BX)',
#         'platform_item_name': 'DELICIOUS Misua 200 G X 24',
#         'unit_price': '708.00',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '318853': {
#         'platform_item_code': 'DMS100(BX)',
#         'platform_item_name': 'DELICIOUS Misua 100 g x 50',
#         'unit_price': '768.00',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '162982': {
#         'platform_item_code': 'DPM4G(BX)',
#         'platform_item_name': 'DELICIOUS Pansit Malabon 400 g x 10',
#         'unit_price': '518.00',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '318858': {
#         'platform_item_code': 'DCFL9G(BX)',
#         'platform_item_name': 'DELICIOUS Carbonara Fettuccine Linguine 900 g x 15',
#         'unit_price': '1,228.20',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '159578': {
#         'platform_item_code': 'DMC4G-RB(BX)',
#         'platform_item_name': 'DELICIOUS Macaroni 400 g x 20 - Ridge Big',
#         'unit_price': '737.60',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '159577': {
#         'platform_item_code': 'DSP4G(BX)',
#         'platform_item_name': 'DELICIOUS Spaghetti 400g x 32',
#         'unit_price': '1,244.16',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     },
#     '294801': {
#         'platform_item_code': 'DCON1K',
#         'platform_item_name': 'DOREEN Sweetened Condensed Creamer 1 K X 24',
#         'unit_price': '3,098.00',
#         'regular_discount': 10 / 100,
#         'regular_discount_remarks': '10%'
#     },
#     '294797': {
#         'platform_item_code': 'DCON',
#         'platform_item_name': 'DOREEN Sweetened Condensed Creamer 390 G X 48',
#         'unit_price': '2,618.00',
#         'regular_discount': 10 / 100,
#         'regular_discount_remarks': '10%'
#     },
#     '352508': {
#         'platform_item_code': 'SMBMS180',
#         'platform_item_name': 'SM BONUS Special Misua 180 g x 48',
#         'unit_price': '928.00',
#         'regular_discount': 0,
#         'regular_discount_remarks': '0'
#     }
# }

EVER_ITEMS = PriceItem.get_price_items(get_price_rows("EVER"))


# EVER_ITEMS = {
#     '100000059713': {
#         'platform_item_code': 'DPC5G(BX)',
#         'platform_item_name': 'DELICIOUS Pancit Canton 500 G X 10',
#         'unit_price': '1,188.80',
#         'regular_discount': 2 / 100,
#         'regular_discount_remarks': '2%'
#     },
#     '100000059714': {
#         'platform_item_code': 'DPC8Z(BX)',
#         'platform_item_name': 'DELICIOUS Pancit Canton 227 G X 15',
#         'unit_price': '853.20',
#         'regular_discount': 2 / 100,
#         'regular_discount_remarks': '2%'
#     },
#     '100000059715': {
#         'platform_item_code': 'DMS2G(BX)',
#         'platform_item_name': 'DELICIOUS Misua 200 G X 24',
#         'unit_price': '708.00',
#         'regular_discount': 2 / 100,
#         'regular_discount_remarks': '2%'
#     },
#     '100000067498': {
#         'platform_item_code': 'DCON',
#         'platform_item_name': 'DOREEN Sweetened Condensed Creamer 390 G X 48',
#         'unit_price': '2,348.00',
#         'regular_discount': 2 / 100,
#         'regular_discount_remarks': '2%'
#     },
#     '100000078011': {
#         'platform_item_code': 'DCON1K',
#         'platform_item_name': 'DOREEN Sweetened Condensed Creamer 1 K X 24',
#         'unit_price': '2,788.00',
#         'regular_discount': 2 / 100,
#         'regular_discount_remarks': '2%'
#     },
#     '9000009701': {
#         'platform_item_code': 'SQ1/2',
#         'platform_item_name': 'SUPER Q Golden Bihon 500 G X 30',
#         'unit_price': '1,200.00',
#         'regular_discount': 0,
#         'regular_discount_remarks': ''
#     },
#     '100000003709': {
#         'platform_item_code': 'SQPK',
#         'platform_item_name': 'SUPER Q Pansit Palabok 500 G X 30',
#         'unit_price': '1,200.00',
#         'regular_discount': 0,
#         'regular_discount_remarks': ''
#     },
#     '100000094089': {
#         'platform_item_code': 'MLA',
#         'platform_item_name': 'MILKITA Lollipop Assorted Bag',
#         'unit_price': '1,350.00',
#         'regular_discount': 5 / 100,
#         'regular_discount_remarks': '5%'
#     }
# }