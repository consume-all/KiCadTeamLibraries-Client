
import datetime as _dt
import json

from ...config.models import LoggerSettings

class Logger:
    def __init__(self, settings: LoggerSettings):
        if not isinstance(settings, LoggerSettings):
            raise ValueError("'settings' must be of type 'LoggerSettings'")
        self._settings = settings
    def _emit(self, level, event, message, ctx):
        ts = _dt.datetime.utcnow().isoformat() + "Z"
        line = {"ts": ts, "msg_type": level, "event": event, "msg": message, "ctx": ctx or {}}
        print(json.dumps(line))

    def info(self, event, message, ctx=None):
        if self._settings.info_enabled and self._settings.enabled:
            self._emit("INFO", event, message, ctx)

    def debug(self, event, message, ctx=None):
        if self._settings.debug_enabled and self._settings.enabled:
            self._emit("DEBUG", event, message, ctx)
        

    def warn(self, event, message, ctx=None):
        if self._settings.warn_enabled and self._settings.enabled:
            self._emit("WARN", event, message, ctx)
        

    def error(self, event, message, ctx=None):
        if self._settings.error_enabled and self._settings.enabled:
            self._emit("ERROR", event, message, ctx)
