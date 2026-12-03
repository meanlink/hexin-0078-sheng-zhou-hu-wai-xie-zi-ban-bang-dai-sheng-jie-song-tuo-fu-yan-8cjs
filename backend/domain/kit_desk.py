from psycopg.types.json import Jsonb

from core.errors import DomainError

from domain import precision,replay_store,trials


def _reading_evidence(replay):
    return {
        "replay_id":replay["id"],
        "extension_mm":replay["extension_mm"],
        "extension_min_mm":replay["extension_min_mm"],
        "extension_max_mm":replay["extension_max_mm"],
        "extension_range_mm":[replay["extension_min_mm"],replay["extension_max_mm"]],
        "predicted_slip":replay["predicted_slip"],
        "slip_probability":replay["slip_probability"],
        "slip_intervals":replay["slip_intervals"],
        "precision_mm":replay["precision_mm"],
        "precision_revision":replay["judged_revision"],
        "training_count":replay["training_count"],
        "training_sample_sha256":precision.sample_digest(replay["training_sample"]),
    }


def _decision(trial,primary,witness):
    return {
        "cycle":trial["cycle"],
        "precision_revision":trial["precision_revision"],
        "precision_mm":float(trial["precision_mm"]),
        "primary":_reading_evidence(primary),
        "witness":_reading_evidence(witness),
    }


def _stable_at(replay,revision):
    return (replay is not None and replay["predicted_slip"] is False
            and replay["judged_revision"]==revision)


def pack(conn,key,body,actor):
    trial=trials.get(conn,key,lock=True)
    if trial["state"]!="ready" or actor==trial["operator_id"]:
        raise DomainError(409,"Kit requires a stable independent replay of the current tie")
    cycle=trial["cycle"]
    revision=trial["precision_revision"]
    primary=replay_store.by_phase(conn,key,cycle,"primary")
    witness=replay_store.by_phase(conn,key,cycle,"witness")
    if not _stable_at(primary,revision) or not _stable_at(witness,revision):
        raise DomainError(409,"Kit requires both readings judged stable at the current instrument precision")
    if precision.sample_digest(primary["training_sample"])!=precision.sample_digest(witness["training_sample"]):
        raise DomainError(409,"The two readings must share the primary's training sample")
    cord=conn.execute("SELECT * FROM cord_sleeves WHERE id=%s FOR UPDATE",(trial["cord_id"],)).fetchone()
    if cord["state"]!="rack":
        raise DomainError(409,"This cord sleeve is already packed elsewhere")
    decision=_decision(trial,primary,witness)
    packed=conn.execute(
        "INSERT INTO teaching_kits(trial_id,cord_id,witness_replay,primary_replay,issued_by,"
        "bag_code,signed_decision) VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING *",
        (key,cord["id"],witness["id"],primary["id"],actor,body.bag_code,Jsonb(decision)),
    ).fetchone()
    conn.execute("UPDATE cord_sleeves SET state='assigned' WHERE id=%s",(cord["id"],))
    conn.execute("UPDATE board_trials SET state='packed' WHERE id=%s",(key,))
    return packed


def verify(conn,key):
    """Re-check a released bag against the judgment signed when it was packed."""
    trials.get(conn,key)
    kit=conn.execute("SELECT * FROM teaching_kits WHERE trial_id=%s",(key,)).fetchone()
    if kit is None:
        raise DomainError(404,"This trial has no released teaching kit")
    decision=kit["signed_decision"] or {}
    revision=decision.get("precision_revision")
    valid=True
    for phase in ("primary","witness"):
        evidence=decision.get(phase) or {}
        replay_id=evidence.get("replay_id")
        stored=conn.execute("SELECT * FROM pull_replays WHERE id=%s",(replay_id,)).fetchone() if replay_id is not None else None
        if (evidence.get("predicted_slip") is not False
                or stored is None
                or stored["judged_revision"]!=revision
                or stored["predicted_slip"] is not False
                or stored["extension_min_mm"]!=evidence.get("extension_min_mm")
                or stored["extension_max_mm"]!=evidence.get("extension_max_mm")
                or stored["slip_intervals"]!=evidence.get("slip_intervals")):
            valid=False
    return {
        "trial_id":key,
        "bag_code":kit["bag_code"],
        "cycle":decision.get("cycle"),
        "precision_revision":revision,
        "precision_mm":decision.get("precision_mm"),
        "signed_decision":decision,
        "primary_slip_intervals":(decision.get("primary") or {}).get("slip_intervals"),
        "witness_slip_intervals":(decision.get("witness") or {}).get("slip_intervals"),
        "primary_slip_interval":((decision.get("primary") or {}).get("slip_intervals") or [None])[0],
        "witness_slip_interval":((decision.get("witness") or {}).get("slip_intervals") or [None])[0],
        "primary_extension_range_mm":(decision.get("primary") or {}).get("extension_range_mm"),
        "witness_extension_range_mm":(decision.get("witness") or {}).get("extension_range_mm"),
        "valid":valid,
    }
