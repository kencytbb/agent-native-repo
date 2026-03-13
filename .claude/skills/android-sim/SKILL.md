---
name: android-sim
description: "Interact with the Android Emulator -- navigate via UI hierarchy, tap elements, type text, swipe, and control device settings. Use when asked to test, interact with, or verify anything in the Android Emulator."
argument-hint: "[screenshot | tap <description> | type <text> | swipe <direction> | back | home | launch <package> | describe | find <text>]"
user-invocable: true
allowed-tools:
  - Read
  - Bash(python3 *)
  - Bash(adb *)
  - Bash(emulator *)
  - Bash(which *)
  - Bash(pip3 *)
  - Bash(brew *)
  - Bash(./gradlew *)
  - Bash(gradle *)
---

# Android Emulator Control

You are controlling an Android Emulator running on macOS via `adb`. Use the **sim_helper.py** script and `adb` shell commands to interact with it.

**The user's request:** $ARGUMENTS

## Locate sim_helper.py

```bash
# Find the helper script dynamically
SH=$(find ~/.claude/skills/android-sim -name "sim_helper.py" 2>/dev/null | head -1)
[ -z "$SH" ] && SH=$(find . -path "*/skills/android-sim/sim_helper.py" 2>/dev/null | head -1)
python3 "$SH" info
```

**Cache the resolved `$SH` path for the rest of the session.**

## Core Workflow

1. **Describe** the screen: `python3 $SH describe` to get all elements with text, content-desc, and bounds
2. **Find** a specific element: `python3 $SH find "Login"` to locate it by text/content-desc
3. **Act** -- use `sim_helper.py` for tapping, typing, swiping
4. **Verify** -- take a grid screenshot or describe again for visual confirmation
5. **Report** what happened

## sim_helper.py -- Primary Interaction Tool

**All coordinates are in PIXELS** (not dp). The script auto-detects emulator screen dimensions.

```bash
python3 $SH tap 540 1200           # Tap at pixel (x, y)
python3 $SH long_press 540 1200    # Long press (default 1500ms)
python3 $SH long_press 540 1200 3000  # Long press with custom duration
python3 $SH swipe_back             # Android back button (keyevent 4)
python3 $SH swipe_up               # Scroll down (swipe content up)
python3 $SH swipe_down             # Scroll up (swipe content down)
python3 $SH swipe_left             # Swipe left (e.g. ViewPager)
python3 $SH swipe_right            # Swipe right
python3 $SH type "hello world"     # Type into focused field
python3 $SH screenshot             # Screenshot with coordinate grid overlay
python3 $SH screenshot_raw         # Screenshot without grid
python3 $SH describe               # Dump UI hierarchy
python3 $SH find "Login"           # Find element by text/content-desc
python3 $SH keyevent 66            # Send keyevent (66=ENTER)
python3 $SH info                   # Show device info and dimensions
```

### Dependencies

```bash
pip3 install Pillow
# adb comes with Android SDK Platform Tools:
brew install --cask android-platform-tools
# Or via Android Studio SDK Manager
```

## What Works

| Method | Tapping | Long Press | Typing | Swiping | UI Dump |
|--------|---------|------------|--------|---------|---------|
| **sim_helper.py** | **YES** | **YES** | **YES** | **YES** | **YES** |
| adb shell input | **YES** | via swipe-in-place | **YES** | **YES** | NO |
| uiautomator | NO | NO | NO | NO | **YES** |

- **Tapping** uses `adb shell input tap` -- works for all visible elements.
- **Long press** uses `adb shell input swipe` with same start/end coords and long duration.
- **Typing** uses `adb shell input text` -- works when a field is focused. Handles spaces as `%s`.
- **Swiping** uses `adb shell input swipe` -- reliable for scroll and gesture navigation.
- **UI hierarchy** uses `uiautomator dump` -- returns full XML tree of all elements.

## Screenshots with Coordinate Grid

```bash
# Take a grid screenshot (default: /tmp/android_screenshot.png)
python3 $SH screenshot

# Without grid overlay
python3 $SH screenshot_raw

# Custom path
python3 $SH screenshot /tmp/my_screenshot.png
```

