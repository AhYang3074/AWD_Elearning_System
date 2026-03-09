from rest_framework.exceptions import ValidationError


ALLOWED_EMAIL_DOMAINS = ('@gmail.com', '@hotmail.com', '@live.com.my')


def validate_email_domain(value):
    if not value or not str(value).strip():
        return
    email = str(value).strip().lower()
    if not any(email.endswith(d.lower()) for d in ALLOWED_EMAIL_DOMAINS):
        raise ValidationError(
            'Email must use @gmail.com, @hotmail.com, or @live.com.my'
        )


def validate_password_length(value):
    if not value:
        return
    if len(str(value)) < 8:
        raise ValidationError('Password must be at least 8 characters.')
