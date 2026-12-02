from core.errors import DomainError


def get(conn,key):
    row=conn.execute("SELECT * FROM pull_replays WHERE id=%s",(key,)).fetchone()
    if not row:
        raise DomainError(404,"Pull replay not found")
    return row


def by_phase(conn,trial,cycle,phase):
    return conn.execute("SELECT * FROM pull_replays WHERE trial_id=%s AND cycle=%s AND phase=%s",
                        (trial,cycle,phase)).fetchone()
