import os
import json
from mercury_client import MercuryClient
from dotenv import load_dotenv

load_dotenv(dotenv_path='.env')

MERCURY_ACCOUNT_ID = os.environ['MERCURY_ACCOUNT_ID']
MERCURY_API_KEY = os.environ['MERCURY_API_KEY']

mc = MercuryClient(api_key=MERCURY_API_KEY, account_id=MERCURY_ACCOUNT_ID)
transactions = mc.list_transactions()

print_json = json.dumps(transactions, indent=2)
print(print_json)
