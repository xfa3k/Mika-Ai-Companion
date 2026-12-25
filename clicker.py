"""Mika's safe clicking. She finds a button by name, asks, then clicks after 'yes'."""
import ctypes
import re
import time

# never click these, or anything in a window about them
BLOCKED = re.compile(r"(?i)send|delete|remove|erase|format|uninstall|buy|\bpay|order|checkout|"
                     r"purchase|subscri\w* now|bank|password|passcode|otp|upi|wallet|transfer|"
                     r"confirm|submit|publish|\bpost\b|sign ?in|log ?in|install|allow")
ASK = re.compile(r"(?i)\W*(?:(?:hey )?(?:mika|meeka)\W+)?(?:please |can you )?"
                 r"(?:click|press|tap)(?: on)?(?: the)? (.+?)(?: button| link| tab)?\W*$")
YES = re.compile(r"(?i)\W*(?:(?:yes|yeah|yep)(?:\W+(?:please|click(?: it)?|do it|go ahead))?|do it)\W*$")
CLICKABLE = {"ButtonControl", "HyperlinkControl", "MenuItemControl", "TabItemControl",
             "ListItemControl", "CheckBoxControl", "RadioButtonControl", "SplitButtonControl"}
pending = None      # (window number, button name, time asked)


def cancel():
    global pending
    pending = None


def front_window():
    """The top window that is not Mika, the taskbar or the desktop."""
    u = ctypes.windll.user32
    u.GetTopWindow.restype = u.GetWindow.restype = ctypes.c_void_p
    u.GetTopWindow.argtypes = [ctypes.c_void_p]
    u.GetWindow.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    for name in ("IsWindowVisible", "IsIconic"):
        getattr(u, name).argtypes = [ctypes.c_void_p]
    u.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    u.GetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int]
    hwnd = u.GetTopWindow(None)
    while hwnd:
        title = ctypes.create_unicode_buffer(300)
        u.GetWindowTextW(hwnd, title, 300)
        small_tool = u.GetWindowLongW(hwnd, -20) & 0x80       # pop-up helper windows
        if (u.IsWindowVisible(hwnd) and not u.IsIconic(hwnd) and not small_tool
                and title.value not in ("", "Mika", "Program Manager")):
            return hwnd, title.value
        hwnd = u.GetWindow(hwnd, 2)      # the next one down
    return None, ""


def find(uia, hwnd, wanted):
    """Best clickable thing in the window whose name has the words I said."""
    wanted, best, end = wanted.lower(), None, time.time() + 8
    for control, _depth in uia.WalkControl(uia.ControlFromHandle(hwnd), maxDepth=30):
        name = (control.Name or "").strip()
        if (control.ControlTypeName in CLICKABLE and not control.IsOffscreen
                and re.search(r"\b" + re.escape(wanted) + r"\b", name.lower())):
            if name.lower() == wanted:
                return control
            if best is None or len(name) < len(best.Name.strip()):
                best = control
        if time.time() > end:
            break
    return best


def press(uia, hwnd, control):
    for pattern, action in (("InvokePattern", "Invoke"), ("SelectionItemPattern", "Select"),
                            ("TogglePattern", "Toggle")):
        found = control.GetPattern(getattr(uia.PatternId, pattern))
        if found:
            getattr(found, action)()
            return
    uia.ControlFromHandle(hwnd).SetActive()
    control.Click(simulateMove=False)


def command(text):
    """Returns what Mika should say, or None if this is not about clicking."""
    global pending
    waiting, pending = pending, None
    asked = ASK.match(text)
    yes = waiting and YES.match(text) and time.time() - waiting[2] < 30
    if not asked and not yes:
        return None
    try:
        import uiautomation as uia
    except ImportError:
        return "I can't click yet. The clicking add-on is not installed."
    try:
        with uia.UIAutomationInitializerInThread():
            hwnd, title = front_window()
            if not hwnd:
                return "I don't see another window to click in."
            if yes and hwnd != waiting[0]:
                return "The window changed, so I did not click."
            wanted = waiting[1] if yes else asked.group(1)
            if BLOCKED.search(wanted) or BLOCKED.search(title):
                return "I won't click that one. Please do it yourself."
            control = find(uia, hwnd, wanted)
            if not control:
                return f"I can't find {wanted} in the front window."
            name = control.Name.strip()
            if BLOCKED.search(name):
                return "I won't click that one. Please do it yourself."
            if yes:
                if name != waiting[1]:
                    return "The button changed, so I did not click."
                press(uia, hwnd, control)
                return f"Done, I clicked {name[:80]}."
            pending = (hwnd, name, time.time())
            return f"I found {name[:80]}. Should I click it? Say yes."
    except Exception as error:
        print("Click problem:", error)
        return "Something went wrong, so I may not have clicked. Please check."
