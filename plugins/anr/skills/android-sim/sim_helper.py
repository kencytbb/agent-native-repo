#!/usr/bin/env python3
"""Android Emulator interaction helper. All coordinates are in PIXELS.

Lifecycle:
  python3 sim_helper.py list_avds                    - List available AVDs
  python3 sim_helper.py boot [avd_name]              - Boot an emulator (auto-detects if not specified)
  python3 sim_helper.py shutdown                     - Shutdown the emulator
  python3 sim_helper.py wait_ready                   - Wait until emulator is fully booted
  python3 sim_helper.py build [project_dir]          - Build with Gradle (assembleDebug)
  python3 sim_helper.py install <apk_path>           - Install APK on emulator
  python3 sim_helper.py launch_app <package/activity>- Launch app
  python3 sim_helper.py terminate <package>           - Force stop app
  python3 sim_helper.py uninstall <package>           - Uninstall app
  python3 sim_helper.py detect_project [dir]         - Auto-detect Gradle project, package, main activity
  python3 sim_helper.py run [dir]                    - Full lifecycle: boot + build + install + launch

Interaction:
  python3 sim_helper.py tap <x> <y>                 - Tap at pixel coordinates
  python3 sim_helper.py long_press <x> <y> [ms]     - Long press (default 1500ms)
  python3 sim_helper.py swipe_back                   - Android back gesture / back button
  python3 sim_helper.py swipe_up                     - Scroll down (swipe content up)
  python3 sim_helper.py swipe_down                   - Scroll up (swipe content down)
  python3 sim_helper.py swipe_left                   - Swipe left
  python3 sim_helper.py swipe_right                  - Swipe right
  python3 sim_helper.py type <text>                  - Type text into focused field
  python3 sim_helper.py screenshot [path]            - Screenshot with coordinate grid overlay
  python3 sim_helper.py screenshot_raw [path]        - Screenshot without grid
  python3 sim_helper.py describe                     - Dump UI hierarchy (uiautomator)
  python3 sim_helper.py find <text>                  - Find element by text/content-desc and print center coords
  python3 sim_helper.py info                         - Show connected emulator info and dimensions
  python3 sim_helper.py keyevent <code>              - Send keyevent (e.g. 4=BACK, 3=HOME, 66=ENTER)
  python3 sim_helper.py logcat [lines]               - Show recent error logs (default 30 lines)

Requires: Pillow (for grid screenshots), adb (Android SDK Platform Tools)
Install:  pip3 install Pillow
          brew install --cask android-platform-tools   # or via Android Studio SDK Manager
"""
import glob as globmod
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

# -- Device detection ----------------------------------------------------------

_cached_device = None


