import os
import uuid
import requests
from typing import Optional, Dict, Any, List

MERCURY_BASE_URL = "https://api.mercury.com/api/v1"

###############################################################################
class MercuryError(Exception):
    pass

##############################################################################
class MercuryClient:
    def __init__(self, api_key: str, account_id: str, base_url: str = MERCURY_BASE_URL):
        """
        api_key: OAuth2 access token (Bearer token) from Mercury.
        """
        self.api_key = api_key
        self.account_id = account_id
        self.base_url = base_url.rstrip("/")

    ##############################################################################
    def _headers(self, idempotency_key: Optional[str] = None) -> Dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        if idempotency_key:
            # If your docs say X-Idempotency-Key instead, change this header name.
            headers["Idempotency-Key"] = idempotency_key
        return headers

    ##############################################################################
    # ---------- Recipients ----------
    ##############################################################################
    def get_account(self) -> Dict[str, Any]:        
        url = f"{self.base_url}/account/{self.account_id}"
        resp = requests.get(url, headers=self._headers())
        if not resp.ok:
            raise MercuryError(f"Error Getting Account: {resp.status_code} {resp.text}")
        return resp.json()

    ##############################################################################
    # ---------- Recipients ----------
    ##############################################################################
    def list_recipients(self) -> List[Dict[str, Any]]:
        url = f"{self.base_url}/recipients"
        resp = requests.get(url, headers=self._headers())
        if not resp.ok:
            raise MercuryError(f"Error listing recipients: {resp.status_code} {resp.text}")
        return resp.json().get("recipients", resp.json())

    ##############################################################################
    def find_matching_ach_recipient(
        self,
        name: str,
        routing_number: Optional[str] = None,
        account_number: Optional[str] = None,
        electronicAccountType: Optional[str] = None,
        address: Optional[str] = None,
        address2: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        postal_code: Optional[str] = None,
        email: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Very simple client-side match for ACH recipients. You may want something more robust
        depending on how you structure recipients.
        """

        recipients = self.list_recipients()
        for r in recipients:
            if r.get("name") != name:
                continue

            if email not in (r.get("emails") or []):
                continue

            electronicRoutingInfo = r.get("electronicRoutingInfo", {}) or {}
            rn = electronicRoutingInfo.get("routingNumber")
            an = electronicRoutingInfo.get("accountNumber")
            at = electronicRoutingInfo.get("electronicAccountType")

            ea = electronicRoutingInfo.get("address", {}) or {}           
            addr_line1 = ea.get("address1")
            addr_line2 = ea.get("address2")
            addr_city = ea.get("city")
            addr_state = ea.get("region")
            addr_postal = ea.get("postalCode")

            if routing_number and rn and routing_number != rn:
                continue
            if account_number and an and account_number != an:
                continue
            if electronicAccountType and at and electronicAccountType != at:
                continue
            if address and addr_line1 and address != addr_line1:
                continue
            if address2 and addr_line2 and address2 != addr_line2:
                continue
            if city and addr_city and city != addr_city:
                continue
            if state and addr_state and state != addr_state:
                continue
            if postal_code and addr_postal and postal_code != addr_postal:
                continue
            return r

        return None

    ##############################################################################
    def find_matching_check_recipient(
        self,
        name: str,
        address: Optional[str] = None,
        address2: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        postal_code: Optional[str] = None,
        email: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Very simple client-side match for check recipients. You may want something more robust
        depending on how you structure recipients.
        """
        recipients = self.list_recipients()
        for r in recipients:

            if r.get("status") != 'active':
                continue
            
            if r.get("name") != name:
                continue

            if r.get('contactEmail') != email:
                continue

            details = r.get("defaultAddress", {}) or {}
            
            addr_line1 = details.get("address1")
            addr_line2 = details.get("address2")
            addr_city = details.get("city")
            addr_state = details.get("region")
            addr_postal = details.get("postalCode")

            if address and addr_line1 and address != addr_line1:
                continue
            if address2 and addr_line2 and address2 != addr_line2:
                continue
            if city and addr_city and city != addr_city:
                continue
            if state and addr_state and state != addr_state:
                continue
            if postal_code and addr_postal and postal_code != addr_postal:
                continue
            return r

        return None

    ##############################################################################
    def create_ach_recipient(
        self,
        name: str,
        email: str,
        address: str,
        address2: str,
        city: str,
        state: str,
        postal_code: str,
        routing_number: str,
        account_number: str,
        electronicAccountType: str,
    ) -> Dict[str, Any]:
        """
        Creates a new recipient with ACH bank details.
        Confirm the `details` structure with the Mercury docs for your account.
        """
        url = f"{self.base_url}/recipients"
        payload = {
            "name": name,
            "emails": [email],
            # The exact structure under `details` may differ slightly.
            "electronicRoutingInfo": {
                "electronicAccountType": electronicAccountType,
                "routingNumber": routing_number,
                "accountNumber": account_number,
                "address": {
                    "address1": address,
                    "address2": address2,
                    "city": city,
                    "region": state,
                    "postalCode": postal_code,
                    "country": "US",
                }
            }
        }

        resp = requests.post(url, json=payload, headers=self._headers())
        if not resp.ok:
            raise MercuryError(f"Error creating ACH recipient: {resp.status_code} {resp.text}")
        return resp.json()

    ##############################################################################
    def create_check_recipient(
        self,
        name: str,
        address: str,
        address2: str,
        city: str,
        state: str,
        postal_code: str,
        email: str,
    ) -> Dict[str, Any]:
        """
        Creates a recipient suitable for check payments (mailing address).
        Again, confirm the exact field names with your docs.
        """
        url = f"{self.base_url}/recipients"
        payload = {
            "name": name,
            "emails": [email],
            "contactEmail": email,
            "checkInfo": {
                "address": {
                        "address1": address,
                        "address2": address2,
                        "city": city,
                        "region": state,
                        "postalCode": postal_code,
                        "country": "US",
                    }
                }
            }

        resp = requests.post(url, json=payload, headers=self._headers())
        if not resp.ok:
            raise MercuryError(f"Error creating check recipient: {resp.status_code} {resp.text}")
        return resp.json()

    ##############################################################################
    # ---------- Transactions ----------
    ##############################################################################
    def create_transaction(
        self,
        recipient_id: str,
        amount: float,
        memo: str,
        note: str,
        payment_method: str, # ach or check
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        
        # Make sure there is enough funds in your account to cover the transaction.
        account = self.get_account()
        available_balance = float(account.get("availableBalance", "0.00"))
        current_balance = float(account.get("currentBalance", "0.00"))
        balance = min(available_balance, current_balance)
        if balance < amount:
            raise ValueError(f"Insufficient funds: ${amount:.2f} needed > ${balance:.2f} balance.")

        if payment_method == 'ach':
            url = f"{self.base_url}/account/{self.account_id}/transactions"
        else:
            url = f"{self.base_url}/account/{self.account_id}/request-send-money"

        if idempotency_key is None:
            idempotency_key = str(uuid.uuid4())


        payload = {
            "recipientId": recipient_id,
            "paymentMethod": payment_method,
            "amount": amount,                 # e.g., 123.45
            "currency": "USD",                # 'USD'
            "idempotencyKey": idempotency_key,
            "note": note,
            "externalMemo": memo,
        }

        resp = requests.post(
            url,
            json=payload,
            headers=self._headers(idempotency_key=idempotency_key),
        )

        if resp.status_code == 409:
            # Idempotency conflict; often means transaction was already created.
            # You can decide how you want to handle this.
            raise MercuryError(f"Idempotent transaction conflict: {resp.text}")

        if not resp.ok:
            raise MercuryError(f"Error creating transaction: {resp.status_code} {resp.text}")

        return resp.json()

    ##############################################################################
    def list_transactions(
        self,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}/account/{self.account_id}/transactions"

        resp = requests.get(url, headers=self._headers(), params=params)
        if not resp.ok:
            raise MercuryError(f"Error listing transactions: {resp.status_code} {resp.text}")
        return resp.json()

    ##############################################################################
    def get_transaction(
        self,
        transaction_id: str,
    ) -> Dict[str, Any]:
        
        url = f"{self.base_url}/account/{self.account_id}/transaction/{transaction_id}"

        resp = requests.get(url, headers=self._headers())
        if not resp.ok:
            raise MercuryError(f"Error getting transaction {transaction_id}: {resp.status_code} {resp.text}")
        return resp.json()


    ##############################################################################
    def create_webhook(self, webhook_url: str) -> Dict[str, Any]:
        
        url = f"{self.base_url}/webhooks"

        resp = requests.post(url,
                             json={"url": webhook_url},
                             headers=self._headers())
        if not resp.ok:
            raise MercuryError(f"Error creating webhook")
        return resp.json()
    

    ##############################################################################
    def verify_webhook(self, webhook_id: str) -> Dict[str, Any]:
        
        url = f"{self.base_url}/webhooks/{webhook_id}/verify"

        resp = requests.post(url, headers=self._headers())
        if not resp.ok:
            raise MercuryError(f"Error validating webhook")
        return resp

    ##############################################################################
    def verify_webhook(self, webhook_id: str) -> Dict[str, Any]:
        
        url = f"{self.base_url}/webhooks/{webhook_id}/verify"

        resp = requests.post(url, headers=self._headers())
        if not resp.ok:
            raise MercuryError(f"Error validating webhook")
        return resp

    ##############################################################################
    def delete_webhook(self, webhook_id: str) -> Dict[str, Any]:
        
        url = f"{self.base_url}/webhooks/{webhook_id}"

        resp = requests.delete(url, headers=self._headers())
        if not resp.ok:
            raise MercuryError(f"Error deleting webhook")
        return resp
