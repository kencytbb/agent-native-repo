#!/usr/bin/env python3
"""iOS Simulator interaction helper. All coordinates are in device POINTS.

Lifecycle:
  python3 sim_helper.py list_devices                 - List all available simulators
  python3 sim_helper.py boot [device_name]           - Boot a simulator (default: iPhone 16)
  python3 sim_helper.py shutdown                     - Shutdown the booted simulator
  python3 sim_helper.py wait_ready                   - Wait until simulator is fully booted
  python3 sim_helper.py build <project_dir> [scheme] - Build Xcode project for simulator
  python3 sim_helper.py install <app_path>           - Install .app bundle on simulator
  python3 sim_helper.py launch <bundle_id>           - Launch app by bundle ID
  python3 sim_helper.py terminate <bundle_id>        - Terminate running app
  python3 sim_helper.py uninstall <bundle_id>        - Uninstall app
  python3 sim_helper.py detect_project [dir]         - Auto-detect Xcode project/workspace, scheme, bundle ID
  python3 sim_helper.py run [dir]                    - Full lifecycle: boot + build + install + launch

Interaction:
  python3 sim_helper.py tap <x> <y>                 - Tap at device point coordinates
  python3 sim_helper.py long_press <x> <y> [secs]   - Long press (context menu) via idb
  python3 sim_helper.py swipe_back                   - iOS swipe-back gesture
  python3 sim_helper.py swipe_up                     - Scroll down (swipe up)
  python3 sim_helper.py swipe_down                   - Scroll up (swipe down)
  python3 sim_helper.py type <text>                  - Type text into focused field
  python3 sim_helper.py screenshot [path]            - Screenshot with coordinate grid overlay
  python3 sim_helper.py info                         - Show booted device info and dimensions

Requires: pyobjc-framework-Quartz, Pillow (for screenshots only), idb (fb-idb)
Install:  pip3 install --break-system-packages pyobjc-framework-Quartz Pillow
          brew install idb-companion && pip3 install --break-system-packages fb-idb
"""
import glob as globmod
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import time


def _find_idb() -> str:
    """Find the idb executable, searching PATH and common install locations."""
    path = shutil.which("idb")
    if path:
        return path
    for candidate in [
        os.path.expanduser("~/Library/Python/3.11/bin/idb"),
        os.path.expanduser("~/Library/Python/3.12/bin/idb"),
        os.path.expanduser("~/Library/Python/3.13/bin/idb"),
        "/usr/local/bin/idb",
        "/opt/homebrew/bin/idb",
    ]:
        if os.path.isfile(candidate):
            return candidate
    return "idb"  # fallback — let subprocess raise if not found


IDB = _find_idb()

# -- Device detection ----------------------------------------------------------

KNOWN_DEVICES = {
    "iPhone 13 mini":     (375, 812),
    "iPhone 14":          (390, 844),
    "iPhone 15":          (393, 852),
    "iPhone 15 Pro":      (393, 852),
    "iPhone 15 Pro Max":  (430, 932),
    "iPhone 16":          (393, 852),
    "iPhone 16 Plus":     (430, 932),
    "iPhone 16 Pro":      (402, 874),
    "iPhone 16 Pro Max":  (440, 956),
    "iPhone 16e":         (375, 812),
}

_cached_device = None


def get_booted_device(exit_on_fail=True):
    """Auto-detect booted simulator UDID, name, and point dimensions."""
    global _cached_device
    if _cached_device:
        return _cached_device
    result = subprocess.run(
        ["xcrun", "simctl", "list", "devices", "booted", "-j"],
        capture_output=True, text=True,
    )
    data = json.loads(result.stdout)
    for runtime, devices in data.get("devices", {}).items():
        for d in devices:
            if d.get("state") == "Booted":
                name = d["name"]
                udid = d["udid"]
                w, h = KNOWN_DEVICES.get(name, (393, 852))
                _cached_device = {"udid": udid, "name": name, "w": w, "h": h}
                return _cached_device
    if exit_on_fail:
        print("ERROR: No booted simulator found. Use 'boot' command to start one.")
        sys.exit(1)
    return None


