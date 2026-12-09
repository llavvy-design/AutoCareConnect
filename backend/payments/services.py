import base64
import logging
from datetime import datetime
from decimal import Decimal

import requests
from django.conf import settings
from django.utils import timezone


logger = logging.getLogger(__name__)


class DarajaError(Exception):
    pass


def normalize_phone_number(value):
    digits = "".join(character for character in str(value) if character.isdigit())

    if digits.startswith("0") and len(digits) == 10:
        digits = "254" + digits[1:]
    elif digits.startswith("254") and len(digits) == 12:
        pass
    elif len(digits) == 9 and digits.startswith(("7", "1")):
        digits = "254" + digits
    else:
        raise ValueError("Enter a valid Kenyan mobile number, such as 0712345678 or 254712345678.")

    if len(digits) != 12 or not digits.startswith("254"):
        raise ValueError("Enter a valid Kenyan mobile number.")

    return digits


def get_daraja_base_url():
    if settings.MPESA_ENVIRONMENT.lower() == "production":
        return "https://api.safaricom.co.ke"
    return "https://sandbox.safaricom.co.ke"


def get_access_token():
    if not settings.MPESA_CONSUMER_KEY or not settings.MPESA_CONSUMER_SECRET:
        raise DarajaError("M-Pesa API credentials are not configured.")

    url = f"{get_daraja_base_url()}/oauth/v1/generate?grant_type=client_credentials"

    try:
        response = requests.get(
            url,
            auth=(settings.MPESA_CONSUMER_KEY, settings.MPESA_CONSUMER_SECRET),
            timeout=30
        )
        response.raise_for_status()
        token = response.json().get("access_token")
    except (requests.RequestException, ValueError) as error:
        logger.exception("M-Pesa authentication request failed.")
        raise DarajaError("Unable to authenticate with M-Pesa.") from error

    if not token:
        logger.error("M-Pesa authentication response did not contain an access token.")
        raise DarajaError("M-Pesa did not return an access token.")

    return token


def generate_stk_password(timestamp):
    password_source = f"{settings.MPESA_SHORTCODE}{settings.MPESA_PASSKEY}{timestamp}"
    return base64.b64encode(password_source.encode("utf-8")).decode("utf-8")


def initiate_stk_push(payment):
    if not all([
        settings.MPESA_SHORTCODE,
        settings.MPESA_PASSKEY,
        settings.MPESA_CALLBACK_URL,
    ]):
        raise DarajaError(
            "M-Pesa shortcode, passkey, and public callback URL must be configured."
        )

    if not settings.MPESA_CALLBACK_URL.startswith("https://"):
        raise DarajaError("The M-Pesa callback URL must use HTTPS.")

    try:
        phone_number = normalize_phone_number(payment.phone_number)
    except ValueError as error:
        raise DarajaError(str(error)) from error

    amount = Decimal(payment.amount)
    if amount != amount.to_integral_value():
        raise DarajaError("M-Pesa STK Push requires an amount in whole Kenyan shillings.")

    timestamp = timezone.now().strftime("%Y%m%d%H%M%S")
    password = generate_stk_password(timestamp)

    payload = {
        "BusinessShortCode": settings.MPESA_SHORTCODE,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(amount),
        "PartyA": phone_number,
        "PartyB": settings.MPESA_SHORTCODE,
        "PhoneNumber": phone_number,
        "CallBackURL": settings.MPESA_CALLBACK_URL,
        "AccountReference": settings.MPESA_ACCOUNT_REFERENCE[:12],
        "TransactionDesc": settings.MPESA_TRANSACTION_DESC[:13],
    }

    url = f"{get_daraja_base_url()}/mpesa/stkpush/v1/processrequest"

    try:
        response = requests.post(
            url,
            json=payload,
            headers={"Authorization": f"Bearer {get_access_token()}"},
            timeout=30
        )
    except requests.RequestException as error:
        logger.exception("M-Pesa STK Push connection failed. Payment=%s", payment.pk)
        raise DarajaError("Unable to submit the M-Pesa payment request.") from error

    try:
        result = response.json()
    except ValueError as error:
        logger.error(
            "M-Pesa STK Push returned invalid JSON. Payment=%s HTTP=%s",
            payment.pk,
            response.status_code
        )
        raise DarajaError("M-Pesa returned an unreadable payment response.") from error

    if not response.ok:
        error_code = result.get("errorCode") if isinstance(result, dict) else None
        error_message = result.get("errorMessage") if isinstance(result, dict) else None
        logger.error(
            "M-Pesa STK Push rejected. Payment=%s HTTP=%s ErrorCode=%s ErrorMessage=%s",
            payment.pk,
            response.status_code,
            error_code,
            error_message
        )
        raise DarajaError(
            error_message or "Safaricom rejected the M-Pesa payment request."
        )

    if not isinstance(result, dict):
        logger.error("M-Pesa STK Push returned an unexpected response. Payment=%s", payment.pk)
        raise DarajaError("M-Pesa returned an invalid payment response.")

    response_code = result.get("ResponseCode")
    response_description = result.get("ResponseDescription")

    logger.info(
        "M-Pesa STK Push response received. Payment=%s HTTP=%s ResponseCode=%s "
        "ResponseDescription=%s MerchantRequestIDPresent=%s CheckoutRequestIDPresent=%s",
        payment.pk,
        response.status_code,
        response_code,
        response_description,
        bool(result.get("MerchantRequestID")),
        bool(result.get("CheckoutRequestID"))
    )

    if str(response_code) != "0":
        message = response_description or result.get("errorMessage")
        logger.warning(
            "M-Pesa STK Push was not accepted. Payment=%s ResponseCode=%s Description=%s",
            payment.pk,
            response_code,
            message
        )
        raise DarajaError(message or "M-Pesa rejected the payment request.")

    checkout_request_id = result.get("CheckoutRequestID")
    if not checkout_request_id:
        logger.error("M-Pesa accepted STK Push without CheckoutRequestID. Payment=%s", payment.pk)
        raise DarajaError("M-Pesa did not return a checkout request identifier.")

    payment.phone_number = phone_number
    payment.merchant_request_id = result.get("MerchantRequestID", "")[:100]
    payment.checkout_request_id = checkout_request_id
    payment.save(update_fields=[
        "phone_number",
        "merchant_request_id",
        "checkout_request_id",
        "updated_at"
    ])

    logger.info(
        "M-Pesa STK Push identifiers saved. Payment=%s MerchantRequestIDPresent=%s "
        "CheckoutRequestIDPresent=True",
        payment.pk,
        bool(payment.merchant_request_id)
    )

    return result


