"""Cross-platform locators.

The central problem in a shared iOS/Android suite: the same button is a
different element on each platform. There are three ways to handle it, and the
choice says a lot about how much maintenance the suite will need:

1. Two separate suites. Honest, and twice the work forever.
2. ``if platform == "ios"`` scattered through the tests. Cheap today, unreadable
   in six months.
3. One locator object per element that knows both platforms, resolved at the
   boundary. The tests then never mention a platform at all.

This module is option 3.

A note on accessibility IDs: they're the only locator strategy that maps cleanly
to both platforms — ``content-desc`` on Android, ``accessibilityIdentifier`` on
iOS. Asking developers to add them is the highest-leverage request a mobile
tester can make, and it improves the app's screen-reader support at the same
time. Everything else here is a fallback.
"""

from __future__ import annotations

from dataclasses import dataclass

from appium.webdriver.common.appiumby import AppiumBy  # replaces the removed MobileBy


@dataclass(frozen=True)
class Locator:
    """One element, addressed on either platform."""

    name: str
    android: tuple[str, str]
    ios: tuple[str, str]

    def for_platform(self, platform: str) -> tuple[str, str]:
        match platform.lower():
            case "android":
                return self.android
            case "ios":
                return self.ios
            case other:
                raise ValueError(f"unknown platform: {other}")


def shared(name: str, accessibility_id: str) -> Locator:
    """An element exposing the same accessibility id on both platforms.

    Aim for every locator in the suite to be built this way. When one isn't,
    that's a gap in the app's accessibility, not just a testing inconvenience.
    """
    return Locator(
        name=name,
        android=(AppiumBy.ACCESSIBILITY_ID, accessibility_id),
        ios=(AppiumBy.ACCESSIBILITY_ID, accessibility_id),
    )


# --- Login screen ----------------------------------------------------------

USERNAME_FIELD = shared("username field", "login-username")
PASSWORD_FIELD = shared("password field", "login-password")
SIGN_IN_BUTTON = shared("sign in button", "login-submit")

# A deliberate example of the fallback case: this error banner predates the
# accessibility work and hasn't been retrofitted yet. Left visible rather than
# hidden, so the debt is legible.
LOGIN_ERROR = Locator(
    name="login error banner",
    android=(AppiumBy.ID, "com.example.app:id/login_error"),
    ios=(AppiumBy.IOS_CLASS_CHAIN, '**/XCUIElementTypeStaticText[`name CONTAINS "error"`]'),
)

BIOMETRIC_PROMPT = shared("biometric prompt", "login-biometric")

# --- Home screen -----------------------------------------------------------

HOME_GREETING = shared("home greeting", "home-greeting")
ACCOUNT_BALANCE = shared("account balance", "home-balance")
TRANSACTION_LIST = shared("transaction list", "home-transactions")
OFFLINE_BANNER = shared("offline banner", "home-offline-banner")
REFRESH_CONTROL = shared("refresh control", "home-refresh")

# --- Permissions -----------------------------------------------------------

ENABLE_NOTIFICATIONS = shared("enable notifications button", "settings-enable-notifications")
NOTIFICATIONS_DENIED_HINT = shared("notifications denied hint", "settings-notifications-denied")
