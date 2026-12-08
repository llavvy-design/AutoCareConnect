import base64
from datetime import datetime
from decimal import Decimal

import requests
from django.conf import settings
from django.utils import timezone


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
        raise DarajaError("Unable to authenticate with M-Pesa.") from error

    if not token:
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
        response.raise_for_status()
        result = response.json()
    except (requests.RequestException, ValueError) as error:
        raise DarajaError("Unable to submit the M-Pesa payment request.") from error

    if str(result.get("ResponseCode")) != "0":
        message = result.get("ResponseDescription") or result.get("errorMessage")
        raise DarajaError(message or "M-Pesa rejected the payment request.")

    checkout_request_id = result.get("CheckoutRequestID")
    if not checkout_request_id:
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
        response.raise_for_status()
        result = response.json()
    except (requests.RequestException, ValueError) as error:
        raise DarajaError("Unable to query the M-Pesa transaction.") from error

    if not isinstance(result, dict):
        raise DarajaError("M-Pesa returned an invalid transaction query response.")

    if str(result.get("ResponseCode")) != "0":
        message = result.get("errorMessage") or result.get("ResponseDescription")
        raise DarajaError(message or "M-Pesa could not accept the transaction query.")

    return result


def parse_mpesa_transaction_date(value):
    if not value:
        return None

    try:
        parsed = datetime.strptime(str(value), "%Y%m%d%H%M%S")
    except (TypeError, ValueError):
        return None

    return timezone.make_aware(parsed, timezone.get_current_timezone())
