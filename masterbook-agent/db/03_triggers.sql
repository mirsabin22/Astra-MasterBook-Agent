DROP TRIGGER IF EXISTS trg_fc_ai;
DROP TRIGGER IF EXISTS trg_fc_au;

CREATE TRIGGER trg_fc_ai AFTER INSERT ON followup_current
BEGIN
  INSERT INTO followup_history (current_id,outlet_id,sales_owner,status,note,next_followup,
    version,changed_at,actor,source)
  VALUES (NEW.id,NEW.outlet_id,NEW.sales_owner,NEW.status,NEW.note,NEW.next_followup,
    NEW.version,NEW.updated_at,NEW.actor,NEW.source);
END;

CREATE TRIGGER trg_fc_au AFTER UPDATE ON followup_current
BEGIN
  INSERT INTO followup_history (current_id,outlet_id,sales_owner,status,note,next_followup,
    version,changed_at,actor,source)
  VALUES (NEW.id,NEW.outlet_id,NEW.sales_owner,NEW.status,NEW.note,NEW.next_followup,
    NEW.version,NEW.updated_at,NEW.actor,NEW.source);
END;