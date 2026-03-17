from datetime import datetime

def format_date(value, format="%B %d, %Y"):
    if value is None:
        return ""
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace('Z', '+00:00'))
        except ValueError:
            return value

    return value.strftime(format) if value else ""