The grid uses green lines (to distinguish from iOS red grid):
- **Every 50px** -- faint green lines
- **Every 100px** -- medium green lines with coordinate labels
- **Every 200px** -- bold green lines with coordinate labels

Use the Read tool to view the PNG.

## Finding UI Elements

### Method 1: UI Hierarchy Dump (Primary)

```bash
# Dump all elements with text/content-desc/resource-id
python3 $SH describe
```

Output:
```
TextView: 'Welcome' center=(540, 400) bounds=[100,350][980,450]
Button: 'Log In' center=(540, 1200) bounds=[200,1150][880,1250] [clickable]
EditText: 'Email' center=(540, 800) bounds=[100,760][980,840] [clickable]
```

### Method 2: Find by Text (Quick Search)

```bash
python3 $SH find "Log In"
# Output: Found: Button 'Log In' center=(540, 1200) bounds=[200,1150][880,1250]
```

### Method 3: Grid Screenshot (Visual Fallback)

When elements don't appear in the hierarchy (e.g. custom drawn views, Canvas, WebView content):

```bash
python3 $SH screenshot
# Then use Read tool to view /tmp/android_screenshot.png
# Read coordinates from the green grid overlay
```

**Strategy for finding elements:**
1. **First try `describe`** -- search by text, content-desc, or resource-id
2. **Use `find`** -- quick search for a specific string
3. **Grid screenshot** -- visual fallback for custom views
4. **Last resort** -- tap by estimated coordinates

### Understanding the UI Dump Fields

| XML Attribute | What It Is | Equivalent in Code |
|---|---|---|
| `text` | Visible text on the element | `android:text`, `setText()`, Compose `Text()` |
| `content-desc` | Accessibility description | `android:contentDescription`, Compose `contentDescription` / `semantics { }` |
| `resource-id` | View ID | `android:id`, Compose `testTag` |
| `class` | View class | `android.widget.Button`, etc. |
| `bounds` | `[x1,y1][x2,y2]` pixel bounds | Layout position |
| `clickable` | Whether element handles clicks | `android:clickable`, Compose `clickable` |

## Workflow Example

```bash
# 1. See what's on screen
python3 $SH describe
# Output: Button: 'Sign In' center=(540, 1600) ...

# 2. Tap it
python3 $SH tap 540 1600

# 3. Verify with screenshot
python3 $SH screenshot
# Then Read /tmp/android_screenshot.png
```

## Typing into Text Fields

```bash
# 1. Find the text field
python3 $SH find "Email"

# 2. Tap to focus
python3 $SH tap 540 800

# 3. Clear existing text (select all + delete)
adb -s $(adb devices | grep emulator | head -1 | cut -f1) shell input keyevent 29 68  # Ctrl+A (not always reliable)
python3 $SH keyevent 67  # DEL to clear selection

# 3b. Alternative: triple-tap to select all, then type to replace
python3 $SH tap 540 800
python3 $SH tap 540 800
python3 $SH tap 540 800
python3 $SH type "new text"

# 4. Type
python3 $SH type "user@example.com"
```

### Multi-Field Entry

```bash
# Type into first field
python3 $SH tap 540 800
python3 $SH type "user@example.com"

# Move to next field with TAB or tap
python3 $SH keyevent 61   # TAB
# OR tap next field directly:
python3 $SH tap 540 950

# Type into second field
python3 $SH type "password123"

# Submit with ENTER
python3 $SH keyevent 66
```

## App Lifecycle

```bash
# Launch an app
adb shell am start -n <package>/<activity>
# Example:
adb shell am start -n com.example.myapp/.MainActivity

# Launch by package (default activity)
adb shell monkey -p <package> -c android.intent.category.LAUNCHER 1

# Force stop
adb shell am force-stop <package>

# Clear app data
adb shell pm clear <package>

# Install APK
adb install /path/to/app.apk
adb install -r /path/to/app.apk   # reinstall keeping data

# Uninstall
adb uninstall <package>

# Deep link
adb shell am start -a android.intent.action.VIEW -d "myapp://deep-link"

# List installed packages
adb shell pm list packages | grep myapp
```

