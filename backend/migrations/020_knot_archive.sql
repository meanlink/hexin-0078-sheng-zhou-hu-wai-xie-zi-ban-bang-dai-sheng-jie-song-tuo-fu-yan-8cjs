CREATE TABLE historical_pulls (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 knot text NOT NULL CHECK(knot IN ('square','bowline','clove')),
 tail_mm double precision NOT NULL,
 extension_mm double precision NOT NULL,
 peak_pull double precision NOT NULL,
 slip boolean NOT NULL
);
CREATE TABLE board_trials (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 board_id bigint NOT NULL REFERENCES writing_boards(id),
 cord_id bigint NOT NULL REFERENCES cord_sleeves(id),
 operator_id bigint NOT NULL REFERENCES users(id),
 trial_code text NOT NULL UNIQUE,
 cycle integer NOT NULL DEFAULT 1 CHECK(cycle>0),
 state text NOT NULL DEFAULT 'initial' CHECK(state IN ('initial','scanning','rehearse','retie','ready','packed')),
 UNIQUE(id,cord_id)
);
