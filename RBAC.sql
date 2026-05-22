
-- ===========================================================================================================
-- Role-Based Access Control (RBAC) Implementation for Medieval Kingdom Database
-- ===========================================================================================================
-- The HIGH CHANCELLOR has full access to all database operations and can grant privileges to other users.
-- The MASTER OF ROLLS (DBA) can perform all data manipulation operations but cannot grant privileges.
-- The ROYAL SCRIBE can view all data but can only modify specific tables related to everyday record-keeping.
-- The REMEMBRANCER (Auditor) can view all data. He cannot modify or insert any data.

-- The royal scribe cannot write to the tables wherein the insertions need to be approved by the very higher up authorities.
-- Like the addition of a new region, or lordship, or crop to the kingdom. 
-- ===========================================================================================================


-- ===========================================================================================================
-- DROP IF EXISTS 
-- ===========================================================================================================

DROP USER IF EXISTS 'high_chancellor'@'localhost';
DROP USER IF EXISTS 'master_of_rolls'@'localhost';
DROP USER IF EXISTS 'remembrancer'@'localhost';
DROP USER IF EXISTS 'royal_scribe'@'localhost';

-- ===========================================================================================================
-- CREATE USERS
-- ===========================================================================================================
CREATE USER 'high_chancellor'@'localhost' IDENTIFIED BY 'Chancellor123!';
CREATE USER 'master_of_rolls'@'localhost' IDENTIFIED BY 'RollsMaster456!';
CREATE USER 'royal_scribe'@'localhost' IDENTIFIED BY 'subScribeToMyDB234!';
CREATE USER 'remembrancer'@'localhost' IDENTIFIED BY 'Remembrancer123!';

-- ===========================================================================================================
-- GRANT PRIVILEGES
-- ===========================================================================================================

-- High Chancellor - everything
GRANT ALL ON MedievalKingdom.* TO 'high_chancellor'@'localhost' WITH GRANT OPTION;

-- Master of Rolls (DBA)
GRANT SELECT, INSERT, UPDATE, DELETE, INDEX ON MedievalKingdom.* TO 'master_of_rolls'@'localhost';

-- Royal Scribe 
GRANT SELECT ON MedievalKingdom.* TO 'royal_scribe'@'localhost';    -- can view all
GRANT INSERT, UPDATE ON MedievalKingdom.People TO 'royal_scribe'@'localhost';
GRANT INSERT, UPDATE ON MedievalKingdom.Production TO 'royal_scribe'@'localhost';
GRANT INSERT, UPDATE ON MedievalKingdom.Shops TO 'royal_scribe'@'localhost';
GRANT INSERT, UPDATE ON MedievalKingdom.LandDeeds TO 'royal_scribe'@'localhost';
GRANT INSERT, UPDATE ON MedievalKingdom.Grants TO 'royal_scribe'@'localhost';
GRANT INSERT, UPDATE ON MedievalKingdom.Lands TO 'royal_scribe'@'localhost';
GRANT INSERT, UPDATE ON MedievalKingdom.Obligations TO 'royal_scribe'@'localhost';
GRANT INSERT ON MedievalKingdom.TaxPayments TO 'royal_scribe'@'localhost';

-- Remembrancer (Auditor)
GRANT SELECT, INSERT ON MedievalKingdom.* TO 'remembrancer'@'localhost';

-- ===========================================================================================================
-- VERIFYING GRANTS
-- ===========================================================================================================
SHOW GRANTS FOR 'high_chancellor'@'localhost';
SHOW GRANTS FOR 'master_of_rolls'@'localhost';
SHOW GRANTS FOR 'royal_scribe'@'localhost';
SHOW GRANTS FOR 'remembrancer'@'localhost';


-- ===========================================================================================================
-- REVOKING PRIVILEGE 
-- ===========================================================================================================

-- THE REMEMBERANCER SHOULD NOT BE ALLOWED TO INSERT
REVOKE INSERT ON MedievalKingdom.* FROM 'remembrancer'@'localhost';
SHOW GRANTS FOR 'remembrancer'@'localhost';

-- ===========================================================================================================
-- FLUSH PRIVILEGES 
-- ===========================================================================================================

-- MySQL automatically reloads the GRANT table after CREATE USER, GRANT, REVOKE, and DROP USER statements, 
-- so FLUSH PRIVILEGES is not strictly necessary after these operations. 
-- However, it is good practice to run it to ensure that all changes are applied immediately.
FLUSH PRIVILEGES;