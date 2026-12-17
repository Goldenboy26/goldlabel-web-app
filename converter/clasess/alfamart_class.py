from converter.clasess.price_item_class import PriceItem

class AlfamartPriceItem(PriceItem):
    def __init__(self, sku_at_adre, **kwargs):
        super().__init__(**kwargs)
        self.sku_at_adre = sku_at_adre

    def map(self):
        result = super().map()
        result["sku_at_adre"] = self.sku_at_adre
        return result

    @staticmethod
    def get_alfamart_items(rows):
        return {
            row.key_map: AlfamartPriceItem(
                key_map=row.key_map,
                sku_at_adre=row.sku_at_adre,
                platform_item_code=row.platform_item_code,
                platform_item_name=row.platform_item_name,
                unit_price=row.unit_price,
                regular_discount=row.regular_discount,
                regular_discount_remarks=row.regular_discount_remarks,
            ).map()
            for row in rows
        }