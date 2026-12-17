# import requests
# from click import prompt
#
# from requests.packages.urllib3.exceptions import InsecureRequestWarning
# requests.packages.urllib3.disable_warnings(InsecureRequestWarning)
#
# from dotenv import load_dotenv
#
# load_dotenv()
#
# SERVICE_LAYER_URL = f"https://WIN-N6TJO4HIPLL:50000/b1s/v1/"
# USERNAME = "manager"
# PASSWORD = "1234"
# COMPANYDB = "GLRI_PROD"
#
# session = requests.Session()
# login_url = f"{SERVICE_LAYER_URL}Login"
# login_payload = {
#     "UserName": USERNAME,
#     "Password": PASSWORD,
#     "CompanyDB": COMPANYDB
# }
#
# try:
#     login_response = session.post(login_url, json=login_payload, verify=False)
#     if login_response.status_code == 200:
#         print("Login successful!")
#     else:
#         print(f"Login failed: {login_response.text}")
#         exit()
#
#     view_name = "GetOrdersB1SLQuery"
#     exec_url = f"{SERVICE_LAYER_URL}SQLViews('{view_name}')/Expose"
#
#     response = session.post(exec_url, verify=False)
#     if response.status_code == 204:
#
#         next_link = ""
#         while True:
#             params = {}
#             if next_link:
#                 data_url = f"{SERVICE_LAYER_URL}/view.svc/{next_link}"
#             else:
#                 data_url = f"{SERVICE_LAYER_URL}/view.svc/GetOrdersB1SLQuery"
#
#             data_response = session.get(data_url, verify=False)
#             if data_response.status_code == 200:
#                 print(data_response.json())
#                 results = data_response.json().get('value', [])
#                 for row in results:
#                     print(f"Data: {row}")
#
#                 next_btn = prompt("Next")
#                 if next_btn == '1':
#                     next_link = data_response.json().get('odata.nextLink', '')
#                     continue
#                 else: break
#
#     else:
#         print(f"Still failing. Error: {response.text}")
#
#     # params = {
#     #     "ParamList": "dateFrom='2025-01-01'"
#     # }
#
#     # response = session.post(exec_url, json=params, verify=False)
#
#     # try:
#     #     del_response = session.delete(f"{SERVICE_LAYER_URL}/SQLQueries('GetInvoicesByDate')", verify=False)
#     # except Exception as e:
#     #     print(e)
#
#
#     # response = session.post(exec_url, verify=False)
#     #
#     # if response.status_code == 200:
#     #     results = response.json().get('value', [])
#     #     for row in results:
#     #         print(f"Doc: {row}")
#     # else:
#     #     print(f"Error: {response.text}")
#
#
#     # get request using service layer API
#     # response = session.post(f"{base_url}/SQLQueries", json=sql_data, verify=False)
#     # if response.status_code == 201:
#     #     print("Query registered successfully!")
#     #
#     # # bp_url = f"{SERVICE_LAYER_URL}BusinessPartners?$top=5"
#     # bp_url = f"{SERVICE_LAYER_URL}Orders"
#     #
#     # bp_response = session.get(bp_url, verify=False)
#     #
#     # if bp_response.status_code == 200:
#     #     bp_data = bp_response.json()
#     #     print("Successfully retrieved Business Partners:")
#     #     for bp in bp_data.get('value', []):
#     #         pprint.pprint(f"- Code: {bp}")
#     # else:
#     #     print(f"Failed to retrieve BPs: {bp_response.text}")
#
# except requests.exceptions.RequestException as e:
#     print(f"An error occurred: {e}")
#
# finally:
#     logout_url = f"{SERVICE_LAYER_URL}Logout"
#     session.post(logout_url, verify=False)
#     print("Logged out.")
