ALTER TABLE board_trials
    ADD COLUMN IF NOT EXISTS precision_mm double precision NOT NULL DEFAULT 0.1;
ALTER TABLE board_trials
    ADD COLUMN IF NOT EXISTS precision_revision integer NOT NULL DEFAULT 0;

ALTER TABLE pull_replays
    ADD COLUMN IF NOT EXISTS precision_mm double precision NOT NULL DEFAULT 0.1;
ALTER TABLE pull_replays
    ADD COLUMN IF NOT EXISTS precision_revision integer NOT NULL DEFAULT 0;
ALTER TABLE pull_replays
    ADD COLUMN IF NOT EXISTS judged_revision integer;
ALTER TABLE pull_replays
    ADD COLUMN IF NOT EXISTS extension_raw_mm double precision;
ALTER TABLE pull_replays
    ADD COLUMN IF NOT EXISTS extension_min_mm double precision;
ALTER TABLE pull_replays
    ADD COLUMN IF NOT EXISTS extension_max_mm double precision;
ALTER TABLE pull_replays
    ADD COLUMN IF NOT EXISTS slip_intervals jsonb;
ALTER TABLE pull_replays
    ADD COLUMN IF NOT EXISTS training_sample jsonb;

ALTER TABLE teaching_kits
    ADD COLUMN IF NOT EXISTS primary_replay bigint;
ALTER TABLE teaching_kits
    ADD COLUMN IF NOT EXISTS signed_decision jsonb NOT NULL DEFAULT '{}'::jsonb;
