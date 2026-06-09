from datetime import datetime, timezone

import resend

from app.config import Settings


class EmailService:
    def __init__(self, settings: Settings):
        resend.api_key = settings.RESEND_API_KEY
        self.from_addr = settings.RESEND_FROM_EMAIL
        self.app_url = settings.APP_URL

    def _send(self, to: str, subject: str, html: str) -> None:
        resend.Emails.send({
            "from": self.from_addr,
            "to": [to],
            "subject": subject,
            "html": html,
        })

    def send_welcome(self, to_email: str, tenant_name: str, trial_ends_at: datetime) -> None:
        ends = trial_ends_at if trial_ends_at.tzinfo else trial_ends_at.replace(tzinfo=timezone.utc)
        days = (ends - datetime.now(timezone.utc)).days
        self._send(
            to_email,
            f"ברוכים הבאים ל-Social CRM — {days} ימי ניסיון חינמי",
            f"""
            <h2>שלום! ברוכים הבאים 🎉</h2>
            <p>חשבון <strong>{tenant_name}</strong> נוצר בהצלחה.</p>
            <p>יש לכם <strong>{days} ימים</strong> של ניסיון חינמי מלא.</p>
            <p><a href="{self.app_url}/app/dashboard">התחילו עכשיו →</a></p>
            """,
        )

    def send_trial_day3(self, to_email: str, post_count: int) -> None:
        self._send(
            to_email,
            "3 ימים ל-Social CRM — איך מתקדמים?",
            f"""
            <h2>שלושה ימים בפנים 💪</h2>
            <p>כבר יצרתם <strong>{post_count} פוסטים</strong>!</p>
            <p>הצעד הבא: הריצו ניתוח SEO על הפוסטים שלכם.</p>
            <p><a href="{self.app_url}/app/seo">ניתוח SEO עכשיו →</a></p>
            """,
        )

    def send_trial_day7_cc_required(self, to_email: str) -> None:
        self._send(
            to_email,
            "7 ימי ניסיון עברו — הוסיפו כרטיס אשראי להמשיך",
            f"""
            <h2>שבוע ראשון הסתיים!</h2>
            <p>עוד 7 ימים לסיום הניסיון החינמי.</p>
            <p>הוסיפו כרטיס אשראי עכשיו כדי לא לאבד את הנתונים שלכם.</p>
            <p><a href="{self.app_url}/billing/upgrade">הוסף כרטיס אשראי →</a></p>
            """,
        )

    def send_trial_day10(self, to_email: str, days_left: int) -> None:
        self._send(
            to_email,
            f"עוד {days_left} ימים לסיום הניסיון שלכם",
            f"""
            <h2>⏰ עוד {days_left} ימים!</h2>
            <p>הניסיון החינמי שלכם מסתיים בקרוב.</p>
            <p>שדרגו עכשיו ושמרו על כל הנתונים, הפוסטים והדוחות שלכם.</p>
            <p><a href="{self.app_url}/billing/upgrade">שדרוג עכשיו — $99/חודש →</a></p>
            """,
        )

    def send_trial_day13(self, to_email: str) -> None:
        self._send(
            to_email,
            "⚠️ יום אחרון לניסיון — שדרגו עכשיו",
            f"""
            <h2>מחר הניסיון מסתיים!</h2>
            <p>כדי לא לאבד גישה לכל הנתונים שלכם — שדרגו היום.</p>
            <p><a href="{self.app_url}/billing/upgrade" style="background:#4F46E5;color:white;padding:12px 24px;border-radius:6px;">שדרג עכשיו →</a></p>
            """,
        )

    def send_trial_expired(self, to_email: str) -> None:
        self._send(
            to_email,
            "הניסיון שלכם הסתיים — שחזרו את הגישה",
            f"""
            <h2>הניסיון החינמי הסתיים 😢</h2>
            <p>הנתונים שלכם שמורים — שדרגו תוך 30 יום לשחזר גישה מלאה.</p>
            <p><a href="{self.app_url}/billing/upgrade">שחזר גישה עכשיו →</a></p>
            """,
        )

    def send_invoice_paid(self, to_email: str, amount_usd: float, period_end: str) -> None:
        self._send(
            to_email,
            "קבלה — תשלום התקבל",
            f"""
            <h2>תשלום התקבל ✅</h2>
            <p>סכום: <strong>${amount_usd:.2f}</strong></p>
            <p>תוקף עד: {period_end}</p>
            """,
        )

    def send_payment_failed(self, to_email: str, amount_usd: float) -> None:
        self._send(
            to_email,
            "⚠️ תשלום נכשל — עדכנו את פרטי התשלום",
            f"""
            <h2>לא הצלחנו לחייב ${amount_usd:.2f}</h2>
            <p>עדכנו את פרטי כרטיס האשראי שלכם למנוע הפסקת שירות.</p>
            <p><a href="{self.app_url}/billing/portal">עדכון פרטי תשלום →</a></p>
            """,
        )
