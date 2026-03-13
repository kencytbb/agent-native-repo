---
name: android-sim-setup
description: "Scan Kotlin/Compose and XML layout files for elements missing accessibility metadata (testTag, contentDescription) and add them. Run before emulator testing or after adding new screens."
user-invocable: true
allowed-tools:
  - Read
  - Edit
  - Grep
  - Glob
  - Bash(python3 *)
  - Bash(adb *)
  - Bash(which *)
  - Bash(pip3 *)
  - Bash(brew *)
  - Bash(./gradlew *)
  - Bash(emulator *)
---

# Accessibility Setup for Android Emulator Testing

This skill does two things:
1. **One-time environment setup** -- installs tools and verifies emulator connectivity
2. **Codebase scan** -- finds Kotlin/Compose and XML layout elements that are invisible or indistinguishable in `uiautomator dump` and adds accessibility metadata

---

## Phase 0: Prerequisites (One-Time Setup)

### 1. Install dependencies

```bash
pip3 install Pillow
which adb >/dev/null 2>&1 || brew install --cask android-platform-tools
```

### 2. Verify emulator is running

```bash
adb devices
# Should show at least one "emulator-XXXX device" line

# If no emulator, start one:
emulator -list-avds
emulator -avd <avd_name> &
adb wait-for-device
```

### 3. Verify sim_helper.py

```bash
SH=$(find ~/.claude/skills/android-sim -name "sim_helper.py" 2>/dev/null | head -1)
[ -z "$SH" ] && SH=$(find . -path "*/skills/android-sim/sim_helper.py" 2>/dev/null | head -1)
python3 "$SH" info
```

---

## Phase 1: Codebase Scan

`uiautomator dump` is the primary way to find UI elements for emulator testing. Elements need `text`, `content-desc`, or `resource-id` to be findable. This phase scans the codebase and adds missing metadata.

## How uiautomator Maps to Code

### Jetpack Compose

| Compose Code | UI Dump Field | Findable? | Purpose |
|---|---|---|---|
| `Modifier.testTag("login-btn")` | `resource-id` | **YES** | Primary ID for testing |
| `Modifier.semantics { contentDescription = "Login" }` | `content-desc` | **YES** | Accessibility + testing |
| `Text("Login")` | `text` | **YES** | Already works |
| `Icon(Icons.Default.Add, contentDescription = "Add")` | `content-desc` | **YES** | Already works |
| `Icon(Icons.Default.Add, contentDescription = null)` | nothing | **NO** | Needs fix |
| `Modifier.clickable { }` with no text children | nothing identifiable | **NO** | Needs testTag |

### XML Layouts

| XML Code | UI Dump Field | Findable? |
|---|---|---|
| `android:id="@+id/login_btn"` | `resource-id` (as `com.pkg:id/login_btn`) | **YES** |
| `android:text="Login"` | `text` | **YES** |
| `android:contentDescription="Login"` | `content-desc` | **YES** |
| `ImageView` with no `contentDescription` | nothing useful | **NO** |

**Key takeaway:** For Compose, `Modifier.testTag()` is the primary way to make elements findable. For XML layouts, `android:id` usually suffices, but `contentDescription` is needed for images/icons.

---

## What to Scan For

### Tier 1: INVISIBLE -- Not findable in uiautomator

| Pattern | Language | Grep Pattern | Fix |
|---------|----------|-------------|-----|
| Icon with null contentDescription | Compose | `contentDescription = null` | Set to descriptive string |
| IconButton with no semantics | Compose | `IconButton(` | Add `Modifier.testTag()` and `contentDescription` |
| Image with no contentDescription | Compose | `Image(` without `contentDescription` | Add `contentDescription` parameter |
| Custom clickable with no text | Compose | `Modifier.clickable` or `.clickable(` | Add `Modifier.testTag()` |
| ImageView with no contentDescription | XML | `<ImageView` | Add `android:contentDescription` |
| ImageButton with no contentDescription | XML | `<ImageButton` | Add `android:contentDescription` |
| Custom View with no id | XML | Views with `android:clickable="true"` but no `android:id` | Add `android:id` |

### Tier 2: INDISTINGUISHABLE -- In tree but can't tell them apart

