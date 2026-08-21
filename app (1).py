"""Concrete screens.

Note what's absent below: no ``if self.platform ==`` anywhere. Every platform
difference was resolved in ``locators.py`` and ``base.py``, so these read as
plain descriptions of what a user does.
"""

from __future__ import annotations

from mobile_qa import locators as L
from mobile_qa.screens.base import BaseScreen


class LoginScreen(BaseScreen):
    def is_displayed(self) -> bool:
        return self.is_visible(L.SIGN_IN_BUTTON, timeout=10)

    def sign_in(self, username: str, password: str) -> HomeScreen:
        self.type_into(L.USERNAME_FIELD, username)
        self.type_into(L.PASSWORD_FIELD, password)
        self.tap(L.SIGN_IN_BUTTON)
        return HomeScreen(self.driver, self.platform)

    def attempt_sign_in(self, username: str, password: str) -> None:
        """Sign in without asserting success — for the failure paths."""
        self.type_into(L.USERNAME_FIELD, username)
        self.type_into(L.PASSWORD_FIELD, password)
        self.tap(L.SIGN_IN_BUTTON)

    def error_message(self) -> str:
        return self.text_of(L.LOGIN_ERROR)

    def has_error(self) -> bool:
        return self.is_visible(L.LOGIN_ERROR, timeout=5)

    def username_value(self) -> str:
        # get_attribute("value") is still the way on mobile — the Selenium 4
        # getDomProperty split applies to the web drivers, not to XCUITest or
        # UiAutomator2, which expose native attributes instead of DOM ones.
        return self.find(L.USERNAME_FIELD).get_attribute("value") or ""


class HomeScreen(BaseScreen):
    def is_displayed(self) -> bool:
        return self.is_visible(L.HOME_GREETING, timeout=20)

    def greeting(self) -> str:
        return self.text_of(L.HOME_GREETING)

    def balance(self) -> str:
        return self.text_of(L.ACCOUNT_BALANCE)

    def transactions_visible(self) -> bool:
        return self.is_visible(L.TRANSACTION_LIST, timeout=10)

    def offline_banner_visible(self) -> bool:
        return self.is_visible(L.OFFLINE_BANNER, timeout=10)

    def refresh(self) -> None:
        self.pull_to_refresh(L.REFRESH_CONTROL)
