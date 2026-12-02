#!/usr/bin/env python3
"""Behaviour of the theme with fake SDDM objects, offscreen, with real key and mouse events.   usage: behaviour.py [theme_dir]
needs PySide6 and the Plasma QML modules the theme depends on."""
import os, pathlib, sys, tempfile, warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software", HOME=tempfile.mkdtemp(),
                  DBUS_SESSION_BUS_ADDRESS="disabled:", DBUS_SYSTEM_BUS_ADDRESS="disabled:", QT_FORCE_STDERR_LOGGING="1")
os.environ.pop("QT_QPA_PLATFORMTHEME", None)
from PySide6.QtCore import QAbstractListModel, QModelIndex, QObject, Property, Signal, Slot, Qt, QUrl, QPoint, QPointF, QRectF, qInstallMessageHandler
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlPropertyMap
from PySide6.QtQuick import QQuickView, QQuickItem
from PySide6.QtTest import QTest

THEME = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent / "theme").resolve()
LOG, FAILS, CHECKS, KEEP = [], [], [0], []
qInstallMessageHandler(lambda t, c, m: LOG.append(m))
app = QGuiApplication([])


class Model(QAbstractListModel):
    def __init__(self, roles, rows):
        super().__init__(); self.roles = roles; self.rows = rows
    def rowCount(self, parent=QModelIndex()): return 0 if parent.isValid() else len(self.rows)
    def roleNames(self): return {Qt.UserRole + 1 + i: n.encode() for i, n in enumerate(self.roles)}
    def data(self, idx, role):
        if idx.isValid(): return self.rows[idx.row()].get(self.roles[role - Qt.UserRole - 1])

class Users(Model):
    def __init__(self, rows, lastIndex, all_):
        super().__init__(["name", "realName", "homeDir", "icon", "needsPassword"], rows); self._i, self._a = lastIndex, all_
    lastUser = Property(str, lambda s: s.rows[s._i]["name"] if s.rows else "", constant=True)
    lastIndex = Property(int, lambda s: s._i, constant=True)
    count = Property(int, lambda s: len(s.rows), constant=True)
    containsAllUsers = Property(bool, lambda s: s._a, constant=True)
    disableAvatarsThreshold = Property(int, lambda s: 7, constant=True)

class Sessions(Model):
    def __init__(self, n, lastIndex):
        super().__init__(["name"], [{"name": f"Session {i}"} for i in range(n)]); self._i = lastIndex
    lastIndex = Property(int, lambda s: s._i, constant=True)

class Sddm(QObject):
    loginFailed = Signal(); loginSucceeded = Signal()
    def __init__(self): super().__init__(); self.calls = []
    canHibernate = Property(bool, lambda s: True, constant=True)
    canSuspend = Property(bool, lambda s: True, constant=True)
    canReboot = Property(bool, lambda s: True, constant=True)
    canPowerOff = Property(bool, lambda s: True, constant=True)
    @Slot(str, str, int)
    def login(self, u, p, i): self.calls.append((u, p, i))
    @Slot()
    def hibernate(self): self.calls.append("hibernate")
    @Slot()
    def suspend(self): self.calls.append("suspend")
    @Slot()
    def reboot(self): self.calls.append("reboot")
    @Slot()
    def powerOff(self): self.calls.append("off")

class Layout(QObject):
    def __init__(self, n): super().__init__(); self.n = n
    longName = Property(str, lambda s: s.n, constant=True)

class Keyboard(QObject):
    changed = Signal()
    def __init__(self, names): super().__init__(); self.l = [Layout(n) for n in names]; self.cur = 0
    layouts = Property("QVariantList", lambda s: s.l, constant=True)
    def _set(self, v): self.cur = v; self.changed.emit()
    currentLayout = Property(int, lambda s: s.cur, _set, notify=changed)


def walk(item):
    yield item
    for c in item.childItems():
        yield from walk(c)


