import time

import pytest

from app.services.telegram_auth import TelegramAuthError, validate_init_data
from tests.conftest import TOKEN, make_init_data


def test_valid():
    assert validate_init_data(make_init_data(42))["id"] == 42


@pytest.mark.parametrize("data", [
    "", "user=%7B%22id%22%3A1%7D", "hash=abc",
    make_init_data(token="999:other-token"),
    make_init_data(auth_date=int(time.time()) - 90_000),
    make_init_data(auth_date=int(time.time()) + 3600),
    make_init_data(1).replace("%22id%22%3A+1", "%22id%22%3A+2"),
    make_init_data() + "&query_id=BBB",
])
def test_rejected(data):
    with pytest.raises(TelegramAuthError):
        validate_init_data(data, TOKEN)
