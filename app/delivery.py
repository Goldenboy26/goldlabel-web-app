from sap_client import SAPClient

class Delivery:
    def __init__(self):
        self.client = SAPClient()
        self.client.login()

    def get_all_deliveries(self, top: int = 10, skip: int = 0) -> Optional[Dict]:
        # if not self.is_authenticated:
        #     if not self.login():
        #         return None

        try:
            url = f"{self.base_url}/DeliveryNotes?$top={top}&$skip={skip}"
            response = selfclient.session.get(url, verify=False, timeout=TIMEOUT)

            if response.status_code == 200:
                return response.json()
            logger.debug("Get Delivery Orders failed: status=%s", response.status_code)
            return None
        except requests.RequestException as e:
            logger.exception("Get delivery orders request failed: %s", e)
            return None
        except Exception as e:
            logger.exception("Unexpected error getting delivery orders: %s", e)
            return None



    def get_delivery_by_id(self, id: int = 0) -> Optional[Dict]:
        # if not self.is_authenticated:
        #     if not self.login():
        #         return None

        try:
            url = f"{self.base_url}/DeliveryNotes({id})"
            response = self.session.get(url, verify=False, timeout=TIMEOUT)

            if response.status_code == 200:
                return response.json()
            logger.debug("Get Delivery Order failed: status=%s", response.status_code)
            return None
        except requests.RequestException as e:
            logger.exception("Get delivery order request failed: %s", e)
            return None
        except Exception as e:
            logger.exception("Unexpected error getting delivery order: %s", e)
            return None
