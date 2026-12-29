class Ultramega:
    def __init__(self, key_map, cardcode, cardname, shiptocode):
        self.key_map = key_map
        self.cardcode = cardcode
        self.cardname = cardname
        self.shiptocode = shiptocode

    def map(self):
        return {
            "CardCode": self.cardcode,
            "CardName": self.cardname,
            "ShipToCode": self.shiptocode,
        }

    @staticmethod
    def get_ultramega_stores(rows):
        return {
            row.key_map: Ultramega(
                key_map=row.key_map,
                cardcode=row.cardcode,
                cardname=row.cardname,
                shiptocode=row.shiptocode,
            ).map()
            for row in rows
        }
