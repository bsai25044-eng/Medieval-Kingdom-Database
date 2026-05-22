-- ============================================================================================================
-- TRANSACTIONS ALONG WITH SCENARIO: Transferring assets and title to the heir after a lord's death
-- Single DML statements are atomic and are implicitly wrapped in a transaction
-- To carry out the entire scenario practially, we needed to add the DELETE AND UPDATE statements here.
-- They are implictly wrapped into TRANSACTION, hence, are transactions.
-- ============================================================================================================

-- ============================================================================================================
-- TRANSACTION: Transferring lands and shops from a deceased lord to his heir
-- ============================================================================================================

START TRANSACTION;
INSERT INTO LandDeeds (seller_id, buyer_id, land_id, transfer_date, consideration_farthings)
SELECT 
    39 AS seller_id,     -- dead lord
    41 AS buyer_id,      -- heir 
    ld.land_id,
    '1306-01-02' AS transfer_date,
    1 AS consideration_farthings

FROM LandDeeds ld
JOIN (
    SELECT land_id, MAX(transfer_date) AS latest_date
    FROM LandDeeds
    GROUP BY land_id
    ) latest        -- alias for subqeury
    ON ld.land_id = latest.land_id AND ld.transfer_date = latest.latest_date
WHERE ld.buyer_id = 39;

UPDATE Shops 
SET owner_id = 41   -- heir 
WHERE owner_id = 39;  -- dead lord 

COMMIT;

-- we don't want the succeeded statements to rollback since they can exist independently without the failed ones
-- we can check for which lands still belong to the deceased lord to check which ones failed to transfer

-- ===========================================================================================================
-- UPDATE AND DELETE STATEMENTS
-- ===========================================================================================================

UPDATE Lords SET person_id = 41 WHERE person_id = 39;
DELETE FROM People WHERE person_id = 39;


-- ============================================================================================================
-- TRANSACTION WITH ROLLBACK & VERIFICATION
-- ============================================================================================================

SELECT * FROM People WHERE first_name = 'Sheldon';  -- returns empty set, as no such row exists

-- adding the new person, but we will rollback this change, so it won't be permanent
START TRANSACTION;
INSERT INTO People(first_name, last_name, dob, gender, religion, father_id, lord_id, social_class) VALUES
('Sheldon', 'Cooper', '1980-01-01', 'M', 'Athiest', NULL, 20, 'Commoner');
ROLLBACK;

-- verifying the rollback
SELECT * FROM People WHERE first_name = 'Sheldon';  -- returns empty set, as the transaction was rolled back




