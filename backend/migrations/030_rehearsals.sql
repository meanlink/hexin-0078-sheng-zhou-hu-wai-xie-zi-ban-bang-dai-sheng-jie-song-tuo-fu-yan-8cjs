CREATE TABLE pull_replays (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 trial_id bigint NOT NULL REFERENCES board_trials(id),
 job_id bigint NOT NULL UNIQUE REFERENCES jobs(id),
 actor_id bigint NOT NULL REFERENCES users(id),
 cycle integer NOT NULL CHECK(cycle>0),
 phase text NOT NULL CHECK(phase IN ('primary','witness')),
 knot text NOT NULL CHECK(knot IN ('square','bowline','clove')),
 tail_mm double precision NOT NULL CHECK(tail_mm>0),
 extension_mm double precision NOT NULL CHECK(extension_mm>=0),
 peak_pull double precision NOT NULL CHECK(peak_pull>0),
 slip_probability double precision CHECK(slip_probability BETWEEN 0 AND 1),
 predicted_slip boolean,
 training_count integer,
 UNIQUE(trial_id,cycle,phase),
 UNIQUE(id,trial_id)
);
