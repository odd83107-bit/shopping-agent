"""
Cardcom - מעבד תשלומים ישראלי
חשבוניות אוטומטיות + tokenization לתשלום חוזר
"""
import httpx
import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class PaymentResult:
    success: bool
    payment_url: Optional[str] = None
    transaction_id: Optional[str] = None
    error: Optional[str] = None


class CardcomPayment:
    """
    Cardcom Payment Gateway
    תיעוד: https://kb.cardcom.solutions/
    """

    API_URL = "https://secure.cardcom.solutions/Interface/BillGoldApi.aspx"

    def __init__(self, terminal: str, username: str, api_key: str, test_mode: bool = True):
        self.terminal = terminal
        self.username = username
        self.api_key = api_key
        self.test_mode = test_mode
        self.client = httpx.AsyncClient(timeout=15.0)

    async def create_payment_link(
        self,
        amount: float,
        description: str,
        success_url: str,
        fail_url: str,
        customer_name: str = "",
        customer_phone: str = "",
        installments: int = 1,
    ) -> PaymentResult:
        """יצירת לינק תשלום ב-Cardcom"""
        try:
            params = {
                "TerminalNumber": self.terminal,
                "UserName": self.username,
                "APILevel": "10",
                "codepage": "65001",
                "Operation": "1",
                "CoinID": "1",
                "SumToBill": f"{amount:.2f}",
                "NumOfPayments": str(installments),
                "ReturnValue": description[:50],
                "SuccessRedirectUrl": success_url,
                "FailedRedirectUrl": fail_url,
                "ProductName": description[:50],
                "CustomerName": customer_name,
                "CustomerPhone": customer_phone,
                "IsVirtualTerminalMode": "true" if self.test_mode else "false",
            }

            response = await self.client.get(self.API_URL, params=params)

            if response.status_code == 200:
                from urllib.parse import parse_qs
                result = parse_qs(response.text)
                response_code = result.get("ResponseCode", [""])[0]

                if response_code == "0":
                    return PaymentResult(
                        success=True,
                        payment_url=result.get("url", [""])[0],
                        transaction_id=result.get("InternalDealNumber", [""])[0],
                    )
                else:
                    return PaymentResult(
                        success=False,
                        error=result.get("Description", ["שגיאה"])[0]
                    )

        except Exception as e:
            logger.error(f"Cardcom error: {e}")
            return PaymentResult(success=False, error=str(e))

    async def close(self):
        await self.client.aclose()