# -- Lifecycle -----------------------------------------------------------------

def list_devices():
    """List all available simulator devices."""
    result = subprocess.run(
        ["xcrun", "simctl", "list", "devices", "available", "-j"],
        capture_output=True, text=True,
    )
    data = json.loads(result.stdout)
    booted = get_booted_device(exit_on_fail=False)
    booted_udid = booted["udid"] if booted else None

    for runtime, devices in data.get("devices", {}).items():
        # Extract iOS version from runtime string
        rt_short = runtime.split(".")[-1].replace("-", " ") if "SimRuntime" in runtime else runtime
        for d in devices:
            state = d.get("state", "")
            marker = " [BOOTED]" if d["udid"] == booted_udid else ""
            print(f"  {d['name']} ({rt_short}) - {d['udid']} [{state}]{marker}")


def boot(device_name=None):
    """Boot a simulator. If device_name is provided, find and boot it. Otherwise boot iPhone 16."""
    # Check if already booted
    existing = get_booted_device(exit_on_fail=False)
    if existing:
        print(f"Simulator already booted: {existing['name']} ({existing['udid']})")
        return existing

    target_name = device_name or "iPhone 16"

    # Find the device UDID
    result = subprocess.run(
        ["xcrun", "simctl", "list", "devices", "available", "-j"],
        capture_output=True, text=True,
    )
    data = json.loads(result.stdout)
    target_udid = None
    found_name = None

    for runtime, devices in data.get("devices", {}).items():
        for d in devices:
            if d["name"].lower() == target_name.lower():
                target_udid = d["udid"]
                found_name = d["name"]
                break
        if target_udid:
            break

    # Fallback: partial match
    if not target_udid:
        for runtime, devices in data.get("devices", {}).items():
            for d in devices:
                if target_name.lower() in d["name"].lower():
                    target_udid = d["udid"]
                    found_name = d["name"]
                    break
            if target_udid:
                break

    if not target_udid:
        print(f"ERROR: No simulator found matching '{target_name}'")
        print("Available devices:")
        list_devices()
        sys.exit(1)

    print(f"Booting {found_name} ({target_udid})...")
    subprocess.run(["xcrun", "simctl", "boot", target_udid], capture_output=True, text=True)

    # Open Simulator.app to show the window
    subprocess.run(["open", "-a", "Simulator"], capture_output=True)
    time.sleep(2)

    # Connect idb
    subprocess.run([IDB, "connect", target_udid], capture_output=True, text=True)

    # Reset cache so next call picks up the booted device
    global _cached_device
    _cached_device = None
    dev = get_booted_device()
    print(f"Booted: {dev['name']} ({dev['udid']}) - {dev['w']}x{dev['h']}pt")
    return dev


def shutdown():
    """Shutdown the booted simulator."""
    dev = get_booted_device(exit_on_fail=False)
    if not dev:
        print("No simulator is booted")
        return
    subprocess.run(["xcrun", "simctl", "shutdown", dev["udid"]], capture_output=True, text=True)
    global _cached_device
    _cached_device = None
    print(f"Shutdown: {dev['name']}")


def wait_ready(timeout=120):
    """Wait until the booted simulator is fully ready."""
    dev = get_booted_device()
    print(f"Waiting for {dev['name']} to be ready (max {timeout}s)...")
    start = time.time()
    while time.time() - start < timeout:
        result = subprocess.run(
            ["xcrun", "simctl", "spawn", dev["udid"], "launchctl", "print", "system"],
            capture_output=True, text=True,
        )
        if result.returncode == 0:
            print(f"Simulator ready after {int(time.time() - start)}s")
            return True
        time.sleep(2)
    print(f"WARNING: Simulator may not be fully ready after {timeout}s")
    return False


