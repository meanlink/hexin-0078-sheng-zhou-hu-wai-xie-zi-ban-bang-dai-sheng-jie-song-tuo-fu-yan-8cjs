from core.errors import DomainError

from domain import assets


def get(conn,key,*,lock=False):
    row=conn.execute("SELECT * FROM board_trials WHERE id=%s"+(" FOR UPDATE" if lock else ""),(key,)).fetchone()
    if not row:
        raise DomainError(404,"Board tying trial not found")
    return row


def open_trial(conn,body,actor):
    kit=assets.get(conn,body.board_id,body.cord_id)
    if kit["state"]!="rack":
        raise DomainError(409,"This particular cord already has a teaching kit")
    return conn.execute("INSERT INTO board_trials(board_id,cord_id,operator_id,trial_code) VALUES (%s,%s,%s,%s)"
                        " RETURNING *",(body.board_id,body.cord_id,actor,body.trial_code)).fetchone()


def detail(conn,key):
    return {**get(conn,key),"replays":conn.execute(
        "SELECT id,cycle,phase,actor_id,predicted_slip FROM pull_replays WHERE trial_id=%s ORDER BY id",(key,),
    ).fetchall(),"kit":conn.execute("SELECT * FROM teaching_kits WHERE trial_id=%s",(key,)).fetchone()}
