from app.core.constants import ResponseType


def get_data_to_list(session, title: str, base_url: str, url: str, timeout: int) -> list:
    list = []
    while url:
        response = session.get(url, verify=False, timeout=timeout)
        if response.status_code != 200:
            logger.debug(f"Get {title} failed: status=%s", response.status_code)
            break
        data = response.json()

        data.extend(data.get("value", []))

        url = data.get("@odata.nextLink")

        if url and not url.startswith("http"):
            url = f"{base_url}/{url}"

    if len(list) == 0:
        return None
    return list