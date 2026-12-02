from core.errors import DomainError


def get(conn,board_id,cord_id):
    row=conn.execute("SELECT b.sleeve_mm,c.* FROM writing_boards b CROSS JOIN cord_sleeves c "
                     "WHERE b.id=%s AND c.id=%s",(board_id,cord_id)).fetchone()
    if not row:
        raise DomainError(404,"Teaching board or cord sleeve not found")
    if row["sleeve_mm"]!=row["diameter_mm"]:
        raise DomainError(409,"Cord sleeve diameter does not match the teaching board fixture")
    return row
