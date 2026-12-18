CREATE TABLE weekly_codes (
    week TEXT NOT NULL,
    code TEXT NOT NULL,
    PRIMARY KEY (week, code)
) WITHOUT ROWID;

CREATE TABLE weekly_totals (
    week TEXT PRIMARY KEY,
    installs INTEGER NOT NULL
) WITHOUT ROWID;

CREATE TRIGGER count_new_weekly_code AFTER INSERT ON weekly_codes
BEGIN
    INSERT INTO weekly_totals (week, installs) VALUES (NEW.week, 1)
    ON CONFLICT (week) DO UPDATE SET installs = installs + 1;
END;
