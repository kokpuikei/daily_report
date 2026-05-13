import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict, Any

logger = logging.getLogger(__name__)


class EmailSender:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.smtp_config = config.get('smtp', {})

        self.host = self.smtp_config.get('host', 'smtp.gmail.com')
        self.port = self.smtp_config.get('port', 587)

        # TLS（587）
        self.use_tls = self.smtp_config.get('use_tls', True)

        # SSL（465）
        self.use_ssl = self.smtp_config.get('use_ssl', False)

        self.sender_email = self.smtp_config.get('sender_email', '')
        self.sender_password = self.smtp_config.get('sender_password', '')
        self.recipient_email = self.smtp_config.get('recipient_email', '')

        self.email_config = self.smtp_config.get('email', {})
        self.subject_prefix = self.email_config.get('subject_prefix', '【每日简报】')
        self.from_name = self.email_config.get('from_name', 'Daily Briefing Agent')

    def send_email(self, html_content: str, subject: str) -> bool:
        msg = MIMEMultipart()
        msg['From'] = f'{self.from_name} <{self.sender_email}>'
        msg['To'] = self.recipient_email
        msg['Subject'] = subject

        msg.attach(MIMEText(html_content, 'html', 'utf-8'))

        server = None

        try:
            # SSL 模式（适用于 465）
            if self.use_ssl:
                server = smtplib.SMTP_SSL(self.host, self.port)

            # TLS 模式（适用于 587）
            elif self.use_tls:
                server = smtplib.SMTP(self.host, self.port)
                server.ehlo()
                server.starttls()
                server.ehlo()

            # 普通 SMTP（不推荐）
            else:
                server = smtplib.SMTP(self.host, self.port)

            # 登录
            server.login(
                self.sender_email,
                self.sender_password
            )

            # 发送
            server.send_message(msg)

            logger.info(
                f"Email sent successfully to {self.recipient_email}"
            )

            return True

        except smtplib.SMTPAuthenticationError:
            logger.error(
                "SMTP authentication failed. Please check your email and authorization code"
            )
            return False

        except smtplib.SMTPException as e:
            logger.error(
                f"SMTP error: {e}"
            )
            return False

        except Exception as e:
            logger.error(
                f"Failed to send email: {e}"
            )
            return False

        finally:
            if server:
                try:
                    server.quit()
                except Exception:
                    pass

    def send_daily_report(
        self,
        html_content: str,
        report_date_str: str
    ) -> bool:
        subject = f"{self.subject_prefix}{report_date_str}每日精选日报"
        return self.send_email(
            html_content,
            subject
        )