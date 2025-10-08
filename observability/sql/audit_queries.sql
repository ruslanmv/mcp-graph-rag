-- Create table (already handled by libs/clients/sql_client.py), but for reference:
-- CREATE TABLE audit_events (
--   id INTEGER PRIMARY KEY AUTOINCREMENT,
--   kind VARCHAR(64) NOT NULL,
--   details JSON
-- );

-- Insert samples
INSERT INTO audit_events(kind, details) VALUES (
  'review_open', json('{"review_id":"rev:example","status":"OPEN","created_at":"2025-01-01T12:00:00Z"}')
);

INSERT INTO audit_events(kind, details) VALUES (
  'review_decision', json('{"review_id":"rev:example","decision":"APPROVE","closed_at":"2025-01-01T12:10:00Z"}')
);

-- Selects
SELECT id, kind, json_extract(details, '$.review_id') AS review_id, details
FROM audit_events
ORDER BY id DESC
LIMIT 50;
