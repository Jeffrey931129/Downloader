import clr
import settings

clr.AddReference("System.Drawing")
clr.AddReference("System.Windows.Forms")

from System.Drawing import Rectangle
from System.Windows.Forms import FormStartPosition, FormWindowState, Screen

TITLE_BAR_HEIGHT = 32
MIN_VISIBLE_WIDTH = 100


def is_reachable(bounds):
    title_bar = Rectangle(bounds.X, bounds.Y, bounds.Width, TITLE_BAR_HEIGHT)
    visible_parts = [Rectangle.Intersect(title_bar, screen.WorkingArea) for screen in Screen.AllScreens]
    return any(part.Width >= MIN_VISIBLE_WIDTH and part.Height == TITLE_BAR_HEIGHT for part in visible_parts)


def load_bounds():
    try:
        saved = settings.load()["window"]
        bounds = Rectangle(*(int(saved[key]) for key in ("x", "y", "width", "height")))
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    return bounds if is_reachable(bounds) else None


def centered_bounds(size):
    area = Screen.PrimaryScreen.WorkingArea
    height = min(size.Height, area.Height)
    return Rectangle(area.X + (area.Width - size.Width) // 2, area.Y + (area.Height - height) // 2, size.Width, height)


def restore(window):
    form = window.native
    form.StartPosition = FormStartPosition.Manual
    form.Bounds = load_bounds() or centered_bounds(form.Size)


def save(window):
    form = window.native
    bounds = form.Bounds if form.WindowState == FormWindowState.Normal else form.RestoreBounds
    settings.save(window={"x": bounds.X, "y": bounds.Y, "width": bounds.Width, "height": bounds.Height})
