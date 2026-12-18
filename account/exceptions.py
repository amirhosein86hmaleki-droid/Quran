
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import APIException

def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is None:
        return None

    error_code = "API_ERROR"
    message = "درخواست با خطا مواجه شد."

    if response.status_code == 400:
        error_code = "VALIDATION_ERROR"
        message = "اطلاعات ارسالی معتبر نیست."

    elif response.status_code == 401:
        error_code = "AUTHENTICATION_REQUIRED"
        message = "احراز هویت انجام نشده است."

    elif response.status_code == 403:
        error_code = "PERMISSION_DENIED"
        message = "شما اجازه دسترسی ندارید."

    elif response.status_code == 404:
        error_code = "NOT_FOUND"
        message = "منبع موردنظر پیدا نشد."

    elif response.status_code == 405:
        error_code = "METHOD_NOT_ALLOWED"
        message = "این متد مجاز نیست."

    elif response.status_code == 429:
        error_code = "RATE_LIMIT_EXCEEDED"
        message = "تعداد درخواست‌ها بیش از حد مجاز است."

    return Response(
        {
            "success": False,
            "status_code": response.status_code,
            "error": {
                "code": error_code,
                "message": message,
                "details": response.data,
            }
        },
        status=response.status_code
    )





class InvalidOTPException(APIException):
    status_code = 400
    default_detail = "کد وارد شده نامعتبر یا منقضی شده است."
    default_code = "INVALID_OTP"


class OTPMaxAttemptsException(APIException):
    status_code = 429
    default_detail = "تعداد تلاش‌های شما بیش از حد مجاز است."
    default_code = "OTP_MAX_ATTEMPTS"


class OTPExpiredException(APIException):
    status_code = 400
    default_detail = "کد تأیید منقضی شده است."
    default_code = "OTP_EXPIRED"
