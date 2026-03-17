import os
import logging
import requests
from click import prompt
from dotenv import load_dotenv
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


load_dotenv()

logger = logging.getLogger(__name__)
SERVICE_LAYER_URL = os.getenv("SAP_SERVICE_LAYER_URL", "").rstrip('/') + '/'
USERNAME = os.getenv("SAP_USERNAME", "")
PASSWORD = os.getenv("SAP_PASSWORD", "")
COMPANYDB = os.getenv("SAP_COMPANYDB", "")
VERIFY_SSL = os.getenv("SAP_VERIFY_SSL", "").lower() != "false"
TIMEOUT = 10

if not SERVICE_LAYER_URL or not USERNAME or not PASSWORD:
    logger.error("SAP script disabled: Missing SERVICE_LAYER_URL or credentials in environment")
else:
    session = requests.Session()

    login_url = f"{SERVICE_LAYER_URL}Login"
    login_payload = {
        "UserName": USERNAME,
        "Password": PASSWORD,
        "CompanyDB": COMPANYDB
    }

    try:
        response = requests.post(login_url, json=login_payload, verify=False, timeout=TIMEOUT)
        if response.status_code == 200:
            print("Login Successful!")
        else:
            print(f"Error: {response.status_code}")
            print(response.text)

        exec_url1 = f"{SERVICE_LAYER_URL}Orders(1)"
        response = session.post(exec_url1, verify=False, timeout=TIMEOUT)
        print(response.text)
        if response.status_code == 204:
            print(response.json())

        view_name = "GetOrdersB1SLQuery"
        exec_url = f"{SERVICE_LAYER_URL}SQLViews('{view_name}')/Expose"
        response = session.post(exec_url, verify=False, timeout=TIMEOUT)
        print(response)
        if response.status_code == 204:
            next_link = ""
            while True:
                if next_link:
                    data_url = f"{SERVICE_LAYER_URL}/view.svc/{next_link}"
                else:
                    data_url = f"{SERVICE_LAYER_URL}/view.svc/{view_name}"

                data_response = session.get(data_url, verify=VERIFY_SSL, timeout=TIMEOUT)
                if data_response.status_code == 200:
                    data = data_response.json()
                    results = data.get('value', [])
                    for row in results:
                        print(f"Data: {row}")

                    next_btn = prompt("Next (press 1 to continue)")
                    if next_btn == '1':
                        next_link = data.get('odata.nextLink', '')
                        continue
                    else:
                        break
                else:
                    logger.error("Failed to fetch view data: %s", data_response.text)
                    break
        else:
            logger.error("Expose view failed: %s", response.text)

    except requests.exceptions.RequestException as e:
        logger.exception("An error occurred while communicating with SAP: %s", e)

    finally:
        logout_url = f"{SERVICE_LAYER_URL}Logout"
        try:
            session.post(logout_url, verify=False, timeout=TIMEOUT)
        except Exception:
            logger.debug("Ignored logout failure")
        logger.info("Logged out.")
        print("Logged out.")
