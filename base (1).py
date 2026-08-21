"""Base screen object.

Every platform conditional in the suite lives here or in ``locators.py``. Screen
subclasses and tests stay platform-agnostic — that's the whole payoff of the
locator abstraction.
"""

from __future__ import annotations

from appium.webdriver.webdriver import WebDriver
from appium.webdriver.webelement import WebElement
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from mobile_qa.locators import Locator

DEFAULT_TIMEOUT = 15


class BaseScreen:
    def __init__(self, driver: WebDriver, platform: str, timeout: int = DEFAULT_TIMEOUT):
        self.driver = driver
        self.platform = platform
        self.wait = WebDriverWait(driver, timeout)

    # --- element access ----------------------------------------------------

    def find(self, locator: Locator, timeout: int | None = None) -> WebElement:
        by, value = locator.for_platform(self.platform)
        wait = WebDriverWait(self.driver, timeout) if timeout else self.wait
        try:
            return wait.until(EC.presence_of_element_located((by, value)))
        except TimeoutException as exc:
            # Name the element, not the selector. "sign in button not found on
            # ios" beats a raw XPath in a CI log every time.
            raise TimeoutException(
                f"{locator.name!r} not found on {self.platform} after {timeout or DEFAULT_TIMEOUT}s"
            ) from exc

    def is_visible(self, locator: Locator, timeout: int = 3) -> bool:
        """Deliberately short default timeout.

        Checking that something is *absent* with a 15-second timeout costs 15
        seconds on every happy-path run. Negative assertions want a short wait;
        positive ones want a generous one.
        """
        by, value = locator.for_platform(self.platform)
        try:
            WebDriverWait(self.driver, timeout).until(EC.visibility_of_element_located((by, value)))
            return True
        except (TimeoutException, NoSuchElementException):
            return False

    def text_of(self, locator: Locator) -> str:
        return self.find(locator).text.strip()

    def tap(self, locator: Locator) -> None:
        by, value = locator.for_platform(self.platform)
        self.wait.until(EC.element_to_be_clickable((by, value))).click()

    def type_into(self, locator: Locator, text: str) -> None:
        field = self.find(locator)
        field.clear()
        field.send_keys(text)

    # --- gestures ----------------------------------------------------------

    def scroll_down(self, percent: float = 0.6) -> None:
        """Scroll using the driver's native gesture command.

        ``TouchAction`` and ``MultiAction`` were removed in Appium 2. The
        replacements are W3C Actions or, better for common gestures, the
        ``mobile:`` execute-script commands — they're implemented by the
        platform driver, so they behave the way a real scroll behaves instead of
        approximating one with coordinates.
        """
        command = "mobile: scrollGesture" if self.platform == "android" else "mobile: scroll"
        size = self.driver.get_window_size()

        if self.platform == "android":
            self.driver.execute_script(
                command,
                {
                    "left": 0, "top": 0,
                    "width": size["width"], "height": size["height"],
                    "direction": "down",
                    "percent": percent,
                },
            )
        else:
            self.driver.execute_script(command, {"direction": "down"})

    def pull_to_refresh(self, locator: Locator) -> None:
        element = self.find(locator)
        if self.platform == "android":
            self.driver.execute_script(
                "mobile: swipeGesture",
                {"elementId": element.id, "direction": "down", "percent": 0.8},
            )
        else:
            self.driver.execute_script(
                "mobile: swipe", {"elementId": element.id, "direction": "down"}
            )

    # --- app lifecycle -----------------------------------------------------

    def send_to_background(self, seconds: int) -> None:
        """Background the app and bring it back.

        This has no desktop equivalent, and it's where mobile apps break. The OS
        may reclaim memory and destroy the activity; on return the app either
        restores its state or silently loses it.
        """
        self.driver.background_app(seconds)

    def rotate(self, orientation: str) -> None:
        self.driver.orientation = orientation.upper()