| Pattern | Problem | Fix |
|---------|---------|-----|
| Multiple similar Buttons in Compose | Same class, no distinguishing attribute | Add `Modifier.testTag()` |
| Multiple TextFields in Compose | All show as EditText | Add `Modifier.testTag()` to each |
| RecyclerView/LazyColumn items | Repeated identical structure | Add dynamic testTag with index/id |
| BottomNavigation items | May be indistinguishable | Ensure each has unique `contentDescription` |

### Tier 3: SOMETIMES MISSING

| Pattern | Grep Pattern | Fix |
|---------|-------------|-----|
| Dialog content | `Dialog(` or `AlertDialog(` | Add `Modifier.testTag()` on root |
| BottomSheet content | `BottomSheet` or `ModalBottomSheet` | Add `Modifier.testTag()` on root |
| DropdownMenu items | `DropdownMenuItem` | Add `Modifier.testTag()` on each item |

### DO NOT TOUCH -- Already works

| Pattern | Why it's fine |
|---------|--------------|
| `Button(onClick = ...) { Text("Save") }` | Text becomes `text` field |
| `Text("Hello")` | Visible as text |
| `TextField(value, onValueChange, label = { Text("Email") })` | Label becomes text |
| XML elements with `android:id` | Already have `resource-id` |

---

## Workflow

### Step 1: Detect project type

```bash
# Jetpack Compose?
Grep "setContent" in **/*.kt
Grep "@Composable" in **/*.kt

# XML layouts?
Glob **/res/layout/**/*.xml
```

### Step 2: Find all relevant source files

```
# Compose
Glob **/*.kt (excluding test/, build/, .gradle/)

# XML layouts
Glob **/res/layout/**/*.xml
```

### Step 3: Search for each pattern

For each pattern in the tables above, run Grep. For each match, Read the file and check context.

**Skip check:** Look within 3 lines for existing `testTag(`, `contentDescription`, or `android:contentDescription`. If found, skip.

### Step 4: Add modifiers

#### Compose: Icon with null contentDescription

```kotlin
// Before:
Icon(Icons.Default.Delete, contentDescription = null)

// After:
Icon(Icons.Default.Delete, contentDescription = "Delete")
```

#### Compose: IconButton with no testTag

```kotlin
// Before:
IconButton(onClick = { onDelete() }) {
    Icon(Icons.Default.Delete, contentDescription = "Delete")
}

// After:
IconButton(
    onClick = { onDelete() },
    modifier = Modifier.testTag("delete-button")
) {
    Icon(Icons.Default.Delete, contentDescription = "Delete")
}
```

If the IconButton already has a `modifier` parameter, chain `.testTag()`:
```kotlin
// Before:
IconButton(onClick = { }, modifier = Modifier.padding(8.dp)) { ... }

// After:
IconButton(onClick = { }, modifier = Modifier.padding(8.dp).testTag("delete-button")) { ... }
```

#### Compose: Multiple TextFields

```kotlin
// Before:
TextField(value = email, onValueChange = { email = it }, label = { Text("Email") })
TextField(value = password, onValueChange = { password = it }, label = { Text("Password") })

// After:
TextField(
    value = email, onValueChange = { email = it },
    label = { Text("Email") },
    modifier = Modifier.testTag("email-field")
)
TextField(
    value = password, onValueChange = { password = it },
    label = { Text("Password") },
    modifier = Modifier.testTag("password-field")
)
```

#### Compose: Custom clickable without text

```kotlin
// Before:
Box(modifier = Modifier.clickable { onProfileTap() }) {
    AsyncImage(model = avatarUrl, contentDescription = null)
}

// After:
Box(modifier = Modifier
    .clickable { onProfileTap() }
    .testTag("profile-avatar")
    .semantics { contentDescription = "Profile avatar" }
) {
    AsyncImage(model = avatarUrl, contentDescription = "Profile avatar")
}
```

#### Compose: Dialog/BottomSheet root

```kotlin
// Before:
Dialog(onDismissRequest = { }) {
    Surface { ... }
}

// After:
Dialog(onDismissRequest = { }) {
    Surface(modifier = Modifier.testTag("confirm-dialog")) { ... }
}
```

#### Compose: BottomNavigation items

