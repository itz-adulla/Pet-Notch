"""Windows media session reader via winrt/winsdk with graceful fallback."""

import asyncio

try:
    from winrt.windows.media.control import (  # type: ignore
        GlobalSystemMediaTransportControlsSessionManager as _SessionMgr,
        GlobalSystemMediaTransportControlsSessionPlaybackStatus as _PlaybackStatus,
    )
    _BACKEND = "winrt"
except ImportError:
    try:
        from winsdk.windows.media.control import (  # type: ignore
            GlobalSystemMediaTransportControlsSessionManager as _SessionMgr,
            GlobalSystemMediaTransportControlsSessionPlaybackStatus as _PlaybackStatus,
        )
        _BACKEND = "winsdk"
    except ImportError:
        _SessionMgr = None
        _PlaybackStatus = None
        _BACKEND = "none"


class MediaSessionReader:
    """Reads Windows GlobalSystemMediaTransportControlsSessionManager safely."""

    def __init__(self):
        self._loop = None
        self._mgr = None
        self.backend = _BACKEND

    def _ensure_loop(self):
        if self._loop is None:
            self._loop = asyncio.new_event_loop()
        return self._loop

    async def _poll_async(self):
        if self._mgr is None:
            self._mgr = await _SessionMgr.request_async()
        session = self._mgr.get_current_session()
        if session is None:
            return {"playing": False, "title": "", "artist": "", "backend": self.backend}
        pb = session.get_playback_info()
        playing = pb is not None and pb.playback_status == _PlaybackStatus.PLAYING
        title = ""
        artist = ""
        if playing:
            try:
                props = await session.try_get_media_properties_async()
                if props is not None:
                    title = str(props.title or "")
                    artist = str(props.artist or "")
            except Exception:
                pass
        return {"playing": bool(playing), "title": title, "artist": artist, "backend": self.backend}

    def read(self):
        """Returns {playing: bool, title: str, artist: str, backend: str}."""
        if _SessionMgr is None:
            return {"playing": False, "title": "", "artist": "", "backend": "none"}
        try:
            loop = self._ensure_loop()
            return loop.run_until_complete(self._poll_async())
        except Exception:
            self._mgr = None
            return {"playing": False, "title": "", "artist": "", "backend": self.backend}

    def close(self):
        if self._loop is not None:
            try:
                self._loop.close()
            except Exception:
                pass
            self._loop = None
