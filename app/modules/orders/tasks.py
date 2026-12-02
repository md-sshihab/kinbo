
import logging

from app.core.email import EmailService

logger = logging.getLogger(__name__)


async def send_order_confirmation_email(
    email: str,
    full_name: str,
    order_id: str,
    total_amount: str,
) -> None:
    try:
        await EmailService().send_email(
            to_email=email,
            subject=f"Order #{order_id} confirmed",
            body=(
                f"Hello {full_name},\n\n"
                f"Your order {order_id} has been confirmed.\n"
                f"Order total: {total_amount}\n\n"
                "Thank you for shopping with Kinbo!"
            ),
            html_body=(
                "<h2>Order Confirmed!</h2>"
                f"<p>Hello {full_name},</p>"
                f"<p>Your order <strong>{order_id}</strong> "
                "has been confirmed.</p>"
                f"<p>Order total: {total_amount}</p>"
                "<p>Thank you for shopping with Kinbo!</p>"
            ),
        )
    except Exception:
        logger.exception(
            "Order confirmation email failed for order %s",
            order_id,
        )


async def send_order_status_email(
    email: str,
    full_name: str,
    order_id: str,
    status: str,
) -> None:
    status_messages = {
        "shipped": (
            "Your order has been shipped and is on its way."
        ),
        "delivered": (
            "Your order has been successfully delivered."
        ),
    }

    message = status_messages.get(status)

    if message is None:
        return

    try:
        await EmailService().send_email(
            to_email=email,
            subject=f"Order #{order_id} {status.title()}",
            body=(
                f"Hello {full_name},\n\n"
                f"{message}\n"
                f"Order ID: {order_id}\n\n"
                "Thank you for shopping with Kinbo!"
            ),
            html_body=(
                f"<h2>Order {status.title()}</h2>"
                f"<p>Hello {full_name},</p>"
                f"<p>{message}</p>"
                f"<p>Order ID: <strong>{order_id}</strong></p>"
                "<p>Thank you for shopping with Kinbo!</p>"
            ),
        )
    except Exception:
        logger.exception(
            "Order status email failed: order=%s status=%s",
            order_id,
            status,
        )
