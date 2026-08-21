appium-mobile-suite

One test suite, both platforms, focused on the paths that only exist on mobile.

A web page has one lifecycle: load, interact, navigate away. A mobile app gets suspended, resumed, rotated, memory-killed, network-dropped, and interrupted by the operating system — frequently mid-transaction. Users hit those paths every day. Most suites don't cover them, which is where the bugs are.

What it covers

Sign-in flow (test_login.py) — ordinary happy and unhappy paths. Proves the plumbing works on both platforms. The invalid-credential tests assert an error is shown, not just that login failed: an app that silently does nothing when you tap the button would pass the weaker check.

Lifecycle and interruptions (test_interruptions.py) — the module with no web equivalent:

Backgrounding at two durations, because a short suspend usually resumes the same process while a longer one lets the OS reclaim memory and destroy the activity. An app that survives one may lose everything on the other.
Half-entered input surviving a background. The classic defect: type a username, take a notification, come back, field is empty.
Rotation, which destroys and recreates the view on Android and is the cheapest way to find state stored in the view instead of the view model.
Network loss and recovery, asserting the user is told rather than left looking at stale data.

Permission paths (test_permissions.py) — most suites set autoGrantPermissions: true and lose the denial path entirely. This one leaves the flag off and tests that denying a permission degrades the app rather than breaking it.

Cross-platform without conditionals

Every platform difference is resolved in two places — locators.py and screens/base.py. Screen objects and tests contain no if platform == at all, which is the whole payoff.

Locators prefer accessibility IDs, the only strategy that maps cleanly to both platforms (content-desc on Android, accessibilityIdentifier on iOS). Asking developers to add them is the highest-leverage request a mobile tester can make, and it improves screen-reader support at the same time. One locator in the file is deliberately left as a platform-specific fallback so the debt stays visible.

Running it

Needs an Appium 2 server, the platform driver, and a device or emulator.

bash
npm install -g appium
appium driver install uiautomator2        # and/or: appium driver install xcuitest
appium

pip install -e ".[dev]"

export ANDROID_DEVICE_NAME="Pixel_7_API_34"
export ANDROID_PLATFORM_VERSION="14"
export ANDROID_APP_PATH="/path/to/app.apk"

pytest --platform android
pytest --platform ios
pytest -m smoke                  # core flows only
pytest -m "lifecycle and not android_only"

Failures automatically write a screenshot and the full page source to artifacts/. That matters more here than on web: you cannot reproduce a device farm failure by opening a URL, because there is no URL. Without an artifact captured at the moment it broke, a CI-only failure is close to undebuggable.

If you last used Appium 1.x
Drivers install separately. The Appium 2 server is a shell; platform drivers are added with appium driver install.
Capabilities are typed and namespaced. UiAutomator2Options and XCUITestOptions replace loose dicts, and non-standard capabilities take an appium: prefix.
MobileBy is gone — use AppiumBy.
TouchAction and MultiAction were removed. Use W3C Actions, or the mobile: execute-script gestures, which are implemented by the platform driver and behave like real gestures rather than approximating them with coordinates.
The default server path is /, not /wd/hub.
Design notes

Function-scoped driver. The opposite of a web suite's shared browser, and deliberate: a mobile app carries installed state, caches, keychain entries, and granted permissions. Sharing a session means test 3 inherits what tests 1 and 2 left behind, and the failure appears somewhere unrelated. Reinstalling per test is slower and buys real isolation.

Short timeouts for negative assertions. Checking that something is absent with a 15-second timeout costs 15 seconds on every passing run.

android_only skips rather than passes. iOS has no equivalent network-toggle command. A test that silently no-ops on half your platforms is worse than no test, because it reports green.

Known limitations
Locators target a fictional app; they'll need repointing at a real one.
No device farm integration. That's the natural next addition, and it's where a real team would run this.
Device tests are disabled in CI (if: false) rather than pretending an emulator matrix runs on every commit. Hosted-runner emulators are slow and flaky enough that most teams schedule these against a cloud farm instead.