class Greeter:
    def __init__(self, users=3, last=0, all_=True, sessions=2, lastSession=0, layouts=("English",), password=True, names=()):
        LOG.clear()
        rows = [{"name": f"u{i}", "realName": names[i] if names else f"User {i}", "icon": "", "needsPassword": password} for i in range(users)]
        self.users, self.sessions = Users(rows, min(last, max(users - 1, 0)), all_), Sessions(sessions, lastSession)
        self.sddm, self.keyboard = Sddm(), Keyboard(layouts)
        self.config = QQmlPropertyMap()
        for line in (THEME / "theme.conf").read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                self.config.insert(*line.split("=", 1))
        self.config.insert("background", ""); self.config.insert("logo", "")
        self.view = v = QQuickView()
        g = v.engine().globalObject()
        helpers = v.engine().evaluate("({c: function(d, c, s, a) { return a === undefined ? s : s.replace('%1', a) }, n: function(c, s) { return s }})")
        g.setProperty("i18ndc", helpers.property("c")); g.setProperty("i18nc", helpers.property("n"))
        screen = Model(["geometry"], [])
        for name, obj in (("config", self.config), ("userModel", self.users), ("sessionModel", self.sessions),
                          ("sddm", self.sddm), ("keyboard", self.keyboard), ("screenModel", screen)):
            v.rootContext().setContextProperty(name, obj)
        self.keep = screen
        v.setResizeMode(QQuickView.SizeRootObjectToView); v.resize(1920, 1080)
        v.setSource(QUrl.fromLocalFile(str(THEME / "Main.qml")))
        assert v.status() == QQuickView.Ready, [e.toString() for e in v.errors()]
        v.show(); v.requestActivate(); QTest.qWait(900)

    def all(self, kind):
        return [i for i in walk(self.view.rootObject()) if i.metaObject().className().split("_QML")[0] == kind]
    def stack(self): return next(i for i in walk(self.view.rootObject()) if i.property("depth") is not None and i.property("currentItem") is not None)
    def form(self): return self.stack().property("currentItem")
    def password(self): return self.form().property("mainPasswordBox")
    def selected(self): return next(i for i in walk(self.form()) if i.metaObject().className().startswith("UserList")).property("selectedUser")
    def key(self, k, wait=100): QTest.keyClick(self.view, k); QTest.qWait(wait)
    def type(self, text):
        for ch in text: QTest.keyClick(self.view, ch)
        QTest.qWait(100)
    def button(self, label):
        for i in walk(self.form()):
            if i.metaObject().className().startswith("ActionButton") and i.property("text") == label:
                return i
    def click(self, item):
        p = item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint()
        QTest.mouseClick(self.view, Qt.LeftButton, Qt.NoModifier, p); QTest.qWait(1200)
    def close(self):
        # Only warnings from the theme's own files count; offscreen Qt and absent D-Bus are noisy.
        bad = [m for m in LOG if str(THEME) in m and ".qml" in m]
        check("no QML warnings from the theme", not bad, bad[:4])
        self.view.hide(); KEEP.append(self); QTest.qWait(50)   # destroying views lets PySide reuse stale wrappers


def check(what, ok, detail=""):
    CHECKS[0] += 1
    if not ok:
        FAILS.append(what); print("FAIL", what, detail)


def shot(g, name):
    if os.environ.get("SHOTS"):
        g.view.grabWindow().save(str(pathlib.Path(os.environ["SHOTS"]) / name))


# last user preselected, password focused, login carries user, password and session
g = Greeter(users=3, last=1, lastSession=1)
check("last user preselected", g.selected() == "u1")
check("password focused", g.password().property("activeFocus"))
g.type("pw"); g.key(Qt.Key_Return)
check("login arguments", g.sddm.calls == [("u1", "pw", 1)], g.sddm.calls)
check("input locked while logging in", not g.stack().property("enabled"))
g.key(Qt.Key_Return)
check("no double submit", len(g.sddm.calls) == 1, g.sddm.calls)
g.sddm.loginFailed.emit(); QTest.qWait(1500)
check("failure unlocks", g.stack().property("enabled"))
shot(g, "behaviour-login-failed.png")
check("failure message", "Login Failed" in g.form().property("notificationMessage"), g.form().property("notificationMessage"))
check("failure keeps focus and selects the password", g.password().property("activeFocus") and g.password().property("selectedText") == "pw",
      (g.password().property("activeFocus"), g.password().property("selectedText"), g.password().property("text")))
g.type("new"); g.key(Qt.Key_Return)
check("retry replaces the password", g.sddm.calls[-1] == ("u1", "new", 1), g.sddm.calls)
g.close()