def get_device(exit_on_fail=True):
    """Auto-detect connected emulator serial, name, and pixel dimensions."""
    global _cached_device
    if _cached_device:
        return _cached_device

    result = subprocess.run(
        ["adb", "devices"],
        capture_output=True, text=True,
    )
    serials = []
    for line in result.stdout.strip().split("\n")[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            serials.append(parts[0])

    if not serials:
        if exit_on_fail:
            print("ERROR: No connected Android device/emulator found")
            print("Use 'boot' command to start one, or: emulator -avd <avd_name>")
            sys.exit(1)
        return None

    # Prefer emulator over physical device
    chosen = next((s for s in serials if s.startswith("emulator-")), serials[0])

    # Get screen dimensions
    size_result = subprocess.run(
        ["adb", "-s", chosen, "shell", "wm", "size"],
        capture_output=True, text=True,
    )
    match = re.search(r"(\d+)x(\d+)", size_result.stdout)
    if match:
        w, h = int(match.group(1)), int(match.group(2))
    else:
        w, h = 1080, 2400

    # Get device model
    model_result = subprocess.run(
        ["adb", "-s", chosen, "shell", "getprop", "ro.product.model"],
        capture_output=True, text=True,
    )
    model = model_result.stdout.strip() or "Unknown"

    # Get API level
    api_result = subprocess.run(
        ["adb", "-s", chosen, "shell", "getprop", "ro.build.version.sdk"],
        capture_output=True, text=True,
    )
    api = api_result.stdout.strip() or "?"

    _cached_device = {"serial": chosen, "model": model, "api": api, "w": w, "h": h}
    return _cached_device


# -- Lifecycle -----------------------------------------------------------------

def list_avds():
    """List available Android Virtual Devices."""
    result = subprocess.run(["emulator", "-list-avds"], capture_output=True, text=True)
    if result.returncode != 0:
        print("ERROR: 'emulator' command not found. Install Android SDK or add to PATH.")
        print("  brew install --cask android-platform-tools")
        print("  Or: export PATH=$PATH:~/Library/Android/sdk/emulator")
        return []
    avds = [line.strip() for line in result.stdout.strip().split("\n") if line.strip()]
    if not avds:
        print("No AVDs found. Create one in Android Studio > Device Manager.")
    else:
        for avd in avds:
            print(f"  {avd}")
    return avds


def boot(avd_name=None):
    """Boot an Android emulator. Auto-detects AVD if not specified."""
    # Check if already running
    existing = get_device(exit_on_fail=False)
    if existing:
        print(f"Emulator already running: {existing['model']} ({existing['serial']}) API {existing['api']}")
        return existing

    # Find AVD to boot
    if not avd_name:
        avds = list_avds()
        if not avds:
            sys.exit(1)
        avd_name = avds[0]
        print(f"Auto-selected AVD: {avd_name}")

    print(f"Booting emulator: {avd_name}...")
    # Start emulator in background
    subprocess.Popen(
        ["emulator", "-avd", avd_name, "-no-snapshot-load"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    # Wait for device to appear
    print("Waiting for emulator to connect...")
    subprocess.run(["adb", "wait-for-device"], timeout=120)

    # Wait for full boot
    wait_ready()

    global _cached_device
    _cached_device = None
    dev = get_device()
    print(f"Booted: {dev['model']} ({dev['serial']}) API {dev['api']} - {dev['w']}x{dev['h']}px")
    return dev


def shutdown():
    """Shutdown the emulator."""
    dev = get_device(exit_on_fail=False)
    if not dev:
        print("No emulator is running")
        return
    subprocess.run(
        ["adb", "-s", dev["serial"], "emu", "kill"],
        capture_output=True, text=True,
    )
    global _cached_device
    _cached_device = None
    print(f"Shutdown: {dev['model']} ({dev['serial']})")


def wait_ready(timeout=120):
    """Wait until the emulator is fully booted."""
    print(f"Waiting for emulator to be ready (max {timeout}s)...")
    start = time.time()
    while time.time() - start < timeout:
        result = subprocess.run(
            ["adb", "shell", "getprop", "sys.boot_completed"],
            capture_output=True, text=True,
        )
        if result.stdout.strip() == "1":
            elapsed = int(time.time() - start)
            print(f"Emulator ready after {elapsed}s")
            return True
        time.sleep(3)
    print(f"WARNING: Emulator may not be fully ready after {timeout}s")
    return False


def detect_project(project_dir=None):
    """Auto-detect Gradle project, app package name, and main activity."""
    search_dir = project_dir or os.getcwd()
    info = {"dir": search_dir}

    # Check for Gradle
    has_gradle = (os.path.exists(os.path.join(search_dir, "build.gradle")) or
                  os.path.exists(os.path.join(search_dir, "build.gradle.kts")))
    has_gradlew = os.path.exists(os.path.join(search_dir, "gradlew"))

    if not has_gradle:
        print(f"ERROR: No build.gradle or build.gradle.kts found in {search_dir}")
        return None

    info["type"] = "gradle"
    info["gradlew"] = os.path.join(search_dir, "gradlew") if has_gradlew else "gradle"

    # Find AndroidManifest.xml to get package name and main activity
    manifests = globmod.glob(os.path.join(search_dir, "**/AndroidManifest.xml"), recursive=True)
    # Filter out build/ and test manifests
    manifests = [m for m in manifests if "/build/" not in m and "/test/" not in m.lower()]
    # Prefer app/src/main
    main_manifests = [m for m in manifests if "src/main" in m]
    manifest = main_manifests[0] if main_manifests else (manifests[0] if manifests else None)

    if manifest:
        try:
            tree = ET.parse(manifest)
            root = tree.getroot()
            ns = {"android": "http://schemas.android.com/apk/res/android"}

            package = root.get("package", "")
            if package:
                info["package"] = package

            # Find main launcher activity
            for activity in root.iter("activity"):
                for intent in activity.iter("intent-filter"):
                    actions = [a.get(f"{{{ns['android']}}}name", "") for a in intent.iter("action")]
                    categories = [c.get(f"{{{ns['android']}}}name", "") for c in intent.iter("category")]
                    if ("android.intent.action.MAIN" in actions and
                            "android.intent.category.LAUNCHER" in categories):
                        activity_name = activity.get(f"{{{ns['android']}}}name", "")
                        if activity_name.startswith("."):
                            activity_name = package + activity_name
                        elif "." not in activity_name:
                            activity_name = package + "." + activity_name
                        info["main_activity"] = activity_name
                        break
        except ET.ParseError:
            pass

    # Try to get package from build.gradle if not in manifest
    if "package" not in info:
        for gradle_file in globmod.glob(os.path.join(search_dir, "**/build.gradle*"), recursive=True):
            if "/build/" in gradle_file:
                continue
            try:
                with open(gradle_file, "r") as f:
                    content = f.read()
                    # namespace "com.example.app" or applicationId "com.example.app"
                    m = re.search(r'(?:applicationId|namespace)\s+["\']([^"\']+)["\']', content)
                    if m:
                        info["package"] = m.group(1)
                        break
            except Exception:
                continue

    # Find APK output path
    debug_apk_patterns = [
        os.path.join(search_dir, "app/build/outputs/apk/debug/app-debug.apk"),
        os.path.join(search_dir, "app/build/outputs/apk/debug/*.apk"),
    ]
    for pattern in debug_apk_patterns:
        matches = globmod.glob(pattern)
        if matches:
            info["apk"] = matches[0]
            break

    print(f"Detected: Gradle project at {search_dir}")
    if info.get("package"):
        print(f"  Package: {info['package']}")
    if info.get("main_activity"):
        print(f"  Main Activity: {info['main_activity']}")
    if info.get("apk"):
        print(f"  APK: {info['apk']}")
    return info


def build_app(project_dir=None):
    """Build Android project with Gradle."""
    proj = detect_project(project_dir)
    if not proj:
        return False

    gradlew = proj["gradlew"]
    search_dir = proj["dir"]

    # Make gradlew executable
    if os.path.exists(gradlew):
        os.chmod(gradlew, 0o755)

    print(f"Building with Gradle (assembleDebug)...")
    result = subprocess.run(
        [gradlew, "assembleDebug"],
        cwd=search_dir,
        capture_output=False,
    )

    if result.returncode == 0:
        print("Build succeeded")
        # Find the APK
        for pattern in [
            os.path.join(search_dir, "app/build/outputs/apk/debug/app-debug.apk"),
            os.path.join(search_dir, "app/build/outputs/apk/debug/*.apk"),
            os.path.join(search_dir, "**/build/outputs/apk/debug/*.apk"),
        ]:
            matches = globmod.glob(pattern, recursive=True)
            if matches:
                print(f"APK: {matches[0]}")
                return matches[0]
        print("WARNING: Build succeeded but APK not found")
        return True
    else:
        print(f"Build FAILED (exit code {result.returncode})")
        return False


def install_apk(apk_path):
    """Install APK on the emulator."""
    dev = get_device()
    result = subprocess.run(
        ["adb", "-s", dev["serial"], "install", "-r", apk_path],
        capture_output=True, text=True,
    )
    if result.returncode == 0 or "Success" in result.stdout:
        print(f"Installed {os.path.basename(apk_path)} on {dev['model']}")
        return True
    else:
        print(f"Install failed: {result.stdout.strip()} {result.stderr.strip()}")
        return False


def launch_app(package_activity):
    """Launch an app. Accepts 'package/activity' or just 'package' (uses monkey)."""
    dev = get_device()
    if "/" in package_activity:
        result = subprocess.run(
            ["adb", "-s", dev["serial"], "shell", "am", "start", "-n", package_activity],
            capture_output=True, text=True,
        )
    else:
        result = subprocess.run(
            ["adb", "-s", dev["serial"], "shell", "monkey", "-p", package_activity,
             "-c", "android.intent.category.LAUNCHER", "1"],
            capture_output=True, text=True,
        )
    if result.returncode == 0:
        print(f"Launched {package_activity}")
    else:
        print(f"Launch failed: {result.stderr.strip()}")
    return result.returncode == 0


def terminate_app(package):
    """Force stop an app."""
    dev = get_device()
    subprocess.run(
        ["adb", "-s", dev["serial"], "shell", "am", "force-stop", package],
        capture_output=True, text=True,
    )
    print(f"Terminated {package}")


def uninstall_app(package):
    """Uninstall an app."""
    dev = get_device()
    result = subprocess.run(
        ["adb", "-s", dev["serial"], "uninstall", package],
        capture_output=True, text=True,
    )
    if result.returncode == 0 or "Success" in result.stdout:
        print(f"Uninstalled {package}")


def logcat(lines=30):
    """Show recent error-level logs."""
    dev = get_device()
    result = subprocess.run(
        ["adb", "-s", dev["serial"], "logcat", "*:E", "-d", "-t", str(lines)],
        capture_output=True, text=True,
    )
    print(result.stdout)


def run(project_dir=None, avd_name=None):
    """Full lifecycle: boot emulator + build + install + launch."""
    print("=" * 60)
    print("FULL LIFECYCLE: boot -> build -> install -> launch")
    print("=" * 60)

    # Step 1: Boot
    print("\n[1/5] Booting emulator...")
    dev = boot(avd_name)

    # Step 2: Wait ready
    print("\n[2/5] Waiting for emulator to be ready...")
    wait_ready()

    # Step 3: Build
    print("\n[3/5] Building project...")
    apk_path = build_app(project_dir)
    if not apk_path:
        print("FAILED: Build failed")
        return False

    if isinstance(apk_path, bool):
        print("Build succeeded but no APK found")
        return True

    # Step 4: Install
    print("\n[4/5] Installing APK...")
    if not install_apk(apk_path):
        print("FAILED: Install failed")
        return False

    # Step 5: Launch
    print("\n[5/5] Launching app...")
    proj = detect_project(project_dir)
    if proj and proj.get("main_activity") and proj.get("package"):
        component = f"{proj['package']}/{proj['main_activity']}"
        launch_app(component)
    elif proj and proj.get("package"):
        launch_app(proj["package"])
    else:
        print("WARNING: Could not detect package. App installed but not launched.")
        print("Use: python3 sim_helper.py launch_app <package/activity>")
        return True

    time.sleep(2)
    screenshot()
    print(f"\nApp running on {dev['model']} ({dev['serial']})")
    return True


def serial():
    return get_device()["serial"]


def device_w():
    return get_device()["w"]


def device_h():
    return get_device()["h"]


def adb(*args):
    """Run an adb command targeting the detected device."""
    cmd = ["adb", "-s", serial()] + list(args)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0 and result.stderr.strip():
        print(f"adb error: {result.stderr.strip()}")
    return result


# -- Actions -------------------------------------------------------------------

def tap(x, y):
    """Tap at pixel coordinates."""
    adb("shell", "input", "tap", str(int(x)), str(int(y)))
    print(f"Tapped ({x}, {y})")


def long_press(x, y, duration_ms=1500):
    """Long press using swipe-in-place (adb doesn't have a native long press)."""
    adb("shell", "input", "swipe", str(int(x)), str(int(y)), str(int(x)), str(int(y)), str(int(duration_ms)))
    print(f"Long pressed ({x}, {y}) for {duration_ms}ms")


def swipe(x1, y1, x2, y2, duration_ms=300):
    """Swipe from (x1,y1) to (x2,y2)."""
    adb("shell", "input", "swipe", str(int(x1)), str(int(y1)), str(int(x2)), str(int(y2)), str(int(duration_ms)))


def swipe_back():
    """Press the Android back button."""
    adb("shell", "input", "keyevent", "4")
    print("Back button pressed")


def swipe_up():
    """Scroll down by swiping content up."""
    w, h = device_w(), device_h()
    cx = w // 2
    swipe(cx, int(h * 0.7), cx, int(h * 0.3), 300)
    print("Swiped up (scroll down)")


def swipe_down():
    """Scroll up by swiping content down."""
    w, h = device_w(), device_h()
    cx = w // 2
    swipe(cx, int(h * 0.3), cx, int(h * 0.7), 300)
    print("Swiped down (scroll up)")


def swipe_left():
    """Swipe left."""
    w, h = device_w(), device_h()
    cy = h // 2
    swipe(int(w * 0.8), cy, int(w * 0.2), cy, 300)
    print("Swiped left")


def swipe_right():
    """Swipe right."""
    w, h = device_w(), device_h()
    cy = h // 2
    swipe(int(w * 0.2), cy, int(w * 0.8), cy, 300)
    print("Swiped right")


def type_text(text):
    """Type text into the focused field. Handles spaces and special chars."""
    # adb shell input text doesn't handle spaces well, use individual chars
    # For simple text, escape spaces as %s
    escaped = text.replace(" ", "%s").replace("&", "\\&").replace("<", "\\<").replace(">", "\\>").replace("|", "\\|").replace(";", "\\;").replace("(", "\\(").replace(")", "\\)").replace("'", "\\'").replace('"', '\\"')
    adb("shell", "input", "text", escaped)
    print(f"Typed: {text}")


def keyevent(code):
    """Send a keyevent. Common codes: 3=HOME, 4=BACK, 24=VOL_UP, 25=VOL_DOWN, 26=POWER, 61=TAB, 66=ENTER, 67=DEL."""
    adb("shell", "input", "keyevent", str(code))
    print(f"Keyevent {code} sent")


def screenshot_raw(out_path="/tmp/android_screenshot.png"):
    """Take a plain screenshot without grid overlay."""
    device_path = "/sdcard/screenshot_tmp.png"
    adb("shell", "screencap", "-p", device_path)
    adb("pull", device_path, out_path)
    adb("shell", "rm", device_path)
    print(f"Screenshot saved to {out_path}")


def screenshot(out_path="/tmp/android_screenshot.png", grid_spacing=50):
    """Take a screenshot with a coordinate grid overlay in pixels."""
    from PIL import Image, ImageDraw, ImageFont

    raw = "/tmp/android_raw.png"
    screenshot_raw(raw)

    img = Image.open(raw).convert("RGBA")
    raw_w, raw_h = img.size

    overlay = Image.new("RGBA", (raw_w, raw_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Scale factor: screenshot pixels might differ from device reported pixels
    dw, dh = device_w(), device_h()
    sx = raw_w / dw
    sy = raw_h / dh

    font_size = max(int(min(sx, sy) * 10), 16)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/SFNSMono.ttf", font_size)
    except (OSError, IOError):
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", font_size)
        except (OSError, IOError):
            font = ImageFont.load_default()

    minor_color = (0, 255, 0, 40)
    mid_color = (0, 255, 0, 80)
    major_color = (0, 255, 0, 130)
    label_color = (0, 255, 0, 210)

    for dev_x in range(0, dw + 1, grid_spacing):
        px = int(dev_x * sx)
        if dev_x % 200 == 0:
            draw.line([(px, 0), (px, raw_h)], fill=major_color, width=3)
        elif dev_x % 100 == 0:
            draw.line([(px, 0), (px, raw_h)], fill=mid_color, width=2)
        else:
            draw.line([(px, 0), (px, raw_h)], fill=minor_color, width=1)
        if dev_x % 100 == 0:
            draw.text((px + 3, 3), str(dev_x), fill=label_color, font=font)

    for dev_y in range(0, dh + 1, grid_spacing):
        py = int(dev_y * sy)
        if dev_y % 200 == 0:
            draw.line([(0, py), (raw_w, py)], fill=major_color, width=3)
        elif dev_y % 100 == 0:
            draw.line([(0, py), (raw_w, py)], fill=mid_color, width=2)
        else:
            draw.line([(0, py), (raw_w, py)], fill=minor_color, width=1)
        if dev_y % 100 == 0:
            draw.text((3, py + 3), str(dev_y), fill=label_color, font=font)

    img = Image.alpha_composite(img, overlay).convert("RGB")

    max_h = 1800
    if raw_h > max_h:
        new_w = int(raw_w * max_h / raw_h)
        img = img.resize((new_w, max_h), Image.LANCZOS)

    img.save(out_path)
    print(f"Grid screenshot saved to {out_path} ({dw}x{dh}px, grid every {grid_spacing}px)")


def describe():
    """Dump the UI hierarchy via uiautomator and return parsed elements."""
    device_path = "/sdcard/ui_dump.xml"
    adb("shell", "uiautomator", "dump", device_path)
    local_path = "/tmp/android_ui_dump.xml"
    adb("pull", device_path, local_path)
    adb("shell", "rm", device_path)

    try:
        tree = ET.parse(local_path)
        root = tree.getroot()
        elements = []
        for node in root.iter("node"):
            text = node.get("text", "")
            content_desc = node.get("content-desc", "")
            resource_id = node.get("resource-id", "")
            class_name = node.get("class", "")
            bounds = node.get("bounds", "")
            clickable = node.get("clickable", "false")

            if not (text or content_desc or resource_id):
                continue

            # Parse bounds "[x1,y1][x2,y2]"
            m = re.findall(r"\[(\d+),(\d+)\]", bounds)
            if len(m) == 2:
                x1, y1 = int(m[0][0]), int(m[0][1])
                x2, y2 = int(m[1][0]), int(m[1][1])
                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
            else:
                cx, cy = 0, 0
                x1, y1, x2, y2 = 0, 0, 0, 0

            label = text or content_desc or resource_id
            short_class = class_name.split(".")[-1] if class_name else ""
            click = " [clickable]" if clickable == "true" else ""
            print(f"{short_class}: '{label}' center=({cx}, {cy}) bounds=[{x1},{y1}][{x2},{y2}]{click}")

            elements.append({
                "text": text, "content_desc": content_desc, "resource_id": resource_id,
                "class": class_name, "cx": cx, "cy": cy,
                "bounds": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
                "clickable": clickable == "true",
            })
        return elements
    except ET.ParseError as e:
        print(f"Failed to parse UI dump: {e}")
        return []


def find_element(search_text):
    """Find an element by text or content-desc and print its center coordinates."""
    device_path = "/sdcard/ui_dump.xml"
    adb("shell", "uiautomator", "dump", device_path)
    local_path = "/tmp/android_ui_dump.xml"
    adb("pull", device_path, local_path)
    adb("shell", "rm", device_path)

    search_lower = search_text.lower()
    try:
        tree = ET.parse(local_path)
        root = tree.getroot()
        for node in root.iter("node"):
            text = node.get("text", "")
            content_desc = node.get("content-desc", "")
            resource_id = node.get("resource-id", "")

            match = (search_lower in text.lower() or
                     search_lower in content_desc.lower() or
                     search_lower in resource_id.lower())
            if match:
                bounds = node.get("bounds", "")
                m = re.findall(r"\[(\d+),(\d+)\]", bounds)
                if len(m) == 2:
                    x1, y1 = int(m[0][0]), int(m[0][1])
                    x2, y2 = int(m[1][0]), int(m[1][1])
                    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                    label = text or content_desc or resource_id
                    short_class = node.get("class", "").split(".")[-1]
                    print(f"Found: {short_class} '{label}' center=({cx}, {cy}) bounds=[{x1},{y1}][{x2},{y2}]")
    except ET.ParseError as e:
        print(f"Failed to parse UI dump: {e}")


def info():
    dev = get_device()
    print(f"Model:  {dev['model']}")
    print(f"Serial: {dev['serial']}")
    print(f"API:    {dev['api']}")
    print(f"Screen: {dev['w']}x{dev['h']}px")


# -- CLI -----------------------------------------------------------------------

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    cmd = sys.argv[1]
    # Lifecycle commands
    if cmd == "list_avds":
        list_avds()
    elif cmd == "boot":
        name = sys.argv[2] if len(sys.argv) >= 3 else None
        boot(name)
    elif cmd == "shutdown":
        shutdown()
    elif cmd == "wait_ready":
        wait_ready()
    elif cmd == "detect_project":
        d = sys.argv[2] if len(sys.argv) >= 3 else None
        detect_project(d)
    elif cmd == "build":
        d = sys.argv[2] if len(sys.argv) >= 3 else None
        build_app(d)
    elif cmd == "install" and len(sys.argv) >= 3:
        install_apk(sys.argv[2])
    elif cmd == "launch_app" and len(sys.argv) >= 3:
        launch_app(sys.argv[2])
    elif cmd == "terminate" and len(sys.argv) >= 3:
        terminate_app(sys.argv[2])
    elif cmd == "uninstall" and len(sys.argv) >= 3:
        uninstall_app(sys.argv[2])
    elif cmd == "logcat":
        n = int(sys.argv[2]) if len(sys.argv) >= 3 else 30
        logcat(n)
    elif cmd == "run":
        d = sys.argv[2] if len(sys.argv) >= 3 else None
        run(d)
    # Interaction commands
    elif cmd == "tap" and len(sys.argv) >= 4:
        tap(float(sys.argv[2]), float(sys.argv[3]))
    elif cmd == "long_press" and len(sys.argv) >= 4:
        dur = int(sys.argv[4]) if len(sys.argv) >= 5 else 1500
        long_press(float(sys.argv[2]), float(sys.argv[3]), dur)
    elif cmd == "swipe_back":
        swipe_back()
    elif cmd == "swipe_up":
        swipe_up()
    elif cmd == "swipe_down":
        swipe_down()
    elif cmd == "swipe_left":
        swipe_left()
    elif cmd == "swipe_right":
        swipe_right()
    elif cmd == "screenshot":
        path = sys.argv[2] if len(sys.argv) >= 3 else "/tmp/android_screenshot.png"
        screenshot(path)
    elif cmd == "screenshot_raw":
        path = sys.argv[2] if len(sys.argv) >= 3 else "/tmp/android_screenshot.png"
        screenshot_raw(path)
    elif cmd == "describe":
        describe()
    elif cmd == "find" and len(sys.argv) >= 3:
        find_element(" ".join(sys.argv[2:]))
    elif cmd == "info":
        info()
    elif cmd == "type" and len(sys.argv) >= 3:
        type_text(" ".join(sys.argv[2:]))
    elif cmd == "keyevent" and len(sys.argv) >= 3:
        keyevent(sys.argv[2])
    else:
        print(__doc__)
        sys.exit(1)
