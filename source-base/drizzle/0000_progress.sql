CREATE TABLE IF NOT EXISTS progress_runs (
  user_id TEXT NOT NULL,
  id TEXT NOT NULL,
  lab TEXT NOT NULL,
  created_ms INTEGER NOT NULL,
  payload TEXT NOT NULL,
  PRIMARY KEY (user_id,id)
);
--> statement-breakpoint
CREATE INDEX IF NOT EXISTS progress_runs_user_lab_created
ON progress_runs (user_id,lab,created_ms DESC);
--> statement-breakpoint
CREATE INDEX IF NOT EXISTS progress_runs_user_created
ON progress_runs (user_id,created_ms DESC);