from core.errors import DomainError

from domain import replays


def run(conn,kind,payload):
    if kind!=replays.TASK:
        raise DomainError(422,"Unknown pull rehearsal task")
    return replays.execute(conn,payload["replay_id"],payload.get("precision_revision"))