def detect_project(project_dir=None):
    """Auto-detect Xcode project/workspace, scheme, and bundle ID."""
    search_dir = project_dir or os.getcwd()
    info = {"dir": search_dir}

    # Find workspace (preferred) or project
    workspaces = globmod.glob(os.path.join(search_dir, "*.xcworkspace"))
    # Filter out Pods workspace
    workspaces = [w for w in workspaces if "Pods" not in os.path.basename(w)]
    projects = globmod.glob(os.path.join(search_dir, "*.xcodeproj"))

    if workspaces:
        info["workspace"] = workspaces[0]
        info["type"] = "workspace"
    elif projects:
        info["project"] = projects[0]
        info["type"] = "project"
    else:
        # Check for Package.swift (SPM)
        if os.path.exists(os.path.join(search_dir, "Package.swift")):
            info["type"] = "spm"
            print(f"Detected: Swift Package at {search_dir}")
            return info
        print(f"ERROR: No .xcworkspace, .xcodeproj, or Package.swift found in {search_dir}")
        return None

    # Detect schemes
    build_target = info.get("workspace") or info.get("project")
    flag = "-workspace" if info["type"] == "workspace" else "-project"
    result = subprocess.run(
        ["xcodebuild", "-list", flag, build_target, "-json"],
        capture_output=True, text=True,
    )
    if result.returncode == 0:
        list_data = json.loads(result.stdout)
        key = "workspace" if info["type"] == "workspace" else "project"
        schemes = list_data.get(key, {}).get("schemes", [])
        if schemes:
            # Pick the most likely app scheme (not Tests, not UI, not Pods)
            app_schemes = [s for s in schemes if "Test" not in s and "Pod" not in s and "UI" not in s]
            info["scheme"] = app_schemes[0] if app_schemes else schemes[0]
            info["all_schemes"] = schemes

    # Try to detect bundle ID from Info.plist or project.pbxproj
    for plist_path in globmod.glob(os.path.join(search_dir, "**/Info.plist"), recursive=True):
        if "build" in plist_path.lower() or "Pods" in plist_path or "Test" in plist_path:
            continue
        try:
            with open(plist_path, "rb") as f:
                plist = plistlib.load(f)
                bid = plist.get("CFBundleIdentifier", "")
                if bid and "$" not in bid:  # skip unresolved variables
                    info["bundle_id"] = bid
                    break
        except Exception:
            continue

    build_name = os.path.basename(info.get("workspace", info.get("project", "")))
    print(f"Detected: {build_name}")
    if info.get("scheme"):
        print(f"  Scheme: {info['scheme']}")
    if info.get("all_schemes"):
        print(f"  All schemes: {', '.join(info['all_schemes'])}")
    if info.get("bundle_id"):
        print(f"  Bundle ID: {info['bundle_id']}")
    return info


def build(project_dir=None, scheme=None):
    """Build an Xcode project for the booted simulator."""
    proj = detect_project(project_dir)
    if not proj:
        return False

    dev = get_booted_device()

    if proj["type"] == "spm":
        print("Building Swift Package...")
        result = subprocess.run(
            ["swift", "build"],
            cwd=proj["dir"],
            capture_output=False,
        )
        return result.returncode == 0

    build_scheme = scheme or proj.get("scheme")
    if not build_scheme:
        print("ERROR: No scheme detected. Pass scheme as argument.")
        return False

    build_target = proj.get("workspace") or proj.get("project")
    flag = "-workspace" if proj["type"] == "workspace" else "-project"

    destination = f"platform=iOS Simulator,id={dev['udid']}"

    print(f"Building {build_scheme} for {dev['name']}...")
    cmd = [
        "xcodebuild",
        flag, build_target,
        "-scheme", build_scheme,
        "-destination", destination,
        "-derivedDataPath", os.path.join(proj["dir"], "build"),
        "build",
    ]
    result = subprocess.run(cmd, capture_output=False)

    if result.returncode == 0:
        print(f"Build succeeded: {build_scheme}")
        # Find the .app
        app_dir = os.path.join(proj["dir"], "build", "Build", "Products")
        for root, dirs, files in os.walk(app_dir):
            for d in dirs:
                if d.endswith(".app"):
                    app_path = os.path.join(root, d)
                    print(f"App: {app_path}")
                    return app_path
        print("WARNING: Build succeeded but .app not found in build/")
        return True
    else:
        print(f"Build FAILED (exit code {result.returncode})")
        return False


