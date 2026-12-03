from core.errors import DomainError

from domain import assets,precision,replay_store


def get(conn,key,*,lock=False):
    row=conn.execute("SELECT * FROM board_trials WHERE id=%s"+(" FOR UPDATE" if lock else ""),(key,)).fetchone()
    if not row:
        raise DomainError(404,"Board tying trial not found")
    return row


def open_trial(conn,body,actor):
    kit=assets.get(conn,body.board_id,body.cord_id)
    if kit["state"]!="rack":
        raise DomainError(409,"This particular cord already has a teaching kit")
    accuracy=precision.valid_precision(body.instrument_precision)
    if accuracy is None:
        accuracy=precision.DEFAULT_PRECISION_MM
    return conn.execute("INSERT INTO board_trials(board_id,cord_id,operator_id,trial_code,precision_mm) "
                        "VALUES (%s,%s,%s,%s,%s) RETURNING *",
                        (body.board_id,body.cord_id,actor,body.trial_code,accuracy)).fetchone()


def _readings(conn,key,cycle):
    detail={}
    for phase in ("primary","witness"):
        replay=replay_store.view(replay_store.by_phase(conn,key,cycle,phase))
        detail[phase]=replay
        detail[f"{phase}_slip_intervals"]=replay["slip_intervals"] if replay else None
        detail[f"{phase}_extension_range_mm"]=replay["extension_range_mm"] if replay else None
    return detail


def detail(conn,key):
    trial=get(conn,key)
    readings=_readings(conn,key,trial["cycle"])
    return {**trial,
            "replays":conn.execute(
                "SELECT id,cycle,phase,actor_id,predicted_slip,extension_mm,extension_min_mm,"
                "extension_max_mm,slip_intervals,precision_mm,judged_revision "
                "FROM pull_replays WHERE trial_id=%s ORDER BY id",(key,),
            ).fetchall(),
            "readings":readings,
            "primary_slip_intervals":readings["primary_slip_intervals"],
            "witness_slip_intervals":readings["witness_slip_intervals"],
            "primary_extension_range_mm":readings["primary_extension_range_mm"],
            "witness_extension_range_mm":readings["witness_extension_range_mm"],
            "kit":conn.execute("SELECT * FROM teaching_kits WHERE trial_id=%s",(key,)).fetchone()}


def readings(conn,key):
    trial=get(conn,key)
    return _readings(conn,key,trial["cycle"])
