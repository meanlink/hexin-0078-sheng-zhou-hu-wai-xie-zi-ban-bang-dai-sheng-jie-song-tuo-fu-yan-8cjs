from psycopg.types.json import Jsonb

from core.errors import DomainError
from core.jobs import enqueue

from domain import assets,precision,replay_store,stumps,trials

TASK="classify_cord_replay"


def training_sample(conn):
    return conn.execute(
        "SELECT knot,tail_mm,extension_mm,peak_pull,slip FROM historical_pulls ORDER BY id"
    ).fetchall()


def _raw_extension(reading):
    raw=reading["extension_raw_mm"]
    return float(reading["extension_mm"] if raw is None else raw)


def _sample_for(reading,conn):
    sample=reading["training_sample"]
    if not sample:
        sample=training_sample(conn)
    return sample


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
        if original is None:
            raise DomainError(409,"The independent replay needs a submitted primary replay")
        if body.knot!=original["knot"]:
            raise DomainError(409,"The independent replay must use the same knot style")
        # Both readings are judged against the practice sample the primary
        # carried when it was sent for judgment.
        sample=original["training_sample"]
        if not sample:
            sample=training_sample(conn)
    else:
        if trial["state"] not in {"initial","retie"} or actor!=trial["operator_id"]:
            raise DomainError(409,"Only the board's operator can replay a new or re-tied knot")
        if trial["state"]=="retie":
            cycle+=1
        sample=training_sample(conn)
    revision=trial["precision_revision"]
    reading=precision.round_reading(body.extension_mm,trial["precision_mm"])
    job=enqueue(conn,TASK,{"precision_revision":revision})
    created=conn.execute(
        "INSERT INTO pull_replays(trial_id,job_id,actor_id,cycle,phase,knot,tail_mm,"
        "extension_raw_mm,extension_mm,peak_pull,precision_mm,precision_revision,training_sample) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
        (key,job["id"],actor,cycle,phase,body.knot,body.tail_mm,body.extension_mm,
         reading,body.peak_pull,trial["precision_mm"],revision,Jsonb(sample)),
    ).fetchone()
    conn.execute("UPDATE board_trials SET state='scanning',cycle=%s WHERE id=%s",(cycle,key))
    conn.execute("UPDATE jobs SET payload=jsonb_build_object('replay_id',%s::bigint,"
                 "'precision_revision',%s::int) WHERE id=%s",(created["id"],revision,job["id"]))
    return replay_store.view(created)


def _verdict(row,trial):
    if row is None:
        return None
    if not replay_store.judged(row):
        return "pending"
    if row["judged_revision"]!=trial["precision_revision"]:
        # A judgment from an earlier instrument accuracy must not release the
        # trial once the accuracy has been corrected.
        return "pending"
    return "slip" if row["predicted_slip"] else "stable"


def settle_state(conn,trial):
    """Derive the trial state from the current cycle's two readings."""
    if trial["state"]=="packed":
        return trial["state"]
    cycle=trial["cycle"]
    primary=replay_store.by_phase(conn,trial["id"],cycle,"primary")
    witness=replay_store.by_phase(conn,trial["id"],cycle,"witness")
    first=_verdict(primary,trial)
    second=_verdict(witness,trial)
    if first is None:
        state=trial["state"]
    elif first=="pending":
        state="scanning"
    elif first=="slip":
        state="retie"
    elif witness is None:
        state="rehearse"
    elif second=="pending":
        state="scanning"
    elif second=="slip":
        state="retie"
    else:
        state="ready"
    conn.execute("UPDATE board_trials SET state=%s WHERE id=%s",(state,trial["id"]))
    trial["state"]=state
    return state


def _judge(conn,reading,trial):
    sample=_sample_for(reading,conn)
    if not precision.usable_sample(sample):
        raise DomainError(409,"Practice archive needs at least 36 pull examples with both outcomes")
    answer=stumps.fit(sample)
    accuracy=float(trial["precision_mm"])
    rounded=precision.round_reading(_raw_extension(reading),accuracy)
    low,high=precision.restored_range(rounded,accuracy)
    probe=dict(reading,extension_mm=rounded)
    _,chance=stumps.predicts_slip(answer,probe)
    loose=stumps.slip_intervals(answer,probe,low,high)
    # A rounded reading stands for a whole band of extension values. The
    # reading is stable only when every value in that band is judged stable.
    stable=not loose
    predicted_slip=not stable
    updated=conn.execute(
        "UPDATE pull_replays SET predicted_slip=%s,slip_probability=%s,training_count=%s,"
        "extension_mm=%s,extension_min_mm=%s,extension_max_mm=%s,slip_intervals=%s,"
        "precision_mm=%s,precision_revision=%s,judged_revision=%s "
        "WHERE id=%s RETURNING *",
        (predicted_slip,chance,len(sample),rounded,low,high,
         Jsonb([list(part) for part in loose]),accuracy,trial["precision_revision"],
         trial["precision_revision"],reading["id"]),
    ).fetchone()
    settle_state(conn,trial)
    return updated


