from decimal import Decimal


def currency_format(value):
    if value is None or value == "":
        return "0.00"

    try:
        num_value = float(value)
        return "{:,.2f}".format(num_value)
    except (ValueError, TypeError):
        return value


