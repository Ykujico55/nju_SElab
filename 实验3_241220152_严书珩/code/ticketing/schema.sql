PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    label TEXT NOT NULL,
    role TEXT NOT NULL,
    salt BLOB NOT NULL,
    password_hash BLOB NOT NULL
);

CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY,
    owner_id INTEGER NOT NULL REFERENCES accounts,
    state TEXT NOT NULL,
    materials TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    decided_at INTEGER
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    owner_id INTEGER NOT NULL REFERENCES accounts,
    cancelled TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS versions (
    id INTEGER PRIMARY KEY,
    event_id INTEGER NOT NULL REFERENCES events,
    number INTEGER NOT NULL,
    title TEXT NOT NULL,
    place TEXT NOT NULL,
    description TEXT NOT NULL,
    proof TEXT NOT NULL,
    named INTEGER NOT NULL,
    state TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    submitted_at INTEGER,
    UNIQUE (event_id, number)
);

CREATE VIEW IF NOT EXISTS current_versions AS
SELECT v.* FROM versions v
WHERE v.number = (
    SELECT MAX(number) FROM versions WHERE event_id = v.event_id
);

CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY,
    version_id INTEGER NOT NULL REFERENCES versions,
    name TEXT NOT NULL,
    opens INTEGER NOT NULL,
    closes INTEGER NOT NULL,
    starts INTEGER NOT NULL,
    ends INTEGER NOT NULL,
    capacity INTEGER NOT NULL,
    person_limit INTEGER NOT NULL,
    cancelled TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES sessions,
    name TEXT NOT NULL,
    cents INTEGER NOT NULL,
    capacity INTEGER NOT NULL,
    cancelled TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES accounts,
    ticket_id INTEGER NOT NULL REFERENCES tickets,
    name TEXT NOT NULL,
    document_hash TEXT NOT NULL,
    last_four TEXT NOT NULL,
    state TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    deadline INTEGER,
    credential TEXT UNIQUE,
    checked_at INTEGER,
    frozen_until INTEGER,
    request_key TEXT,
    UNIQUE (user_id, request_key)
);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY,
    booking_id INTEGER NOT NULL REFERENCES bookings,
    kind TEXT NOT NULL,
    cents INTEGER NOT NULL,
    created_at INTEGER NOT NULL,
    UNIQUE (booking_id, kind)
);

CREATE TABLE IF NOT EXISTS waiting (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES accounts,
    ticket_id INTEGER NOT NULL REFERENCES tickets,
    name TEXT NOT NULL,
    document_hash TEXT NOT NULL,
    last_four TEXT NOT NULL,
    state TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    booking_id INTEGER REFERENCES bookings
);

CREATE TABLE IF NOT EXISTS permissions (
    event_id INTEGER NOT NULL REFERENCES events,
    user_id INTEGER NOT NULL REFERENCES accounts,
    PRIMARY KEY (event_id, user_id)
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES accounts,
    body TEXT NOT NULL,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY,
    created_at INTEGER NOT NULL,
    username TEXT NOT NULL,
    event_id INTEGER REFERENCES events,
    action TEXT NOT NULL,
    detail TEXT NOT NULL
);

-- 到期处理先清空已解冻时间。退回过的历史报名只在冻结期间占名额。
CREATE VIEW IF NOT EXISTS inventory AS
SELECT t.*, COALESCE(b.held, 0) AS held, COALESCE(b.occupied, 0) AS occupied,
       COALESCE(b.frozen, 0) AS frozen, COALESCE(b.checked, 0) AS checked,
       COALESCE(b.absent, 0) AS absent,
       t.capacity - COALESCE(b.held, 0) - COALESCE(b.occupied, 0)
                  - COALESCE(b.frozen, 0) AS remaining
FROM tickets t LEFT JOIN (
    SELECT ticket_id, SUM(state = '待支付') AS held,
           SUM(state IN ('已报名', '已签到', '已过期')) AS occupied,
           SUM(frozen_until IS NOT NULL) AS frozen,
           SUM(state = '已签到') AS checked, SUM(state = '已过期') AS absent
    FROM bookings GROUP BY ticket_id
) b ON b.ticket_id = t.id;

CREATE VIEW IF NOT EXISTS offers AS
SELECT i.*, s.name AS session_name, s.opens, s.closes, s.starts, s.ends,
       s.person_limit, s.cancelled AS session_cancelled,
       v.event_id, v.title, v.place, v.named, v.state AS version_state,
       e.cancelled AS event_cancelled
FROM inventory i JOIN sessions s ON s.id = i.session_id
JOIN current_versions v ON v.id = s.version_id
JOIN events e ON e.id = v.event_id;
