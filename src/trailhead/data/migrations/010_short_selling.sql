-- Short selling (Stock Trading). BUY / SELL keep meaning "opens a lot" / "closes a lot"; a short lot is opened by
-- a BUY row with direction SHORT (shown as SHORT) and closed by SELL rows with direction SHORT (shown as COVER).
ALTER TABLE trades ADD COLUMN direction TEXT NOT NULL DEFAULT 'LONG' CHECK (direction IN ('LONG','SHORT'));
