class Super8:
    def __init__(self, key_map, cardcode, cardname, address):
        self.key_map = key_map
        self.cardcode = cardcode
        self.cardname = cardname
        self.address = address

    def map(self):
        return {
            "cardcode": self.cardcode,
            "cardname": self.cardname,
            "address": self.address,
        }

    @staticmethod
    def get_super8_stores(rows):
        return {
            row.key_map: Super8(
                key_map=row.key_map,
                cardcode=row.cardcode,
                cardname=row.cardname,
                address=row.address,
            ).map()
            for row in rows
        }