def install_app(app_path):
    """Install a .app bundle on the booted simulator."""
    dev = get_booted_device()
    result = subprocess.run(
        ["xcrun", "simctl", "install", dev["udid"], app_path],
        capture_output=True, text=True,
    )
    if result.returncode == 0:
        print(f"Installed {os.path.basename(app_path)} on {dev['name']}")
    else:
        print(f"Install failed: {result.stderr.strip()}")
    return result.returncode == 0


def launch_app(bundle_id):
    """Launch an app by bundle ID."""
    dev = get_booted_device()
    result = subprocess.run(
        ["xcrun", "simctl", "launch", dev["udid"], bundle_id],
        capture_output=True, text=True,
    )
    if result.returncode == 0:
        print(f"Launched {bundle_id}")
    else:
        print(f"Launch failed: {result.stderr.strip()}")
    return result.returncode == 0


def terminate_app(bundle_id):
    """Terminate a running app."""
    dev = get_booted_device()
    result = subprocess.run(
        ["xcrun", "simctl", "terminate", dev["udid"], bundle_id],
        capture_output=True, text=True,
    )
    if result.returncode == 0:
        print(f"Terminated {bundle_id}")
    else:
        print(f"Terminate failed: {result.stderr.strip()}")


def uninstall_app(bundle_id):
    """Uninstall an app."""
    dev = get_booted_device()
    result = subprocess.run(
        ["xcrun", "simctl", "uninstall", dev["udid"], bundle_id],
        capture_output=True, text=True,
    )
    if result.returncode == 0:
        print(f"Uninstalled {bundle_id}")


def run(project_dir=None, scheme=None, device_name=None):
    """Full lifecycle: boot simulator + build + install + launch."""
    print("=" * 60)
    print("FULL LIFECYCLE: boot -> build -> install -> launch")
    print("=" * 60)

    # Step 1: Boot
    print("\n[1/5] Booting simulator...")
    dev = boot(device_name)

    # Step 2: Wait ready
    print("\n[2/5] Waiting for simulator to be ready...")
    wait_ready()

    # Step 3: Build
    print("\n[3/5] Building project...")
    app_path = build(project_dir, scheme)
    if not app_path:
        print("FAILED: Build failed")
        return False

    if isinstance(app_path, bool):
        # SPM project or .app not found -- skip install/launch
        print("Build succeeded (SPM package or framework -- no app to install)")
        return True

    # Step 4: Install
    print("\n[4/5] Installing app...")
    if not install_app(app_path):
        print("FAILED: Install failed")
        return False

    # Step 5: Launch -- detect bundle ID from the .app
    print("\n[5/5] Launching app...")
    info_plist = os.path.join(app_path, "Info.plist")
    bundle_id = None
    if os.path.exists(info_plist):
        try:
            with open(info_plist, "rb") as f:
                plist = plistlib.load(f)
                bundle_id = plist.get("CFBundleIdentifier")
        except Exception:
            pass

    if not bundle_id:
        proj = detect_project(project_dir)
        bundle_id = proj.get("bundle_id") if proj else None

    if bundle_id:
        launch_app(bundle_id)
        time.sleep(2)
        screenshot()
        print(f"\nApp running: {bundle_id} on {dev['name']}")
        return True
    else:
        print("WARNING: Could not detect bundle ID. App installed but not launched.")
        print("Use: python3 sim_helper.py launch <bundle_id>")
        return True


def device_w():
    return get_booted_device()["w"]


def device_h():
    return get_booted_device()["h"]


# -- Coordinate helpers --------------------------------------------------------

def get_window_bounds():
    result = subprocess.run(
        [
            "osascript", "-e",
            'tell application "System Events" to tell process "Simulator" '
            "to get {position, size} of window 1",
        ],
        capture_output=True, text=True,
    )
    parts = [int(x.strip()) for x in result.stdout.strip().split(",")]
    return parts[0], parts[1], parts[2], parts[3]


