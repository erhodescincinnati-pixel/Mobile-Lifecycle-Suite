"""OS permission paths.

Most mobile suites set ``autoGrantPermissions: true`` and move on. That flag is
convenient and it deletes the denial path from coverage entirely — the path a
large share of real users take, and the one where apps crash, hang on a spinner,
or show an empty screen with no explanation.

The driver factory in this project deliberately leaves the flag off.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.permissions


# Permission dialogs are rendered by the OS, not the app, so they need
# OS-specific selectors. This is the one place where a platform conditional is
# unavoidable — kept here and named, rather than smuggled into a screen object.
ANDROID_ALLOW = (
    "id",
    "com.android.permissioncontroller:id/permission_allow_button",
)
ANDROID_DENY = (
    "id",
    "com.android.permissioncontroller:id/permission_deny_button",
)
IOS_ALLOW = ("accessibility id", "Allow")
IOS_DENY = ("accessibility id", "Don't Allow")


def _respond_to_system_dialog(driver, platform: str, *, allow: bool) -> None:
    if platform == "android":
        by, value = ANDROID_ALLOW if allow else ANDROID_DENY
    else:
        by, value = IOS_ALLOW if allow else IOS_DENY
    driver.find_element(by, value).click()


def test_app_is_usable_after_permission_denied(login_screen, credentials, driver, platform):
    """Denying notifications must degrade the app, not break it.

    The assertion is deliberately about the app still working — not about the
    feature working. A user who says no should get a reduced experience and a
    clear explanation, never a dead screen.
    """
    from mobile_qa import locators as L

    home = login_screen.sign_in(**credentials)
    assert home.is_displayed()

    home.tap(L.ENABLE_NOTIFICATIONS)
    _respond_to_system_dialog(driver, platform, allow=False)

    assert home.is_displayed(), "app did not recover after the permission was denied"
    assert home.is_visible(L.NOTIFICATIONS_DENIED_HINT, timeout=10), (
        "no explanation shown after notifications were denied — the user is left "
        "with a feature that silently does nothing"
    )


def test_permission_granted_enables_the_feature(login_screen, credentials, driver, platform):
    from mobile_qa import locators as L

    home = login_screen.sign_in(**credentials)
    home.tap(L.ENABLE_NOTIFICATIONS)
    _respond_to_system_dialog(driver, platform, allow=True)

    assert home.is_displayed()
    assert not home.is_visible(L.NOTIFICATIONS_DENIED_HINT, timeout=3), (
        "denied-permission hint still shown after the permission was granted"
    )


@pytest.mark.xfail(
    reason="Known: denying twice on Android 13+ triggers the OS auto-deny path and the "
           "app shows a spinner indefinitely. Tracked as MOB-204.",
    strict=False,
)
def test_repeated_denial_does_not_hang(login_screen, credentials, driver, platform):
    """A known defect, kept running and visible rather than deleted."""
    from mobile_qa import locators as L

    home = login_screen.sign_in(**credentials)

    for _ in range(2):
        home.tap(L.ENABLE_NOTIFICATIONS)
        _respond_to_system_dialog(driver, platform, allow=False)

    assert home.is_visible(L.NOTIFICATIONS_DENIED_HINT, timeout=10)