def query_stk_push(payment):
    if not settings.MPESA_SHORTCODE or not settings.MPESA_PASSKEY:
        raise DarajaError("M-Pesa shortcode and passkey must be configured.")

    if not payment.checkout_request_id:
        raise DarajaError("This payment does not have a Daraja Checkout Request ID.")

    timestamp = timezone.now().strftime("%Y%m%d%H%M%S")
    password = generate_stk_password(timestamp)

    payload = {
        "BusinessShortCode": settings.MPESA_SHORTCODE,
        "Password": password,
        "Timestamp": timestamp,
        "CheckoutRequestID": payment.checkout_request_id,
    }

    url = f"{get_daraja_base_url()}/mpesa/stkpushquery/v1/query"

    try:
        response = requests.post(
            url,
            json=payload,
            headers={"Authorization": f"Bearer {get_access_token()}"},
            timeout=30
        )
    except requests.RequestException as error:
        logger.exception("STK Query connection failed for payment %s.", payment.pk)
        raise DarajaError(
            "Unable to connect to Safaricom to query this transaction."
        ) from error

    try:
        result = response.json()
    except ValueError as error:
        logger.error(
            "STK Query returned invalid JSON. Payment=%s HTTP=%s",
            payment.pk,
            response.status_code
        )
        raise DarajaError(
            "Safaricom returned an unreadable response for this transaction query."
        ) from error

    if not response.ok:
        error_code = result.get("errorCode") if isinstance(result, dict) else None
        error_message = result.get("errorMessage") if isinstance(result, dict) else None
        logger.error(
            "STK Query rejected by Safaricom. Payment=%s HTTP=%s ErrorCode=%s ErrorMessage=%s",
            payment.pk,
            response.status_code,
            error_code,
            error_message
        )
        raise DarajaError(
            "Safaricom rejected the transaction query. Check the Django terminal for the provider error."
        )

    if not isinstance(result, dict):
        logger.error("STK Query returned an unexpected response type. Payment=%s", payment.pk)
        raise DarajaError("M-Pesa returned an invalid transaction query response.")

    if str(result.get("ResponseCode")) != "0":
        message = result.get("errorMessage") or result.get("ResponseDescription")
        logger.error(
            "STK Query was not accepted. Payment=%s ResponseCode=%s Description=%s",
            payment.pk,
            result.get("ResponseCode"),
            message
        )
        raise DarajaError(message or "M-Pesa could not accept the transaction query.")

    logger.info(
        "STK Query request accepted. Payment=%s CheckoutRequestID=%s",
        payment.pk,
        payment.checkout_request_id
    )

    return result


def parse_mpesa_transaction_date(value):
    if not value:
        return None

    try:
        parsed = datetime.strptime(str(value), "%Y%m%d%H%M%S")
    except (TypeError, ValueError):
        return None

    return timezone.make_aware(parsed, timezone.get_current_timezone())
