class SM:
    def __init__(self, key_map, cardcode, cardname, warehouse, itemwarehouse):
        self.key_map = key_map
        self.cardcode = cardcode
        self.cardname = cardname
        self.warehouse = warehouse
        self.itemwarehouse = itemwarehouse

    def map(self):
        return {
            "CardCode": self.cardcode,
            "CardName": self.cardname,
            "Warehouse": self.warehouse,
            "ItemWarehouse": self.itemwarehouse,
        }

    @staticmethod
    def get_sm_stores(rows):
        return {
            row.key_map: SM(
                key_map=row.key_map,
                cardcode=row.cardcode,
                cardname=row.cardname,
                warehouse=row.warehouse,
                itemwarehouse=row.itemwarehouse,
            ).map()
            for row in rows
        }