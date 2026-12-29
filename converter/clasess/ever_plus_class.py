class EverPlus:
    @staticmethod
    def get_ever_stores(rows):
        return {row.key_map: row.cardname for row in rows}

