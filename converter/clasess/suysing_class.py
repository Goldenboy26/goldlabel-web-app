from converter.clasess.price_item_class import PriceItem


class SuySing:
    @staticmethod
    def get_suysing_stores(rows):
        return {row.key_map: row.cardname for row in rows}

class SuySingPriceItem(PriceItem):
    def __init__(self, regular_discount_2, regular_discount_remarks_2, **kwargs):
        super().__init__(**kwargs)
        self.regular_discount_2 = regular_discount_2
        self.regular_discount_remarks_2 = regular_discount_remarks_2

    def map(self):
        result = super().map()
        result["regular_discount_2"] = self.regular_discount_2
        result["regular_discount_remarks_2"] = self.regular_discount_remarks_2
        return result

    @staticmethod
    def get_suysing_items(rows):
        return {
            row.key_map: SuySingPriceItem(
                key_map=row.key_map,
                platform_item_code=row.platform_item_code,
                platform_item_name=row.platform_item_name,
                unit_price=row.unit_price,
                regular_discount=row.regular_discount,
                regular_discount_remarks=row.regular_discount_remarks,
                regular_discount_2=row.regular_discount_2,
                regular_discount_remarks_2=row.regular_discount_remarks_2,
            ).map()
            for row in rows
        }