```kotlin
// Before:
NavigationBarItem(
    icon = { Icon(Icons.Default.Home, contentDescription = null) },
    label = { Text("Home") },
    selected = ..., onClick = ...
)

// After:
NavigationBarItem(
    icon = { Icon(Icons.Default.Home, contentDescription = "Home") },
    label = { Text("Home") },
    selected = ..., onClick = ...,
    modifier = Modifier.testTag("nav-home")
)
```

#### XML: ImageView / ImageButton without contentDescription

```xml
<!-- Before: -->
<ImageView
    android:layout_width="24dp"
    android:layout_height="24dp"
    android:src="@drawable/ic_settings" />

<!-- After: -->
<ImageView
    android:layout_width="24dp"
    android:layout_height="24dp"
    android:src="@drawable/ic_settings"
    android:contentDescription="@string/settings" />
```

For decorative images that should be ignored by accessibility:
```xml
android:importantForAccessibility="no"
```

### Step 5: Detect LazyColumn/RecyclerView with interactive items (WARN ONLY)

Search for `LazyColumn`, `LazyRow`, `items(`, `itemsIndexed(` blocks containing `Button`, `IconButton`, `clickable`, `Card(modifier = Modifier.clickable`.

**Do NOT auto-fix.** Report them:
```
LazyColumn with interactive items (needs dynamic testTag):
  - TaskListScreen.kt:45 -- Card inside items(tasks)
    Suggestion: Modifier.testTag("task-card-${task.id}")
  - ChatScreen.kt:112 -- Row.clickable inside items(messages)
    Suggestion: Modifier.testTag("message-${message.id}")
```

### Step 6: Check for duplicate testTags

After adding, Grep the entire project for `testTag("` and `android:id="@+id/`. Check for duplicates across files.

Same tag in the same file is OK (if/else branches). Same tag in different files is a **warning**.

### Step 7: Verify import

Ensure files using `testTag` have the import:
```kotlin
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
// or for newer Compose:
import androidx.compose.ui.Modifier
```

If using `semantics { contentDescription = ... }`:
```kotlin
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
```

### Step 8: Report summary

```
Added modifiers (N total):
  Tier 1 (invisible):
    - LoginScreen.kt: contentDescription "Delete" on Icon (was null)
    - LoginScreen.kt: testTag "toggle-password-button" on IconButton
    - SettingsScreen.kt: contentDescription "Settings" on ImageView
  Tier 2 (indistinguishable):
    - LoginScreen.kt: testTag "email-field", "password-field" on TextFields
    - MainScreen.kt: testTag "nav-home", "nav-profile" on NavigationBarItems
  Tier 3 (sometimes missing):
    - TaskDetailScreen.kt: testTag "delete-confirm-dialog" on Dialog

Skipped (already has metadata): N elements

LazyColumn/RecyclerView needing dynamic testTags: N locations

Duplicate testTags: N pairs

Missing imports added: N files
```

---

## Naming Convention Reference

| Element Type | testTag Suffix | Example |
|---|---|---|
| Button / IconButton | `-button` | `"delete-button"` |
| TextField | `-field` | `"email-field"` |
| Navigation item | `nav-` prefix | `"nav-home"` |
| Dialog root | `-dialog` | `"confirm-dialog"` |
| BottomSheet root | `-sheet` | `"filter-sheet"` |
| Card / List item | `-card` or `-item` | `"task-card-${id}"` |
| FAB | `-fab` | `"add-task-fab"` |
| Dropdown item | `-menu-item` | `"sort-date-menu-item"` |
| Tab | `-tab` | `"profile-tab"` |
| Switch / Toggle | `-toggle` | `"notifications-toggle"` |

## Important Rules

1. **Never remove existing testTag or contentDescription** -- only add new ones
2. **Never modify existing contentDescription values** -- someone set them deliberately
3. **For icons, contentDescription is critical** -- it serves both accessibility AND testing
4. **For icon-only buttons, always add BOTH testTag AND contentDescription**
5. **Keep testTags kebab-case** -- `"delete-button"` not `"deleteButton"`
6. **For XML, prefer `@string/` references** for contentDescription (i18n)
7. **Decorative images** get `importantForAccessibility="no"` instead of contentDescription
8. **When chaining Modifier, add `.testTag()` at the end** so it doesn't get overridden
