"""Interruption and lifecycle tests.

This is the module that has no web equivalent, and the reason mobile testing is
a separate discipline rather than Selenium with different locators.

A web page has one lifecycle: load, interact, navigate away. A mobile app is
suspended, resumed, rotated, memory-killed, network-dropped, and interrupted by
the OS — often mid-transaction. Users hit these paths constantly. Suites rarely
cover them, which is exactly why the bugs live here.

If an interviewer asks what's different about testing mobile, this file is the
answer.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.lifecycle


@pytest.mark.parametrize(
    "background_seconds",
    [
        pytest.param(5, id="brief-interruption"),
        pytest.param(30, id="long-enough-for-reclaim"),
    ],
)
def test_session_survives_backgrounding(login_screen, credentials, background_seconds):
    """The user takes a phone call mid-session and comes back.

    Two durations because they exercise different code paths: a short background
    usually resumes the same process, while a longer one gives the OS a chance
    to reclaim memory and destroy the activity. An app that restores correctly
    from one may lose everything on the other.
    """
    home = login_screen.sign_in(**credentials)
    assert home.is_displayed()

    balance_before = home.balance()

    home.send_to_background(background_seconds)

    assert home.is_displayed(), (
        f"app did not return to the home screen after {background_seconds}s in background"
    )
    assert home.balance() == balance_before, "balance changed across a background/resume cycle"


def test_partial_input_survives_backgrounding(login_screen, driver, platform):
    """Half-entered data should still be there on resume.

    The classic mobile defect: a user types their username, gets a notification,
    comes back, and the field is empty. Nothing crashed and nothing errored —
    the app just quietly discarded their work.
    """
    from mobile_qa import locators as L

    login_screen.type_into(L.USERNAME_FIELD, "partial.entry")
    login_screen.send_to_background(10)

    assert login_screen.is_displayed(), "app did not return to the login screen"
    assert login_screen.username_value() == "partial.entry", (
        "username field was cleared while the app was backgrounded"
    )


@pytest.mark.parametrize(
    "orientation",
    [
        pytest.param("LANDSCAPE", id="to-landscape"),
        pytest.param("PORTRAIT", id="back-to-portrait"),
    ],
)
def test_state_survives_rotation(login_screen, credentials, orientation):
    """Rotation destroys and recreates the view on Android.

    It is the cheapest way to find state that was stored in the view instead of
    in a view model, and it takes one line to test.
    """
    home = login_screen.sign_in(**credentials)
    assert home.is_displayed()

    greeting_before = home.greeting()
    home.rotate(orientation)

    try:
        assert home.is_displayed(), f"home screen lost after rotating {orientation}"
        assert home.greeting() == greeting_before, "greeting changed across rotation"
    finally:
        # Always restore orientation. A test that leaves the device sideways
        # fails the next test for a reason that has nothing to do with it.
        home.rotate("PORTRAIT")


@pytest.mark.android_only
def test_offline_state_is_communicated(login_screen, credentials, driver, platform):
    """Losing signal should tell the user, not fail silently.

    Marked Android-only and skipped elsewhere rather than quietly passing: iOS
    simulators have no equivalent network-toggle command, and a test that can't
    run should say so. A test that silently no-ops on half your platforms is
    worse than no test, because it reports green.
    """
    if platform != "android":
        pytest.skip("network connection toggling is not available on the iOS driver")

    home = login_screen.sign_in(**credentials)
    assert home.is_displayed()

    driver.set_network_connection(0)  # airplane mode: no wifi, no data
    try:
        home.refresh()
        assert home.offline_banner_visible(), (
            "no offline indicator shown after the network was dropped"
        )
    finally:
        driver.set_network_connection(6)  # restore wifi + data

    home.refresh()
    assert home.transactions_visible(), "transactions did not reload after the network returned"