def dev_to_mac(dev_x, dev_y):
    """Convert device point coordinates to macOS screen coordinates."""
    wx, wy, ww, wh = get_window_bounds()
    mac_x = wx + (dev_x / device_w()) * ww
    mac_y = wy + (dev_y / device_h()) * wh
    return mac_x, mac_y


def focus_sim():
    subprocess.run(
        ["osascript", "-e", 'tell application "Simulator" to activate'],
        capture_output=True,
    )
    time.sleep(0.3)


# -- Actions -------------------------------------------------------------------

def tap(dev_x, dev_y):
    """Tap using idb ui tap."""
    udid = get_booted_device()["udid"]
    result = subprocess.run(
        [IDB, "ui", "tap", "--udid", udid, str(int(dev_x)), str(int(dev_y))],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(f"idb tap failed: {result.stderr.strip()}")
    else:
        print(f"Tapped ({dev_x}, {dev_y}) via idb")


def long_press(dev_x, dev_y, duration=2.0):
    """Long press using idb ui tap --duration."""
    udid = get_booted_device()["udid"]
    result = subprocess.run(
        [
            IDB, "ui", "tap", "--udid", udid,
            "--duration", str(duration),
            str(int(dev_x)), str(int(dev_y)),
        ],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(f"idb long press failed: {result.stderr.strip()}")
    else:
        print(f"Long pressed ({dev_x}, {dev_y}) for {duration}s via idb")


def swipe(start_dev_x, start_dev_y, end_dev_x, end_dev_y, steps=20, step_delay=0.015):
    """Swipe using CGEvent drag."""
    import Quartz

    focus_sim()
    sx, sy = dev_to_mac(start_dev_x, start_dev_y)
    ex, ey = dev_to_mac(end_dev_x, end_dev_y)

    event = Quartz.CGEventCreateMouseEvent(
        None, Quartz.kCGEventLeftMouseDown, (sx, sy), Quartz.kCGMouseButtonLeft,
    )
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)
    time.sleep(0.05)

    for i in range(1, steps + 1):
        x = sx + (ex - sx) * i / steps
        y = sy + (ey - sy) * i / steps
        event = Quartz.CGEventCreateMouseEvent(
            None, Quartz.kCGEventLeftMouseDragged, (x, y), Quartz.kCGMouseButtonLeft,
        )
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)
        time.sleep(step_delay)

    event = Quartz.CGEventCreateMouseEvent(
        None, Quartz.kCGEventLeftMouseUp, (ex, ey), Quartz.kCGMouseButtonLeft,
    )
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)


