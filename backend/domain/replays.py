from core.errors import DomainError
from core.jobs import enqueue

from domain import assets,replay_store,stumps,trials

TASK="classify_cord_replay"


def queue(conn,key,body,actor,phase):
    trial=trials.get(conn,key,lock=True)
    assets.get(conn,trial["board_id"],body.cord_id)
    if body.cord_id!=trial["cord_id"]:
        raise DomainError(409,"Rehearsal must use the same identified cord sleeve")
    cycle=trial["cycle"]
    if phase=="witness":
        if trial["state"]!="rehearse" or actor==trial["operator_id"]:
            raise DomainError(409,"The witness must be independent and follow a stable primary replay")
        original=replay_store.by_phase(conn,key,cycle,"primary")
        if body.knot!=original["knot"]:
            raise DomainError(409,"The independent replay must use the same knot style")
    else:
        if trial["state"] not in {"initial","retie"} or actor!=trial["operator_id"]:
            raise DomainError(409,"Only the board's operator can replay a new or re-tied knot")
        if trial["state"]=="retie":
            cycle+=1
    job=enqueue(conn,TASK,{})
    created=conn.execute(
        "INSERT INTO pull_replays(trial_id,job_id,actor_id,cycle,phase,knot,tail_mm,extension_mm,peak_pull) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
        (key,job["id"],actor,cycle,phase,body.knot,body.tail_mm,body.extension_mm,body.peak_pull),
    ).fetchone()
    conn.execute("UPDATE board_trials SET state='scanning',cycle=%s WHERE id=%s",(cycle,key))
    conn.execute("UPDATE jobs SET payload=jsonb_build_object('replay_id',%s::bigint) WHERE id=%s",(created["id"],job["id"]))
    return created


def execute(conn,key):
    reading=replay_store.get(conn,key)
    trial=trials.get(conn,reading["trial_id"],lock=True)
    reference=conn.execute("SELECT * FROM historical_pulls ORDER BY id").fetchall()
    if len(reference)<36 or len({row["slip"] for row in reference})<2:
        raise DomainError(409,"Practice archive needs at least 36 pull examples with both outcomes")
    slip,chance=stumps.classify(reference,reading)
    verification="ready" if reading["phase"]=="witness" else "rehearse"
    conn.execute("UPDATE board_trials SET state=%s WHERE id=%s",("retie" if slip else verification,trial["id"]))
    return conn.execute(
        "UPDATE pull_replays SET predicted_slip=%s,slip_probability=%s,training_count=%s WHERE id=%s RETURNING *",
        (slip,chance,len(reference),key),
    ).fetchone()
