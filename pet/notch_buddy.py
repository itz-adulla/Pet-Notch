"""Always-on-top transparent Win32 GDI+ pet buddy beside the Fenn notch."""

import ctypes
from ctypes import wintypes
import threading
import time

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
gdiplus = ctypes.windll.gdiplus
kernel32 = ctypes.windll.kernel32

# Win32 constants
WS_POPUP = 0x80000000
WS_VISIBLE = 0x10000000
WS_EX_LAYERED = 0x00080000
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000

WM_DESTROY = 0x0002
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_MOUSEMOVE = 0x0200
WM_RBUTTONUP = 0x0205
WM_TIMER = 0x0113
WM_APP_STOP = 0x8001

PM_REMOVE = 0x0001
ULW_ALPHA = 0x00000002
AC_SRC_OVER = 0x00
AC_SRC_ALPHA = 0x01
SWP_NOSIZE = 0x0001
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
HWND_TOPMOST = -1
SM_CXSCREEN = 0
IDC_HAND = 32649

# 64-bit safe ctypes signatures
LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class SIZE(ctypes.Structure):
    _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [
        ("BlendOp", ctypes.c_ubyte),
        ("BlendFlags", ctypes.c_ubyte),
        ("SourceConstantAlpha", ctypes.c_ubyte),
        ("AlphaFormat", ctypes.c_ubyte),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", ctypes.c_long),
        ("biHeight", ctypes.c_long),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", ctypes.c_long),
        ("biYPelsPerMeter", ctypes.c_long),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HICON),
    ]


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", wintypes.UINT),
        ("wParam", wintypes.WPARAM),
        ("lParam", wintypes.LPARAM),
        ("time", wintypes.DWORD),
        ("pt", POINT),
    ]


class GdiplusStartupInput(ctypes.Structure):
    _fields_ = [
        ("GdiplusVersion", wintypes.UINT),
        ("DebugEventCallback", ctypes.c_void_p),
        ("SuppressBackgroundCodecs", wintypes.BOOL),
        ("SuppressExternalCodecs", wintypes.BOOL),
    ]


class PointF(ctypes.Structure):
    _fields_ = [("X", ctypes.c_float), ("Y", ctypes.c_float)]


class RectF(ctypes.Structure):
    _fields_ = [("X", ctypes.c_float), ("Y", ctypes.c_float), ("Width", ctypes.c_float), ("Height", ctypes.c_float)]


def _setup_signatures():
    user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.DefWindowProcW.restype = LRESULT
    user32.CreateWindowExW.restype = wintypes.HWND
    user32.CreateWindowExW.argtypes = [
        wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p,
    ]
    user32.UpdateLayeredWindow.argtypes = [
        wintypes.HWND, wintypes.HDC, ctypes.POINTER(POINT), ctypes.POINTER(SIZE),
        wintypes.HDC, ctypes.POINTER(POINT), wintypes.COLORREF,
        ctypes.POINTER(BLENDFUNCTION), wintypes.DWORD,
    ]
    user32.UpdateLayeredWindow.restype = wintypes.BOOL
    user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
    user32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
    user32.SetCapture.argtypes = [wintypes.HWND]
    user32.ReleaseCapture.argtypes = []
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.DestroyWindow.argtypes = [wintypes.HWND]

    gdi32.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.POINTER(BITMAPINFOHEADER), wintypes.UINT, ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD]
    gdi32.CreateDIBSection.restype = wintypes.HBITMAP
    gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
    gdi32.CreateCompatibleDC.restype = wintypes.HDC
    gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HANDLE]
    gdi32.SelectObject.restype = wintypes.HANDLE
    gdi32.DeleteDC.argtypes = [wintypes.HDC]
    gdi32.DeleteObject.argtypes = [wintypes.HANDLE]

    gdiplus.GdiplusStartup.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(GdiplusStartupInput), ctypes.c_void_p]
    gdiplus.GdiplusShutdown.argtypes = [ctypes.c_void_p]
    gdiplus.GdipCreateFromHDC.argtypes = [wintypes.HDC, ctypes.POINTER(ctypes.c_void_p)]
    gdiplus.GdipDeleteGraphics.argtypes = [ctypes.c_void_p]
    gdiplus.GdipSetSmoothingMode.argtypes = [ctypes.c_void_p, ctypes.c_int]
    gdiplus.GdipGraphicsClear.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    gdiplus.GdipCreateSolidFill.argtypes = [ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)]
    gdiplus.GdipDeleteBrush.argtypes = [ctypes.c_void_p]
    gdiplus.GdipCreatePen1.argtypes = [ctypes.c_uint32, ctypes.c_float, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)]
    gdiplus.GdipDeletePen.argtypes = [ctypes.c_void_p]
    gdiplus.GdipSetPenStartCap.argtypes = [ctypes.c_void_p, ctypes.c_int]
    gdiplus.GdipSetPenEndCap.argtypes = [ctypes.c_void_p, ctypes.c_int]
    gdiplus.GdipSetPenLineJoin.argtypes = [ctypes.c_void_p, ctypes.c_int]
    gdiplus.GdipFillEllipse.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
    gdiplus.GdipDrawEllipse.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
    gdiplus.GdipFillRectangle.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
    gdiplus.GdipDrawRectangle.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
    gdiplus.GdipFillPolygon.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(PointF), ctypes.c_int, ctypes.c_int]
    gdiplus.GdipDrawLines.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(PointF), ctypes.c_int]
    gdiplus.GdipDrawArc.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
    gdiplus.GdipCreateFontFamilyFromName.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
    gdiplus.GdipDeleteFontFamily.argtypes = [ctypes.c_void_p]
    gdiplus.GdipCreateFont.argtypes = [ctypes.c_void_p, ctypes.c_float, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)]
    gdiplus.GdipDeleteFont.argtypes = [ctypes.c_void_p]
    gdiplus.GdipDrawString.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(RectF), ctypes.c_void_p, ctypes.c_void_p]


