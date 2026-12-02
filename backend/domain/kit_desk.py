from core.errors import DomainError

from domain import replay_store,trials


def pack(conn,key,body,actor):
    trial=trials.get(conn,key,lock=True)
    if trial["state"]!="ready" or actor==trial["operator_id"]:
        raise DomainError(409,"Kit requires a stable independent replay of the current tie")
    cord=conn.execute("SELECT * FROM cord_sleeves WHERE id=%s FOR UPDATE",(trial["cord_id"],)).fetchone()
    if cord["state"]!="rack":
        raise DomainError(409,"This cord sleeve is already packed elsewhere")
    witness=replay_store.by_phase(conn,key,trial["cycle"],"witness")
    packed=conn.execute("INSERT INTO teaching_kits(trial_id,cord_id,witness_replay,issued_by,bag_code) "
                        "VALUES (%s,%s,%s,%s,%s) RETURNING *",(key,cord["id"],witness["id"],actor,body.bag_code)).fetchone()
    conn.execute("UPDATE cord_sleeves SET state='assigned' WHERE id=%s",(cord["id"],))
    conn.execute("UPDATE board_trials SET state='packed' WHERE id=%s",(key,))
    return packed
