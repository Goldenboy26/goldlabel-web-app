class PriceItem:
    def __init__(self, key_map, platform_item_code, platform_item_name,
                 unit_price, regular_discount, regular_discount_remarks):
        self.key_map = key_map
        self.platform_item_code = platform_item_code
        self.platform_item_name = platform_item_name
        self.unit_price = unit_price
        self.regular_discount = regular_discount
        self.regular_discount_remarks = regular_discount_remarks

    def map(self):
        return {
            "platform_item_code": self.platform_item_code,
            "platform_item_name": self.platform_item_name,
            "unit_price": self.unit_price,
            "regular_discount": self.regular_discount,
            "regular_discount_remarks": self.regular_discount_remarks,
        }

    @staticmethod
    def get_price_items(rows):
        return {
            row.key_map: PriceItem(
                key_map=row.key_map,
                platform_item_code=row.platform_item_code,
                platform_item_name=row.platform_item_name,
                unit_price=row.unit_price,
                regular_discount=row.regular_discount,
                regular_discount_remarks=row.regular_discount_remarks,
            ).map()
            for row in rows
        }
