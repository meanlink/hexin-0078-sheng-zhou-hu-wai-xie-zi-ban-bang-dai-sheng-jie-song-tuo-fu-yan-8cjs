from random import Random


def seed(conn):
    first=conn.execute("INSERT INTO writing_boards(code,sleeve_mm) VALUES ('LIT-BOARD-6',6) "
                       "ON CONFLICT DO NOTHING RETURNING id").fetchone()
    if not first:
        return
    rng=Random(78)
    prior=[]
    for _ in range(160):
        tail,extension,pull=(rng.uniform(10,75),rng.uniform(.05,10),rng.uniform(10,48))
        knot=rng.choice(["square","bowline","clove"])
        slip=tail<20 or extension>4 or pull<15 or (knot=="clove" and extension>2.5)
        prior.append((knot,tail,extension,pull,slip))
    with conn.cursor() as cursor:
        cursor.executemany("INSERT INTO cord_sleeves(code,diameter_mm,material) VALUES (%s,%s,%s)",
                           [("CORD-6A",6,"cotton"),("CORD-6B",6,"woven"),("CORD-8A",8,"cotton")])
        cursor.executemany("INSERT INTO historical_pulls(knot,tail_mm,extension_mm,peak_pull,slip) "
                           "VALUES (%s,%s,%s,%s,%s)",prior)
