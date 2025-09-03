import random
from .models import MobileOTP
from django.utils import timezone
from datetime import timedelta

OTP_LENGTH = 6
OTP_EXPIRY_MINUTES = 5

def generate_otp_code(length=OTP_LENGTH):
    range_start = 10**(length-1)
    range_end = (10**length)-1
    return str(random.randint(range_start, range_end))

def create_and_send_otp(mobile, send_sms_func=None):
    """
    Create an OTP record and send it using send_sms_func(mobile, message).
    If send_sms_func is None, just return the code (use only in dev).
    """
    # code = generate_otp_code()
    code = "123456"  # For testing, use a fixed code
    expires_at = timezone.now() + timedelta(minutes=OTP_EXPIRY_MINUTES)
    otp = MobileOTP.objects.create(mobile=mobile, code=code, expires_at=expires_at)

    message = f"Your verification code is {code}. It expires in {OTP_EXPIRY_MINUTES} minutes."
    if send_sms_func:
        send_sms_func(mobile, message)
        return None  # don't return code in production
    return code  # for development / testing only