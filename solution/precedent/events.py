from dataclasses import dataclass

from precedent import session


@dataclass
class Call:
    payload: dict
    root: str
    data: str

    @property
    def event(self):
        return self.payload.get("hook_event_name", "")

    @property
    def session_id(self):
        return str(self.payload.get("session_id", ""))


def session_start(call):
    session.sweep(call.data)


def session_end(call):
    session.remove(call.data, call.session_id)


HANDLERS = {"SessionStart": session_start, "SessionEnd": session_end}


def handle(call):
    handler = HANDLERS.get(call.event)
    return handler(call) if handler else None


def on_error(call):
    return None
