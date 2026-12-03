from psycopg.types.json import Jsonb

from core.errors import DomainError

from domain import groups,triangle_em

MIN_SAMPLES=24


def piece(conn,key,piece_key,*,lock=False):
    row=conn.execute("SELECT * FROM floating_pieces WHERE id=%s AND group_id=%s"
                     +(" FOR UPDATE" if lock else ""),(piece_key,key)).fetchone()
    if not row:
        raise DomainError(422,"Piece is not part of this puzzle group")
    return row


def open_trip(conn,piece_key):
    return conn.execute("SELECT * FROM piece_trips WHERE piece_id=%s AND state='open'",(piece_key,)).fetchone()


def active_seal(conn,piece_key):
    return conn.execute("SELECT * FROM piece_seals WHERE piece_id=%s AND unsealed_at IS NULL",(piece_key,)).fetchone()


def certificate_row(conn,key):
    return conn.execute("SELECT * FROM group_certificates WHERE group_id=%s",(key,)).fetchone()


def trip_detail(conn,trip):
    readings=conn.execute("SELECT * FROM trip_readings WHERE trip_id=%s ORDER BY id",(trip["id"],)).fetchall()
    return {**trip,"readings":readings}


def record_readings(conn,key,body):
    group=groups.get(conn,key)
    item=piece(conn,key,body.piece_id,lock=True)
    if any(depth>=group["depth_cm"] for depth in body.depths):
        raise DomainError(422,"Observed depth runs beyond the teaching tank")
    if body.trip_id is not None:
        trip=conn.execute("SELECT * FROM piece_trips WHERE id=%s AND piece_id=%s",
                          (body.trip_id,item["id"])).fetchone()
        if not trip:
            raise DomainError(422,"Late depth records must name a trip of this piece")
    else:
        trip=open_trip(conn,item["id"])
        if trip is None:
            if active_seal(conn,item["id"]):
                raise DomainError(409,"Piece is sealed; name the original trip for a late depth record")
            trip=conn.execute("INSERT INTO piece_trips(group_id,piece_id) VALUES (%s,%s) RETURNING *",
                              (key,item["id"])).fetchone()
    with conn.cursor() as cursor:
        cursor.executemany("INSERT INTO trip_readings(trip_id,piece_id,depth_cm) VALUES (%s,%s,%s)",
                           [(trip["id"],item["id"],depth) for depth in body.depths])
    return trip_detail(conn,trip)


def seal(conn,key,body,actor):
    group=groups.get(conn,key)
    item=piece(conn,key,body.piece_id,lock=True)
    if active_seal(conn,item["id"]):
        raise DomainError(409,"Piece is already sealed; unseal it before sealing again")
    trip=open_trip(conn,item["id"])
    if trip is None:
        raise DomainError(409,"Piece has no open water trip to seal")
    readings=conn.execute("SELECT * FROM trip_readings WHERE trip_id=%s ORDER BY id",(trip["id"],)).fetchall()
    if not readings:
        raise DomainError(409,"Piece has no depth readings to judge")
    samples=conn.execute("SELECT depth_fraction FROM known_sink_depths WHERE tank_id=%s ORDER BY id",
                         (group["tank_id"],)).fetchall()
    if len(samples)<MIN_SAMPLES:
        raise DomainError(409,"The teaching tank needs at least 24 measured depth samples")
    modes,weights,_=triangle_em.fit([row["depth_fraction"] for row in samples])
    fractions=[row["depth_cm"]/group["depth_cm"] for row in readings]
    shallow,deep=triangle_em.combine(fractions,modes,weights)
    zone=triangle_em.classify((shallow,deep))
    if body.bin!=zone:
        raise DomainError(409,"Tray slot does not match the judged water zone")
    row=conn.execute("INSERT INTO piece_seals(group_id,piece_id,trip_id,bin,zone,shallow_probability,"
                     "deep_probability,readings,sealed_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
                     (key,item["id"],trip["id"],body.bin,zone,float(shallow),float(deep),
                      Jsonb([entry["depth_cm"] for entry in readings]),actor)).fetchone()
    conn.execute("UPDATE piece_trips SET state='sealed' WHERE id=%s",(trip["id"],))
    return row


def unseal(conn,key,body,actor):
    groups.get(conn,key,lock=True)
    if certificate_row(conn,key):
        raise DomainError(409,"Signed group stays sealed")
    item=piece(conn,key,body.piece_id,lock=True)
    found=active_seal(conn,item["id"])
    if not found:
        raise DomainError(409,"Piece is not sealed")
    row=conn.execute("UPDATE piece_seals SET unsealed_by=%s,unsealed_at=now() WHERE id=%s RETURNING *",
                     (actor,found["id"])).fetchone()
    conn.execute("UPDATE piece_trips SET state='closed' WHERE id=%s",(found["trip_id"],))
    trip=conn.execute("INSERT INTO piece_trips(group_id,piece_id) VALUES (%s,%s) RETURNING *",
                      (key,item["id"])).fetchone()
    return {**row,"reopened_trip_id":trip["id"]}


def sign(conn,key,actor):
    groups.get(conn,key,lock=True)
    if certificate_row(conn,key):
        raise DomainError(409,"Certificate already signed for this group")
    members=groups.members(conn,key)
    seals={row["piece_id"]:row for row in conn.execute(
        "SELECT * FROM piece_seals WHERE group_id=%s AND unsealed_at IS NULL",(key,)).fetchall()}
    if not members or any(member["id"] not in seals for member in members):
        raise DomainError(409,"Wait until every piece is sealed before signing")
    cert=conn.execute("INSERT INTO group_certificates(group_id,signed_by) VALUES (%s,%s) RETURNING *",
                      (key,actor)).fetchone()
    with conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO certificate_items(certificate_id,piece_id,seal_id,trip_id,zone,readings) "
            "VALUES (%s,%s,%s,%s,%s,%s)",
            [(cert["id"],member["id"],seals[member["id"]]["id"],seals[member["id"]]["trip_id"],
              seals[member["id"]]["zone"],Jsonb(seals[member["id"]]["readings"])) for member in members])
    return certificate(conn,key)


def certificate(conn,key):
    cert=certificate_row(conn,key)
    if not cert:
        raise DomainError(404,"Certificate not signed for this group")
    items=conn.execute("SELECT i.*,p.serial FROM certificate_items i JOIN floating_pieces p ON p.id=i.piece_id "
                       "WHERE i.certificate_id=%s ORDER BY i.piece_id",(cert["id"],)).fetchall()
    return {**cert,"items":items}


def seals(conn,key):
    groups.get(conn,key)
    return conn.execute("SELECT s.*,p.serial FROM piece_seals s JOIN floating_pieces p ON p.id=s.piece_id "
                        "WHERE s.group_id=%s ORDER BY s.id",(key,)).fetchall()


def trips(conn,key):
    groups.get(conn,key)
    rows=conn.execute("SELECT t.*,p.serial FROM piece_trips t JOIN floating_pieces p ON p.id=t.piece_id "
                      "WHERE t.group_id=%s ORDER BY t.id",(key,)).fetchall()
    return [trip_detail(conn,row) for row in rows]
