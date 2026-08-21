"""Driver construction for Appium 2.

If you last wrote Appium against version 1.x, this is where the biggest changes
show up:

* **Drivers ship separately.** Appium 2's server is a shell; the platform
  drivers are installed alongside it
  (``appium driver install uiautomator2``). Nothing works out of the box.
* **Capabilities are typed and namespaced.** Loose dicts are gone. Non-standard
  capabilities take an ``appium:`` prefix, and the ``UiAutomator2Options`` /
  ``XCUITestOptions`` classes apply it for you.
* **The default server path changed** — ``/`` rather than ``/wd/hub``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.options.ios import XCUITestOptions

DEFAULT_SERVER = os.environ.get("APPIUM_SERVER", "http://127.0.0.1:4723")


@dataclass(frozen=True)
class DeviceConfig:
    platform: str            # "android" | "ios"
    device_name: str
    platform_version: str
    app_path: str
    server_url: str = DEFAULT_SERVER

    @classmethod
    def from_env(cls, platform: str) -> DeviceConfig:
        """Build config from environment variables.

        Device details belong in the environment, not the code. The same suite
        then runs against a local emulator, a colleague's physical device, and a
        cloud device farm without a single edit.
        """
        prefix = platform.upper()
        try:
            return cls(
                platform=platform,
                device_name=os.environ[f"{prefix}_DEVICE_NAME"],
                platform_version=os.environ[f"{prefix}_PLATFORM_VERSION"],
                app_path=os.environ[f"{prefix}_APP_PATH"],
            )
        except KeyError as missing:
            raise RuntimeError(
                f"missing environment variable {missing} — see README for the required set"
            ) from missing


def build_driver(config: DeviceConfig) -> webdriver.Remote:
    if config.platform == "android":
        options = UiAutomator2Options()
        options.device_name = config.device_name
        options.platform_version = config.platform_version
        options.app = config.app_path
        options.automation_name = "UiAutomator2"

        # Let the app's own permission dialogs appear rather than
        # auto-accepting them. Auto-granting is convenient and it silently
        # deletes the denial path from your coverage — which is the path users
        # actually take. See test_permissions.py.
        options.auto_grant_permissions = False

        # Fail fast rather than hanging a CI job on an unresponsive device.
        options.new_command_timeout = 120
        options.uiautomator2_server_launch_timeout = 60

    elif config.platform == "ios":
        options = XCUITestOptions()
        options.device_name = config.device_name
        options.platform_version = config.platform_version
        options.app = config.app_path
        options.automation_name = "XCUITest"
        options.new_command_timeout = 120
        options.wda_launch_timeout = 120

    else:
        raise ValueError(f"unsupported platform: {config.platform}")

    return webdriver.Remote(config.server_url, options=options)
