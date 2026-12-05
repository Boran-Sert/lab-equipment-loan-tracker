DELETE FROM loans
WHERE user_id IN (
    SELECT id FROM users
    WHERE email IN ('mehmet@labequ.local', 'zeynep@labequ.local', 'can@labequ.local', 'elif@labequ.local')
);

UPDATE equipment
SET status = 'AVAILABLE'
WHERE status IN ('ON_LOAN', 'OVERDUE')
  AND id NOT IN (SELECT equipment_id FROM loans WHERE returned_at IS NULL);