## Device Controls

```bash
# Screen on/off
adb shell input keyevent 26    # POWER (toggle screen)
adb shell input keyevent 82    # MENU (wake + unlock on some devices)

# Home / Back / Recents
adb shell input keyevent 3     # HOME
adb shell input keyevent 4     # BACK
adb shell input keyevent 187   # APP_SWITCH (recents)

# Volume
adb shell input keyevent 24    # VOLUME_UP
adb shell input keyevent 25    # VOLUME_DOWN

# Rotation
adb shell settings put system accelerometer_rotation 0     # disable auto-rotate
adb shell settings put system user_rotation 0               # portrait
adb shell settings put system user_rotation 1               # landscape

# Dark mode (API 29+)
adb shell cmd uimode night yes    # dark mode
adb shell cmd uimode night no     # light mode

# Locale
adb shell am broadcast -a com.android.intent.action.SET_LOCALE --es com.android.intent.extra.LOCALE "en_US"

# Network simulation
adb shell svc wifi enable
adb shell svc wifi disable
adb shell svc data enable
adb shell svc data disable

# Grant permissions
adb shell pm grant <package> android.permission.CAMERA
adb shell pm grant <package> android.permission.ACCESS_FINE_LOCATION
adb shell pm grant <package> android.permission.READ_EXTERNAL_STORAGE

# Set location (on emulator)
adb emu geo fix <longitude> <latitude>

# Push/pull files
adb push /local/path /sdcard/path
adb pull /sdcard/path /local/path

# Logcat (filtered)
adb logcat -s "MyApp:D" --format=brief
adb logcat *:E   # errors only
```

## Emulator Management

```bash
# List available AVDs
emulator -list-avds

# Start emulator
emulator -avd <avd_name> &

# Start headless (no window -- CI)
emulator -avd <avd_name> -no-window -no-audio &

# Wait for emulator to boot
adb wait-for-device
adb shell getprop sys.boot_completed   # returns "1" when ready

# Kill emulator
adb -s emulator-5554 emu kill
```

## Jetpack Compose Specifics

Compose uses Semantics for accessibility. Key properties that appear in `uiautomator dump`:

| Compose Modifier | UI Dump Field | How to Find |
|---|---|---|
| `Modifier.testTag("login-btn")` | `resource-id` | `find` by resource-id |
| `Modifier.semantics { contentDescription = "Login" }` | `content-desc` | `find` by content-desc |
| `Text("Login")` | `text` | `find` by text |
| `Modifier.clickable { }` | `clickable="true"` | Visible in describe |

**Important for Compose:**
- `Modifier.testTag()` maps to `resource-id` in the UI dump -- this is the primary way to find Compose elements
- `contentDescription` in semantics maps to `content-desc`
- Composables without `testTag` or `contentDescription` may only be findable by their text content

**Tip:** Run `/android-sim-setup` to scan Compose code and add missing `testTag` / `contentDescription` modifiers.

## Common Pitfalls

- **Coordinates are PIXELS**, not dp. A Pixel 6 is 1080x2400px but 412x915dp. Use pixel values from the UI dump.
- **`input text` can't type spaces directly** -- the helper converts spaces to `%s`. For complex text with special chars, consider using the clipboard: `adb shell input keyevent 279` (paste).
- **UI dump may be empty during transitions** -- wait a moment after navigation before dumping.
- **Emulator must be fully booted** -- check with `adb shell getprop sys.boot_completed`.
- **Multiple devices** -- if both a phone and emulator are connected, the script prefers emulators. Use `adb -s <serial>` to target a specific device.
- **Custom Canvas views** are invisible to uiautomator -- use grid screenshots.
- **WebView content** is invisible to uiautomator -- use grid screenshots or Chrome DevTools.
- **Compose LazyColumn items** may not all be in the tree -- only visible items are dumped. Scroll to reveal more.
