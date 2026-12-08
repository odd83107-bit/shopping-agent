"""
WhatsApp Business API handler דרך 360dialog.
מקבל הודעות ומחזיר המלצות קנייה.
"""
import httpx
import hashlib
import hmac
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class WhatsAppHandler:
    """
    360dialog WhatsApp Business API.
    מחיר: €49/חודש flat - ללא עלות per-message נוספת.
    """

    API_URL = "https://waba.360dialog.io/v1"

    def __init__(self, api_key: str, phone_id: str, webhook_secret: str):
        self.api_key = api_key
        self.phone_id = phone_id
        self.webhook_secret = webhook_secret
        self.client = httpx.AsyncClient(
            base_url=self.API_URL,
            headers={
                "D360-API-KEY": api_key,
                "Content-Type": "application/json",
            },
            timeout=15.0,
        )

    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        """אימות שהבקשה מגיעה מ-WhatsApp/360dialog"""
        expected = hmac.new(
            self.webhook_secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected, signature)

    async def send_text(self, to: str, message: str) -> bool:
        """שליחת הודעת טקסט"""
        try:
            response = await self.client.post("/messages", json={
                "recipient_type": "individual",
                "to": to,
                "type": "text",
                "text": {"body": message}
            })
            return response.status_code == 201
        except Exception as e:
            logger.error(f"WhatsApp send error: {e}")
            return False

    async def send_product_results(
        self,
        to: str,
        products: list[dict],
        recommendation: str,
        payment_link: Optional[str] = None
    ) -> bool:
        """שליחת תוצאות חיפוש עם כפתורי פעולה"""
        if not products:
            return await self.send_text(to, "לא מצאתי מוצרים תואמים. נסה לחפש אחרת.")

        # בנה הודעת תוצאות
        lines = ["🔍 *תוצאות החיפוש שלך:*\n"]
        for i, p in enumerate(products[:5], 1):
            lines.append(
                f"{i}. *{p['name']}*\n"
                f"   💰 ₪{p['price']:.0f} ב{p['store']}\n"
                f"   🚚 {p.get('shipping', 'משלוח רגיל')}"
            )

        lines.append(f"\n💡 *המלצה:*\n{recommendation}")

        if payment_link:
            lines.append(f"\n✅ לרכישה: {payment_link}")

        message = "\n".join(lines)

        # אם יש לינק תשלום - שלח עם כפתור
        if payment_link:
            try:
                response = await self.client.post("/messages", json={
                    "recipient_type": "individual",
                    "to": to,
                    "type": "interactive",
                    "interactive": {
                        "type": "button",
                        "body": {"text": message},
                        "action": {
                            "buttons": [
                                {
                                    "type": "url",
                                    "title": "🛒 לרכישה",
                                    "url": payment_link
                                }
                            ]
                        }
                    }
                })
                return response.status_code == 201
            except Exception:
                pass

        return await self.send_text(to, message)

    async def send_typing(self, to: str):
        """הצגת 'מקליד...' בזמן עיבוד"""
        try:
            await self.client.post("/messages", json={
                "recipient_type": "individual",
                "to": to,
                "type": "reaction",
                "reaction": {"message_id": "", "emoji": "⏳"}
            })
        except Exception:
            pass

    async def close(self):
        await self.client.aclose()


def parse_whatsapp_message(webhook_data: dict) -> Optional[dict]:
    """חילוץ הודעה נכנסת מ-webhook של 360dialog"""
    try:
        messages = (
            webhook_data
            .get("entry", [{}])[0]
            .get("changes", [{}])[0]
            .get("value", {})
            .get("messages", [])
        )

        if not messages:
            return None

        msg = messages[0]
        return {
            "from": msg.get("from"),
            "text": msg.get("text", {}).get("body", ""),
            "type": msg.get("type"),
            "message_id": msg.get("id"),
        }
    except Exception:
        return None