_setup_signatures()


def _argb(hex_col):
    if not hex_col or not isinstance(hex_col, str):
        return 0xFFFFFFFF
    h = hex_col.lstrip("#")
    if len(h) == 6:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return (0xFF << 24) | (r << 16) | (g << 8) | b
    if len(h) == 8:
        r, g, b, a = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16)
        return (a << 24) | (r << 16) | (g << 8) | b
    return 0xFFFFFFFF


class NotchBuddyOverlay:
    """Floating transparent interactive pet sitting right beside the Fenn notch."""

    def __init__(self, width=64, height=46, on_click=None, on_right_click=None, on_move=None):
        self.w = int(width)
        self.h = int(height)
        self.on_click = on_click
        self.on_right_click = on_right_click
        self.on_move = on_move

        sw = user32.GetSystemMetrics(SM_CXSCREEN) or 1920
        self.x = sw // 2 + 132
        self.y = 4

        self._lock = threading.Lock()
        self._shapes = []
        self._dirty = False
        self._visible = False
        self._want_visible = True
        self._stop = False
        self._hwnd = None
        self._thread = None
        self._dragging = False
        self._drag_moved = False
        self._drag_start_cursor = (0, 0)
        self._drag_start_win = (0, 0)

    def set_position(self, x, y):
        if x is None or y is None:
            return
        self.x = int(x)
        self.y = int(y)
        if self._hwnd:
            user32.SetWindowPos(self._hwnd, HWND_TOPMOST, self.x, self.y, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE)

    def set_visible(self, visible):
        self._want_visible = bool(visible)

    def update_shapes(self, shapes):
        with self._lock:
            self._shapes = list(shapes or [])
            self._dirty = True

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop = False
        self._thread = threading.Thread(target=self._run, name="NotchBuddyOverlay", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop = True
        if self._hwnd:
            try:
                user32.PostMessageW(self._hwnd, WM_APP_STOP, 0, 0)
            except Exception:
                pass
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)

    def _paint(self, hwnd, mem_dc, font_fam):
        with self._lock:
            shapes = list(self._shapes)
            self._dirty = False

        g = ctypes.c_void_p()
        if gdiplus.GdipCreateFromHDC(mem_dc, ctypes.byref(g)) != 0:
            return
        try:
            gdiplus.GdipSetSmoothingMode(g, 4)  # SmoothingModeAntiAlias
            # Nearly invisible 1% alpha background so mouse hits work reliably anywhere in box
            gdiplus.GdipGraphicsClear(g, 0x02000000)

            for sh in shapes:
                k = sh.get("type")
                if k == "circle":
                    cx, cy, r = float(sh["x"]), float(sh["y"]), float(sh["r"])
                    if sh.get("fill"):
                        br = ctypes.c_void_p()
                        gdiplus.GdipCreateSolidFill(_argb(sh["fill"]), ctypes.byref(br))
                        gdiplus.GdipFillEllipse(g, br, cx - r, cy - r, r * 2.0, r * 2.0)
                        gdiplus.GdipDeleteBrush(br)
                    if sh.get("stroke"):
                        pen = ctypes.c_void_p()
                        gdiplus.GdipCreatePen1(_argb(sh["stroke"]), max(0.75, float(sh.get("width", 1.0))), 2, ctypes.byref(pen))
                        gdiplus.GdipDrawEllipse(g, pen, cx - r, cy - r, r * 2.0, r * 2.0)
                        gdiplus.GdipDeletePen(pen)
                elif k == "rect":
                    rx, ry, rw, rh = float(sh["x"]), float(sh["y"]), float(sh["w"]), float(sh["h"])
                    if sh.get("fill"):
                        br = ctypes.c_void_p()
                        gdiplus.GdipCreateSolidFill(_argb(sh["fill"]), ctypes.byref(br))
                        gdiplus.GdipFillRectangle(g, br, rx, ry, rw, rh)
                        gdiplus.GdipDeleteBrush(br)
                    if sh.get("stroke"):
                        pen = ctypes.c_void_p()
                        gdiplus.GdipCreatePen1(_argb(sh["stroke"]), max(0.75, float(sh.get("width", 1.0))), 2, ctypes.byref(pen))
                        gdiplus.GdipDrawRectangle(g, pen, rx, ry, rw, rh)
                        gdiplus.GdipDeletePen(pen)
                elif k == "polygon":
                    pts = sh.get("points") or []
                    if len(pts) >= 3 and sh.get("fill"):
                        arr = (PointF * len(pts))(*(PointF(float(p[0]), float(p[1])) for p in pts))
                        br = ctypes.c_void_p()
                        gdiplus.GdipCreateSolidFill(_argb(sh["fill"]), ctypes.byref(br))
                        gdiplus.GdipFillPolygon(g, br, arr, len(pts), 0)
                        gdiplus.GdipDeleteBrush(br)
                elif k == "line":
                    pts = list(sh.get("points") or [])
                    if sh.get("closed") and len(pts) >= 2:
                        pts.append(pts[0])
                    if len(pts) >= 2:
                        arr = (PointF * len(pts))(*(PointF(float(p[0]), float(p[1])) for p in pts))
                        pen = ctypes.c_void_p()
                        gdiplus.GdipCreatePen1(_argb(sh.get("color", "#FFFFFF")), max(0.75, float(sh.get("width", 1.0))), 2, ctypes.byref(pen))
                        gdiplus.GdipSetPenStartCap(pen, 2)
                        gdiplus.GdipSetPenEndCap(pen, 2)
                        gdiplus.GdipSetPenLineJoin(pen, 2)
                        gdiplus.GdipDrawLines(g, pen, arr, len(pts))
                        gdiplus.GdipDeletePen(pen)
                elif k == "arc":
                    cx, cy, r = float(sh["x"]), float(sh["y"]), float(sh["r"])
                    if r > 0.1:
                        start = float(sh.get("start", 0.0)) - 90.0
                        sweep = float(sh.get("end", 180.0)) - float(sh.get("start", 0.0))
                        pen = ctypes.c_void_p()
                        gdiplus.GdipCreatePen1(_argb(sh.get("color", "#FFFFFF")), max(0.75, float(sh.get("width", 1.0))), 2, ctypes.byref(pen))
                        gdiplus.GdipSetPenStartCap(pen, 2)
                        gdiplus.GdipSetPenEndCap(pen, 2)
                        gdiplus.GdipDrawArc(g, pen, cx - r, cy - r, r * 2.0, r * 2.0, start, sweep)
                        gdiplus.GdipDeletePen(pen)
                elif k == "text" and font_fam:
                    txt = str(sh.get("text", ""))
                    if txt:
                        f_sz = max(7.0, float(sh.get("size", 9.0)))
                        fnt = ctypes.c_void_p()
                        br = ctypes.c_void_p()
                        gdiplus.GdipCreateFont(font_fam, f_sz, 1 if sh.get("bold") else 0, 2, ctypes.byref(fnt))
                        gdiplus.GdipCreateSolidFill(_argb(sh.get("color", "#FFFFFF")), ctypes.byref(br))
                        rf = RectF(float(sh["x"]) - f_sz * 0.6, float(sh["y"]) - f_sz * 0.6, f_sz * len(txt) * 1.4 + 4.0, f_sz * 1.6)
                        gdiplus.GdipDrawString(g, txt, -1, fnt, ctypes.byref(rf), None, br)
                        gdiplus.GdipDeleteBrush(br)
                        gdiplus.GdipDeleteFont(fnt)
        finally:
            gdiplus.GdipDeleteGraphics(g)

        pt_dst = POINT(self.x, self.y)
        pt_src = POINT(0, 0)
        sz = SIZE(self.w, self.h)
        blend = BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
        user32.UpdateLayeredWindow(hwnd, 0, ctypes.byref(pt_dst), ctypes.byref(sz), mem_dc, ctypes.byref(pt_src), 0, ctypes.byref(blend), ULW_ALPHA)

    def _run(self):
        gp_token = ctypes.c_void_p()
        gp_in = GdiplusStartupInput(1, None, False, False)
        if gdiplus.GdiplusStartup(ctypes.byref(gp_token), ctypes.byref(gp_in), None) != 0:
            return

        font_fam = ctypes.c_void_p()
        gdiplus.GdipCreateFontFamilyFromName("Segoe UI", None, ctypes.byref(font_fam))

        hinst = kernel32.GetModuleHandleW(None)
        cls_name = f"FennNotchPetBuddy_{id(self)}"

        def wnd_proc(hwnd, msg_id, wparam, lparam):
            if msg_id == WM_LBUTTONDOWN:
                pt = POINT()
                user32.GetCursorPos(ctypes.byref(pt))
                self._dragging = True
                self._drag_moved = False
                self._drag_start_cursor = (pt.x, pt.y)
                self._drag_start_win = (self.x, self.y)
                user32.SetCapture(hwnd)
                return 0
            if msg_id == WM_MOUSEMOVE and self._dragging:
                pt = POINT()
                user32.GetCursorPos(ctypes.byref(pt))
                dx = pt.x - self._drag_start_cursor[0]
                dy = pt.y - self._drag_start_cursor[1]
                if abs(dx) > 4 or abs(dy) > 4:
                    self._drag_moved = True
                if self._drag_moved:
                    self.x = self._drag_start_win[0] + dx
                    self.y = self._drag_start_win[1] + dy
                    user32.SetWindowPos(hwnd, HWND_TOPMOST, self.x, self.y, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE)
                return 0
            if msg_id == WM_LBUTTONUP and self._dragging:
                self._dragging = False
                user32.ReleaseCapture()
                if self._drag_moved:
                    if self.on_move:
                        self.on_move(self.x, self.y)
                elif self.on_click:
                    self.on_click()
                return 0
            if msg_id == WM_RBUTTONUP:
                if self.on_right_click:
                    self.on_right_click()
                return 0
            if msg_id == WM_APP_STOP:
                user32.DestroyWindow(hwnd)
                return 0
            return user32.DefWindowProcW(hwnd, msg_id, wparam, lparam)

        proc_ref = WNDPROC(wnd_proc)
        wc = WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc.lpfnWndProc = proc_ref
        wc.hInstance = hinst
        wc.hCursor = user32.LoadCursorW(None, ctypes.c_void_p(IDC_HAND))
        wc.lpszClassName = cls_name
        user32.RegisterClassExW(ctypes.byref(wc))

        ex_style = WS_EX_LAYERED | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
        hwnd = user32.CreateWindowExW(
            ex_style, cls_name, "NotchPetBuddy", WS_POPUP | WS_VISIBLE,
            self.x, self.y, self.w, self.h, None, None, hinst, None,
        )
        self._hwnd = hwnd
        self._visible = True

        scr_dc = user32.GetDC(None)
        mem_dc = gdi32.CreateCompatibleDC(scr_dc)
        bmi = BITMAPINFOHEADER()
        bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.biWidth = self.w
        bmi.biHeight = -self.h
        bmi.biPlanes = 1
        bmi.biBitCount = 32
        bmi.biCompression = 0
        bits = ctypes.c_void_p()
        hbmp = gdi32.CreateDIBSection(mem_dc, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
        old_bmp = gdi32.SelectObject(mem_dc, hbmp)
        user32.ReleaseDC(None, scr_dc)

        msg = MSG()
        last_top_check = 0.0
        try:
            while not self._stop:
                while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, PM_REMOVE):
                    user32.TranslateMessage(ctypes.byref(msg))
                    user32.DispatchMessageW(ctypes.byref(msg))

                if self._want_visible != self._visible:
                    self._visible = self._want_visible
                    user32.ShowWindow(hwnd, 5 if self._visible else 0)
                    if self._visible:
                        self._dirty = True

                if self._visible and self._dirty:
                    self._paint(hwnd, mem_dc, font_fam)

                now = time.monotonic()
                if self._visible and now - last_top_check >= 2.0:
                    last_top_check = now
                    user32.SetWindowPos(hwnd, HWND_TOPMOST, self.x, self.y, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE)

                time.sleep(0.025)
        finally:
            gdi32.SelectObject(mem_dc, old_bmp)
            gdi32.DeleteObject(hbmp)
            gdi32.DeleteDC(mem_dc)
            if font_fam:
                gdiplus.GdipDeleteFontFamily(font_fam)
            gdiplus.GdiplusShutdown(gp_token)
            self._hwnd = None
