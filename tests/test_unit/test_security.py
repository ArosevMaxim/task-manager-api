from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_password_is_not_plain():
    password = "supersecret123"
    hashed = hash_password(password)

    assert hashed != password
    assert hashed.startswith("$2b$")


def test_hash_password_is_salted():
    first = hash_password("supersecret123")
    second = hash_password("supersecret123")

    assert first != second


def test_verify_password_correct():
    hashed = hash_password("supersecret123")

    assert verify_password("supersecret123", hashed) is True


def test_verify_password_wrong():
    hashed = hash_password("supersecret123")

    assert verify_password("wrongpassword", hashed) is False


def test_token_roundtrip():
    token = create_access_token(42)

    assert decode_access_token(token) == 42


def test_token_with_broken_signature():
    token = create_access_token(42)

    assert decode_access_token(token + "tampered") is None


def test_token_with_garbage():
    assert decode_access_token("not-a-token") is None
