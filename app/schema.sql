CREATE TABLE IF NOT EXISTS accounts(
 id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE COLLATE NOCASE,
 name TEXT NOT NULL, password_hash TEXT, role TEXT NOT NULL CHECK(role IN ('organizer','competitor'))
);
CREATE TABLE IF NOT EXISTS sessions(
 digest TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES accounts, expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS competitions(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL,
 source TEXT NOT NULL CHECK(source IN ('archive','demo','local'))
);
CREATE TABLE IF NOT EXISTS events(
 id INTEGER PRIMARY KEY, competition_id INTEGER NOT NULL REFERENCES competitions,
 code TEXT NOT NULL, UNIQUE(competition_id,code)
);
CREATE TABLE IF NOT EXISTS rounds(
 id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events, name TEXT NOT NULL,
 state TEXT NOT NULL CHECK(state IN ('draft','live','final')),
 visibility TEXT NOT NULL CHECK(visibility IN ('public','after')),
 version INTEGER NOT NULL DEFAULT 0 CHECK(version>=0),
 UNIQUE(event_id,name), UNIQUE(id,event_id)
);
-- Mã trên danh sách duyệt cũ không được trỏ sang đơn mới sau khi rút.
CREATE TABLE IF NOT EXISTS registrations(
 id INTEGER PRIMARY KEY AUTOINCREMENT, event_id INTEGER NOT NULL REFERENCES events,
 user_id INTEGER NOT NULL REFERENCES accounts, approved INTEGER NOT NULL DEFAULT 0,
 UNIQUE(event_id,user_id), UNIQUE(id,event_id)
);
CREATE TABLE IF NOT EXISTS cards(
 id INTEGER PRIMARY KEY, round_id INTEGER NOT NULL, registration_id INTEGER NOT NULL,
 event_id INTEGER NOT NULL, cutoff INTEGER NOT NULL DEFAULT 0,
 FOREIGN KEY(round_id,event_id) REFERENCES rounds(id,event_id),
 FOREIGN KEY(registration_id,event_id) REFERENCES registrations(id,event_id),
 UNIQUE(round_id,registration_id), UNIQUE(id,round_id)
);
-- Một lần ghi = một phiên bản mới. Không cập nhật đè thời gian cũ.
CREATE TABLE IF NOT EXISTS revisions(
 round_id INTEGER NOT NULL REFERENCES rounds, version INTEGER NOT NULL,
 card_id INTEGER NOT NULL, attempt_no INTEGER NOT NULL CHECK(attempt_no BETWEEN 1 AND 5),
 raw_cs INTEGER NOT NULL CHECK(raw_cs>0 OR raw_cs IN (-1,-2)),
 penalty_cs INTEGER NOT NULL DEFAULT 0 CHECK(penalty_cs IN (0,200) AND (raw_cs>0 OR penalty_cs=0)),
 actor INTEGER REFERENCES accounts, reason TEXT NOT NULL DEFAULT '',
 recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(card_id,round_id) REFERENCES cards(id,round_id),
 PRIMARY KEY(round_id,version)
);
CREATE TABLE IF NOT EXISTS appeals(
 id INTEGER PRIMARY KEY, card_id INTEGER NOT NULL REFERENCES cards, message TEXT NOT NULL,
 response TEXT, reviewer INTEGER REFERENCES accounts, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX IF NOT EXISTS one_open_appeal ON appeals(card_id) WHERE response IS NULL;
CREATE INDEX IF NOT EXISTS by_card ON revisions(card_id,attempt_no,version);
