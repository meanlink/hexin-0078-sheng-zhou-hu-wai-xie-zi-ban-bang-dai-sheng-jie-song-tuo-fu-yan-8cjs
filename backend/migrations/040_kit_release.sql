CREATE TABLE teaching_kits (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 trial_id bigint NOT NULL UNIQUE,
 cord_id bigint NOT NULL UNIQUE,
 witness_replay bigint NOT NULL,
 issued_by bigint NOT NULL REFERENCES users(id),
 bag_code text NOT NULL UNIQUE,
 FOREIGN KEY(trial_id,cord_id) REFERENCES board_trials(id,cord_id),
 FOREIGN KEY(witness_replay,trial_id) REFERENCES pull_replays(id,trial_id)
);
