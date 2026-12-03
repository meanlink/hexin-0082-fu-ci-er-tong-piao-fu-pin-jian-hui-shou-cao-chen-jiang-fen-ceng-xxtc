CREATE TABLE piece_trips (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 group_id bigint NOT NULL,
 piece_id bigint NOT NULL,
 state text NOT NULL DEFAULT 'open' CHECK(state IN ('open','sealed','closed')),
 opened_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(id,group_id),
 UNIQUE(id,piece_id),
 FOREIGN KEY(piece_id,group_id) REFERENCES floating_pieces(id,group_id)
);
CREATE UNIQUE INDEX piece_trips_one_open ON piece_trips(piece_id) WHERE state='open';
CREATE TABLE trip_readings (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 trip_id bigint NOT NULL,
 piece_id bigint NOT NULL,
 depth_cm double precision NOT NULL CHECK(depth_cm>0),
 recorded_at timestamptz NOT NULL DEFAULT now(),
 FOREIGN KEY(trip_id,piece_id) REFERENCES piece_trips(id,piece_id)
);
CREATE TABLE piece_seals (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 group_id bigint NOT NULL,
 piece_id bigint NOT NULL,
 trip_id bigint NOT NULL,
 bin text NOT NULL CHECK(bin IN ('shallow','deep','middle')),
 zone text NOT NULL CHECK(zone IN ('shallow','deep','middle')),
 shallow_probability double precision NOT NULL CHECK(shallow_probability BETWEEN 0 AND 1),
 deep_probability double precision NOT NULL CHECK(deep_probability BETWEEN 0 AND 1),
 readings jsonb NOT NULL,
 sealed_by bigint NOT NULL REFERENCES users(id),
 sealed_at timestamptz NOT NULL DEFAULT now(),
 unsealed_by bigint REFERENCES users(id),
 unsealed_at timestamptz,
 UNIQUE(id,group_id),
 FOREIGN KEY(piece_id,group_id) REFERENCES floating_pieces(id,group_id),
 FOREIGN KEY(trip_id,piece_id) REFERENCES piece_trips(id,piece_id)
);
CREATE UNIQUE INDEX piece_seals_one_active ON piece_seals(piece_id) WHERE unsealed_at IS NULL;
CREATE TABLE group_certificates (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 group_id bigint NOT NULL UNIQUE REFERENCES float_groups(id),
 signed_by bigint NOT NULL REFERENCES users(id),
 signed_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE certificate_items (
 certificate_id bigint NOT NULL REFERENCES group_certificates(id),
 piece_id bigint NOT NULL,
 seal_id bigint NOT NULL REFERENCES piece_seals(id),
 trip_id bigint NOT NULL REFERENCES piece_trips(id),
 zone text NOT NULL CHECK(zone IN ('shallow','deep','middle')),
 readings jsonb NOT NULL,
 PRIMARY KEY(certificate_id,piece_id)
);
