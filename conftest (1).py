"""Fixtures for the mobile suite.

The driver is function-scoped, which is the opposite of the web suite's
session-scoped browser — and the difference is worth understanding.

A mobile app carries state a browser doesn't: it's installed, it has cached
data, keychain entries, granted permissions, and a stack of activities. Sharing
one session across tests means test 3 inherits whatever tests 1 and 2 left
behind, and the failure surfaces somewhere unrelated. Reinstalling per test is
slower and buys real isolation.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from appium.webdriver.webdriver import WebDriver

from mobile_qa.drivers import DeviceConfig, build_driver
from mobile_qa.screens.app import LoginScreen

ARTIFACTS = Path(os.environ.get("ARTIFACT_DIR", "artifacts"))


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--platform",
        action="store",
        default=os.environ.get("PLATFORM", "android"),
        choices=("android", "ios"),
        help="Which platform to run against.",
    )


@pytest.fixture(scope="session")
def platform(request: pytest.FixtureRequest) -> str:
    return request.config.getoption("--platform")


@pytest.fixture(scope="session")
def device_config(platform: str) -> DeviceConfig:
    return DeviceConfig.from_env(platform)


@pytest.fixture
def driver(device_config: DeviceConfig) -> Iterator[WebDriver]:
    session = build_driver(device_config)
    yield session
    session.quit()


@pytest.fixture
def login_screen(driver: WebDriver, platform: str) -> LoginScreen:
    return LoginScreen(driver, platform)


@pytest.fixture
def credentials() -> dict[str, str]:
    return {
        "username": os.environ.get("TEST_USERNAME", "demo.user"),
        "password": os.environ.get("TEST_PASSWORD", "demo-password"),
    }


# --- failure artifacts -----------------------------------------------------

@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    """Expose each phase's result to fixtures as ``item.rep_<phase>``.

    Standard pytest recipe, and the mechanism behind the screenshot fixture
    below.
    """
    outcome = yield
    setattr(item, f"rep_{call.when}", outcome.get_result())


@pytest.fixture(autouse=True)
def capture_on_failure(request: pytest.FixtureRequest, driver: WebDriver, platform: str):
    """Screenshot and page source on failure, automatically.

    This matters far more on mobile than on web. You cannot reproduce a device
    farm failure by opening the URL yourself — there is no URL. Without an
    artifact captured at the moment of failure, a CI-only failure is close to
    undebuggable, and "it passes locally" becomes the end of the conversation
    instead of the start of one.
    """
    yield

    report = getattr(request.node, "rep_call", None)
    if report is None or not report.failed:
        return

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    stem = f"{request.node.name}-{platform}"

    try:
        driver.get_screenshot_as_file(str(ARTIFACTS / f"{stem}.png"))
        (ARTIFACTS / f"{stem}.xml").write_text(driver.page_source, encoding="utf-8")
    except Exception as exc:  # noqa: BLE001
        # A capture failure must never mask the real failure it was documenting.
        print(f"could not capture artifacts for {stem}: {exc}")
