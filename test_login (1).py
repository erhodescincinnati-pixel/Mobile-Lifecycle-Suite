"""Core sign-in flow.

Deliberately ordinary — the interesting work is in test_interruptions.py. This
module exists to prove the plumbing works on both platforms before anything more
elaborate is layered on top.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.smoke


def test_valid_credentials_reach_the_home_screen(login_screen, credentials):
    assert login_screen.is_displayed(), "app did not start on the login screen"

    home = login_screen.sign_in(**credentials)

    assert home.is_displayed()
    assert home.greeting(), "home screen rendered without a greeting"


@pytest.mark.parametrize(
    ("username", "password", "case"),
    [
        pytest.param("demo.user", "wrong-password", "wrong password", id="wrong-password"),
        pytest.param("no.such.user", "demo-password", "unknown user", id="unknown-user"),
        pytest.param("", "", "empty fields", id="empty-fields"),
        pytest.param("demo.user", " ", "whitespace password", id="whitespace-password"),
    ],
)
def test_invalid_credentials_are_rejected_with_a_message(login_screen, username, password, case):
    """Rejection is not enough — the user needs to be told.

    Asserting only that login failed would pass for an app that silently does
    nothing when you tap the button, which is a real and common defect.
    """
    login_screen.attempt_sign_in(username, password)

    assert login_screen.has_error(), f"no error shown for {case}"
    assert login_screen.error_message().strip(), f"error banner shown but empty for {case}"