# user switching from the keyboard
g = Greeter(users=6)
g.key(Qt.Key_Right, 600); g.key(Qt.Key_Right, 600); g.key(Qt.Key_Left, 600)
check("arrows switch users", g.selected() == "u1")
g.type("x"); g.key(Qt.Key_Return)
check("login as the switched user", g.sddm.calls == [("u1", "x", 0)], g.sddm.calls)
g.close()

for what, kw, expected in (("7 users show the list", dict(users=7), False), ("8 users ask for a name", dict(users=8, last=4), True),
                           ("incomplete list asks for a name", dict(users=3, all_=False), True), ("no users asks for a name", dict(users=0), True)):
    g = Greeter(**kw)
    check(what, g.form().property("showUsernamePrompt") is expected)
    if kw["users"] == 8:
        g.type("pw"); g.key(Qt.Key_Return)
        check("prompt pre-fills the last user", g.sddm.calls == [("u4", "pw", 0)], g.sddm.calls)
    if kw["users"] == 0:
        g.type("bob"); g.key(Qt.Key_Return); g.type("pw"); g.key(Qt.Key_Return)
        check("typed user logs in", g.sddm.calls == [("bob", "pw", 0)], g.sddm.calls)
        check("no Other button without a list", not g.button("Other…").isVisible())
    g.close()

# clicking a user selects it; long unbroken names get break points
g = Greeter(users=3, names=["A", "Maximiliana" * 4, "C"])
delegates = [i for i in g.all("UserDelegate") + [d for d in walk(g.form()) if d.property("userName") is not None and d.property("avatarPath") is not None] if i.property("userName") == "u1"]
check("long name gets break points", delegates and "\u200b" in delegates[0].property("name"))
g.click(delegates[0])
check("click selects the user", g.selected() == "u1", g.selected())
g.close()

# passwordless account
g = Greeter(users=1, password=False)
check("passwordless hides the field", not g.password().isVisible())
g.key(Qt.Key_Return)
check("passwordless login", g.sddm.calls == [("u0", "", 0)], g.sddm.calls)
g.close()

# typed-name page and back, power actions on both pages
g = Greeter(users=3)
for label, call in (("Hibernate", "hibernate"), ("Sleep", "suspend"), ("Restart", "reboot"), ("Shut Down", "off")):
    g.click(g.button(label))
    check("power: " + label, g.sddm.calls[-1:] == [call], g.sddm.calls)
g.click(g.button("Other…"))
check("Other opens the name page", g.stack().property("depth") == 2 and g.form().property("showUsernamePrompt"))
check("name page hides Hibernate and Other", not g.button("Hibernate").isVisible() and not g.button("Other…").isVisible())
shot(g, "behaviour-name-page.png")
g.type("carol"); g.key(Qt.Key_Return); g.type("s"); g.key(Qt.Key_Return)
check("login from the name page", g.sddm.calls[-1] == ("carol", "s", 0), g.sddm.calls)
g.sddm.loginFailed.emit(); QTest.qWait(1500)
check("failure on the name page", g.stack().property("enabled") and g.password().property("activeFocus"), (g.stack().property("enabled"), g.password().property("activeFocus")))
g.click(g.button("List Users"))
check("List Users goes back", g.stack().property("depth") == 1)
g.close()

# sessions and layouts
for what, n, last, want in (("remembered session", 3, 2, 2), ("stale session index", 3, 99, 0), ("no remembered session", 3, -1, 0), ("no sessions", 0, 0, 0)):
    g = Greeter(sessions=n, lastSession=last)
    menu = g.all("SessionMenu")[0]
    check(what, menu.property("currentIndex") == want, menu.property("currentIndex"))
    check(what + ": chooser only with a choice", menu.isVisible() == (n > 1))
    g.close()
g = Greeter(layouts=("English", "Ukrainian"))
check("layout chooser with two layouts", g.all("LayoutMenu")[0].isVisible())
g.close()
g = Greeter()
check("no layout chooser with one layout", not g.all("LayoutMenu")[0].isVisible())
g.close()

print(f"{CHECKS[0]} checks, {len(FAILS)} failed")
sys.exit(1 if FAILS else 0)
