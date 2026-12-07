from app.core.logging import redact_secrets


def test_redact_secrets_recursively():
    payload = {
        "access_key": "abc",
        "nested": {
            "COUPANG_SECRET_KEY": "secret",
            "safe": "visible",
        },
    }

    assert redact_secrets(payload) == {
        "access_key": "***REDACTED***",
        "nested": {
            "COUPANG_SECRET_KEY": "***REDACTED***",
            "safe": "visible",
        },
    }