def swipe_back():
    dw = device_w()
    swipe(5, device_h() // 2, dw * 0.62, device_h() // 2)
    print("Swiped back")


def swipe_up():
    cx = device_w() // 2
    swipe(cx, device_h() * 0.69, cx, device_h() * 0.34)
    print("Swiped up (scroll down)")


def swipe_down():
    cx = device_w() // 2
    swipe(cx, device_h() * 0.34, cx, device_h() * 0.69)
    print("Swiped down (scroll up)")


def type_text(text):
    focus_sim()
    escaped = text.replace("\\", "\\\\").replace('"', '\\"')
    subprocess.run(
        ["osascript", "-e", f'tell application "System Events" to keystroke "{escaped}"'],
        capture_output=True,
    )
    print(f"Typed: {text}")


def screenshot(out_path="/tmp/sim_screenshot.png", grid_spacing=25):
    """Take a screenshot with a coordinate grid overlay in device points."""
    from PIL import Image, ImageDraw, ImageFont

    raw = "/tmp/sim_raw.png"
    subprocess.run(
        ["xcrun", "simctl", "io", "booted", "screenshot", raw],
        capture_output=True, text=True,
    )

    dw, dh = device_w(), device_h()
    img = Image.open(raw).convert("RGBA")
    raw_w, raw_h = img.size

    overlay = Image.new("RGBA", (raw_w, raw_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    sx = raw_w / dw
    sy = raw_h / dh

    font_size = max(int(sx * 7), 16)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/SFNSMono.ttf", font_size)
    except (OSError, IOError):
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", font_size)
        except (OSError, IOError):
            font = ImageFont.load_default()

    minor_color = (255, 0, 0, 50)
    mid_color = (255, 0, 0, 90)
    major_color = (255, 0, 0, 140)
    label_color = (255, 0, 0, 210)

    for dev_x in range(0, dw + 1, grid_spacing):
        px = int(dev_x * sx)
        if dev_x % 100 == 0:
            draw.line([(px, 0), (px, raw_h)], fill=major_color, width=3)
        elif dev_x % 50 == 0:
            draw.line([(px, 0), (px, raw_h)], fill=mid_color, width=2)
        else:
            draw.line([(px, 0), (px, raw_h)], fill=minor_color, width=1)
        if dev_x % 50 == 0:
            draw.text((px + 3, 3), str(dev_x), fill=label_color, font=font)

    for dev_y in range(0, dh + 1, grid_spacing):
        py = int(dev_y * sy)
        if dev_y % 100 == 0:
            draw.line([(0, py), (raw_w, py)], fill=major_color, width=3)
        elif dev_y % 50 == 0:
            draw.line([(0, py), (raw_w, py)], fill=mid_color, width=2)
        else:
            draw.line([(0, py), (raw_w, py)], fill=minor_color, width=1)
        if dev_y % 50 == 0:
            draw.text((3, py + 3), str(dev_y), fill=label_color, font=font)

    img = Image.alpha_composite(img, overlay).convert("RGB")

    max_h = 1800
    if raw_h > max_h:
        new_w = int(raw_w * max_h / raw_h)
        img = img.resize((new_w, max_h), Image.LANCZOS)

    img.save(out_path)
    print(f"Grid screenshot saved to {out_path} ({dw}x{dh}pt, grid every {grid_spacing}pt)")


def info():
    dev = get_booted_device()
    print(f"Device: {dev['name']}")
    print(f"UDID:   {dev['udid']}")
    print(f"Points: {dev['w']}x{dev['h']}")


# -- CLI -----------------------------------------------------------------------

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    cmd = sys.argv[1]
    # Lifecycle commands
    if cmd == "list_devices":
        list_devices()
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
        s = sys.argv[3] if len(sys.argv) >= 4 else None
        build(d, s)
    elif cmd == "install" and len(sys.argv) >= 3:
        install_app(sys.argv[2])
    elif cmd == "launch" and len(sys.argv) >= 3:
        launch_app(sys.argv[2])
    elif cmd == "terminate" and len(sys.argv) >= 3:
        terminate_app(sys.argv[2])
    elif cmd == "uninstall" and len(sys.argv) >= 3:
        uninstall_app(sys.argv[2])
    elif cmd == "run":
        d = sys.argv[2] if len(sys.argv) >= 3 else None
        s = sys.argv[3] if len(sys.argv) >= 4 else None
        run(d, s)
    # Interaction commands
    elif cmd == "tap" and len(sys.argv) >= 4:
        tap(float(sys.argv[2]), float(sys.argv[3]))
    elif cmd == "long_press" and len(sys.argv) >= 4:
        dur = float(sys.argv[4]) if len(sys.argv) >= 5 else 2.0
        long_press(float(sys.argv[2]), float(sys.argv[3]), dur)
    elif cmd == "swipe_back":
        swipe_back()
    elif cmd == "swipe_up":
        swipe_up()
    elif cmd == "swipe_down":
        swipe_down()
    elif cmd == "screenshot":
        path = sys.argv[2] if len(sys.argv) >= 3 else "/tmp/sim_screenshot.png"
        screenshot(path)
    elif cmd == "info":
        info()
    elif cmd == "type" and len(sys.argv) >= 3:
        type_text(" ".join(sys.argv[2:]))
    else:
        print(__doc__)
        sys.exit(1)