def execute(conn,key,revision=None):
    reading=replay_store.raw(conn,key)
    trial=trials.get(conn,reading["trial_id"],lock=True)
    if trial["state"]=="packed":
        # A released bag keeps the judgment that was signed with it.
        return replay_store.view(reading)
    # Re-read after taking the trial lock so a concurrent judgment is reused.
    reading=replay_store.raw(conn,key)
    if reading["cycle"]!=trial["cycle"]:
        raise DomainError(409,"The pull replay no longer belongs to the current tie cycle")
    if revision is None:
        revision=reading["precision_revision"]
    if revision!=trial["precision_revision"]:
        raise DomainError(409,"The pull replay judgment belongs to an outdated instrument precision")
    if replay_store.judged(reading) and reading["judged_revision"]==trial["precision_revision"]:
        # A judgment already computed at this accuracy is reused, which also
        # makes repeated recalculation requests harmless.
        return replay_store.view(reading)
    return replay_store.view(_judge(conn,reading,trial))


def _current_cycle_replays(conn,trial):
    return conn.execute(
        "SELECT * FROM pull_replays WHERE trial_id=%s AND cycle=%s ORDER BY id",
        (trial["id"],trial["cycle"]),
    ).fetchall()


def _invalidate_current_cycle(conn,trial):
    """Drop judgments of the current round; earlier rounds keep their record."""
    conn.execute(
        "UPDATE pull_replays SET predicted_slip=NULL,slip_probability=NULL,training_count=NULL,"
        "extension_min_mm=NULL,extension_max_mm=NULL,slip_intervals=NULL,judged_revision=NULL "
        "WHERE trial_id=%s AND cycle=%s",
        (trial["id"],trial["cycle"]),
    )


def _reround_current_cycle(conn,trial):
    """Show existing readings again at the corrected accuracy."""
    for reading in _current_cycle_replays(conn,trial):
        rounded=precision.round_reading(_raw_extension(reading),trial["precision_mm"])
        conn.execute("UPDATE pull_replays SET extension_mm=%s WHERE id=%s",(rounded,reading["id"]))


def _job_in_flight(conn,replay_id,revision):
    row=conn.execute(
        "SELECT 1 FROM jobs WHERE status='queued' AND kind=%s "
        "AND payload->>'replay_id'=%s AND payload->>'precision_revision'=%s",
        (TASK,str(replay_id),str(revision)),
    ).fetchone()
    return row is not None


def queue_recalculation(conn,trial):
    """Queue the judgments missing at the trial's current accuracy.

    Readings already judged at this revision are reused, so a failed
    recalculation can be retried without repeating finished work.
    """
    current=trial["precision_revision"]
    queued,reused=[],[]
    for reading in _current_cycle_replays(conn,trial):
        if replay_store.judged(reading) and reading["judged_revision"]==current:
            reused.append(reading["id"])
            continue
        if _job_in_flight(conn,reading["id"],current):
            queued.append({"replay_id":reading["id"],"job_id":None,"status":"queued"})
        else:
            job=enqueue(conn,TASK,{"replay_id":reading["id"],"precision_revision":current,
                                   "recalculation":True})
            queued.append({"replay_id":reading["id"],"job_id":job["id"]})
        conn.execute(
            "UPDATE pull_replays SET precision_mm=%s,precision_revision=%s "
            "WHERE id=%s AND judged_revision IS DISTINCT FROM %s",
            (trial["precision_mm"],current,reading["id"],current),
        )
    if queued and trial["state"]!="packed":
        conn.execute("UPDATE board_trials SET state='scanning' WHERE id=%s",(trial["id"],))
        trial["state"]="scanning"
    return queued,reused


def _result(trial,queued,reused):
    result=dict(trial)
    result["queued_replays"]=queued
    result["reused_replays"]=reused
    return result


def correct_precision(conn,key,instrument_precision):
    trial=trials.get(conn,key,lock=True)
    requested=precision.valid_precision(instrument_precision)
    if requested is None:
        raise DomainError(422,"Instrument precision is required")
    current=float(trial["precision_mm"])
    if trial["state"]=="packed":
        # The bag was accepted against the judgment signed at release time.
        # Correcting the instrument must not rewrite that bag.
        if requested!=current:
            updated=conn.execute(
                "UPDATE board_trials SET precision_mm=%s,precision_revision=precision_revision+1 "
                "WHERE id=%s RETURNING *",(requested,key),
            ).fetchone()
        else:
            updated=trial
        return _result(updated,[],[])
    if requested!=current:
        updated=conn.execute(
            "UPDATE board_trials SET precision_mm=%s,precision_revision=precision_revision+1 "
            "WHERE id=%s RETURNING *",(requested,key),
        ).fetchone()
        trial.update(updated)
        _invalidate_current_cycle(conn,trial)
        _reround_current_cycle(conn,trial)
    # The same accuracy again is a retry of an unfinished recalculation.
    queued,reused=queue_recalculation(conn,trial)
    if not _current_cycle_replays(conn,trial):
        state="retie" if trial["state"]=="retie" else "initial"
        conn.execute("UPDATE board_trials SET state=%s WHERE id=%s",(state,key))
        trial["state"]=state
    return _result(trial,queued,reused)


def retry_recalculation(conn,key):
    trial=trials.get(conn,key,lock=True)
    if trial["state"]=="packed":
        raise DomainError(409,"A released bag keeps the judgment signed with it")
    queued,reused=queue_recalculation(conn,trial)
    if not queued:
        settle_state(conn,trial)
    return _result(trial,queued,reused)
