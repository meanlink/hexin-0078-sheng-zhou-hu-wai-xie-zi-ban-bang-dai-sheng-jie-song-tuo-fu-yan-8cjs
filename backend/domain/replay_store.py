from core.errors import DomainError


def get(conn,key):
    row=raw(conn,key)
    return view(row)


def raw(conn,key):
    row=conn.execute("SELECT * FROM pull_replays WHERE id=%s",(key,)).fetchone()
    if not row:
        raise DomainError(404,"Pull replay not found")
    return row


def by_phase(conn,trial,cycle,phase):
    return conn.execute("SELECT * FROM pull_replays WHERE trial_id=%s AND cycle=%s AND phase=%s",
                        (trial,cycle,phase)).fetchone()


def judged(replay):
    """A replay carries a usable judgment once it has been settled."""
    return replay is not None and replay["predicted_slip"] is not None and replay["judged_revision"] is not None


def view(replay):
    """Add the reading evidence derived from the stored judgment."""
    if replay is None:
        return None
    from domain.precision import sample_digest
    row=dict(replay)
    row["training_sample_sha256"]=sample_digest(row.pop("training_sample",None))
    if not judged(replay):
        row.update({
            "stable":None,
            "extension_range_mm":None,
            "restored_extension_range_mm":None,
            "slip_intervals":None,
            "loose_extension_intervals":None,
        })
        return row
    low,high=replay["extension_min_mm"],replay["extension_max_mm"]
    intervals=replay["slip_intervals"] or []
    row.update({
        "stable":not replay["predicted_slip"],
        "extension_range_mm":[low,high],
        "restored_extension_range_mm":[low,high],
        "restored_extension_min_mm":low,
        "restored_extension_max_mm":high,
        "slip_intervals":intervals,
        "slip_interval":list(intervals[0]) if intervals else None,
        "loose_extension_intervals":intervals,
        "loose_extension_interval":list(intervals[0]) if intervals else None,
        "judged_at_revision":replay["judged_revision"],
    })
    return row
