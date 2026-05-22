
-- if we put constraint on date that it can't exceed current date, that's not gonna make sense because current date is way too modern
-- and isn't the medieval era.
-- we can't hardcode the boundaries either bcz we're assuming as per the scenario that we are in that time period
-- so it logically doesn't make sense to know when the medieval era would end
-- SO WE LEAVE THIS TO THE ADMINISTRATOR TO MAKE SURE NO WEIRD DATES ARE ENTERED

-- INT can hold upto 2.1 billion FARTHINGS (int is 4 bytes)
-- Since FARTHINGS is the smallest unit possible, we should use BIGINT for cumulative stuff
-- like total taxes and land deeds

-- CIRCULAR DEPENDENCY BETWEEN LORDS AND PEOPLE TABLES:
-- Lords reference back to People through person_id, and People reference Lords through lord_id which tells the lord they serve
-- Everybody except the king must have a lord above them, like a regional supervisor, but since the king is the supreme leader in a kingdom, he has no lord above him.
-- This creates some issues, mainly in insertions and deletion
-- For instance, we can't insert a lord without him being a person first, and we can't insert a person without them having a supervising lord
-- So, to tackle this issue, and keeping in mind the practical fact that the king comes under nobody, we allow the king to have a NULL lord
-- This way, the insertions can be made smoothly if done in a heirarchical order, meaning we insert the king first, then the lords, then the commoners, and so on.
-- Each lord must be added to the lords table before any people under him can be added, since they are to refer back to him through lord_id
-- Furthermore, deletion of a row from either the lords table or the people table has to be thought through because they both reference each 
       -- other, so if we try deleting a lord, all the people that come under him, they can't exist, as we made it mandatory for them to 
       -- come under a lord. It prevents the deletion of a lord until any one person comes under his jurisdiction. 
       -- And if you try deleting a person who is a lord, it will again prevent the deletion because the lord is referring back to that person_id,
       -- so the person can't be deleted. 
-- In theory, this seems like a problem, and it is, in certain contexts. 
-- But in practice, it makes perfect sense, for logical and practical reasons:
-- When a lord dies, the seat still persists, you do not erase the lordship because the current lord died, you simply appoint a new lord. 
-- Thus, the design preventing a lord from deletion is exactly what we need. 
-- ON UPDATE CASCADE allows the lord_id in the Lords table to be updated if the corresponding person_id changes, which it shouldn't, but it's there just in case.
-- ON UPDATE CASCADE allows the lord_id in the People table to be updated if the corresponding lord_id changes. 


-- ==================================================== PEOPLE ====================================================

CREATE TABLE IF NOT EXISTS People
(
    person_id INT PRIMARY KEY AUTO_INCREMENT,

    first_name VARCHAR(255) NOT NULL,
    last_name VARCHAR(255),                 -- can be unknown

    dob DATE NOT NULL,                      

    gender CHAR NOT NULL 
        CHECK(gender IN ('M', 'F')),        -- we ain't supporting LGBTQ, there are only 2 genders, periodt.

    religion VARCHAR(255),                  -- can be NULL

    father_id INT,                          -- can be unknown

    lord_id INT,                            -- except king, all other ppl have a lord, adding this constraint in alter table
                                            -- inline CHECK (column-level CHECK) can only check the column it's put with  

    social_class VARCHAR(255) DEFAULT 'Commoner'
        CHECK(social_class IN ('Commoner', 'Noble', 'Royal', 'Crown', 'Slave')),


    -- if father dies, child should continue to live, but shouldn't reference the father anymore
    FOREIGN KEY (father_id) REFERENCES People(person_id) 
        ON DELETE SET NULL 
        ON UPDATE CASCADE
);

-- ==================================================== LORDS ====================================================

CREATE TABLE IF NOT EXISTS Lords
(
    lord_id INT PRIMARY KEY AUTO_INCREMENT,

    title VARCHAR(255) NOT NULL,

    person_id INT NOT NULL UNIQUE,                          -- although a person may have multiple lordships, but we allow only one per person                      

    rank_ VARCHAR(255) NOT NULL 
        CHECK(rank_ IN ('Duke', 'Crown', 'Prince', 'Earl', 'Viscount', 'Baron', 'Knight')),

    is_hereditary BOOLEAN DEFAULT False NOT NULL,           -- can't be unknown, it's always known & predetermined

    manors_owned INT DEFAULT 0,                             -- can be unknown, not really but these records might be lost, so we allow NULL until recalculation
        CHECK(manors_owned >= 0),                           -- can't be negative

    FOREIGN KEY (person_id) REFERENCES People(person_id)    
        ON UPDATE CASCADE
);

-- ==================================================== ALTERING PEOPLE TABLE ====================================================

-- The following constraint is implemented in ALTER TABLE because of circular FK
-- We use ALTER TABLE in case of circular referencing, because if two tables refer to each other, 
-- we can't create either because each needs the other to be created.
-- So, we create the tables and add the FK constraint in ALTER TABLE after the parent table has been created.

ALTER TABLE People
ADD CONSTRAINT fk_lord_ppl 
    FOREIGN KEY (lord_id) REFERENCES Lords(lord_id)
    ON UPDATE CASCADE;

-- ==================================================== TRIGGER ON PEOPLE TABLE FOR KING TO HAVE NULL LORD ====================================================

DELIMITER $$

CREATE TRIGGER IF NOT EXISTS chk_king_null_lord
BEFORE INSERT ON People
FOR EACH ROW
BEGIN
    IF (NEW.social_class != 'Crown' AND NEW.lord_id IS NULL)               -- case 1: non-Crown trying to have NULL lord_id
    THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Only Crown can have NULL lord_id. Non-Crown must come under a lord.';
    ELSEIF (NEW.social_class = 'Crown' AND NEW.lord_id IS NOT NULL)        -- case 2: Crown trying to have non-NULL lord_id
    THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = "Crown doesn't come under any lord. Must be NULL.";
    END IF;
END$$

DELIMITER ; -- changing back

-- ==================================================== CROPS ====================================================

CREATE TABLE IF NOT EXISTS Crops
(
    crop_id INT PRIMARY KEY AUTO_INCREMENT,

    crop_name VARCHAR(255) NOT NULL,

    farthings_per_bushel INT NOT NULL
        CHECK(farthings_per_bushel > 0)
);

-- using FARTHINGS as currency unit bcz it was the smallest physical currency unit 
-- (a penny physically cut in 4 parts, each part was a FARTHING)
-- it helps avoid precision due to rounding errors found with DECIMAL calculations
-- integer math is faster

-- ==================================================== LANDS ====================================================

CREATE TABLE IF NOT EXISTS Lands
(
    land_id INT PRIMARY KEY AUTO_INCREMENT,

    fertility_level INT DEFAULT 0                       -- can be unknown
        CHECK(fertility_level >= 0 and fertility_level <= 5),

    region_id INT NOT NULL,

    area_in_acres DECIMAL(10, 2) NOT NULL 
        CHECK(area_in_acres > 0)
);

-- ==================================================== REGIONS ====================================================

CREATE TABLE IF NOT EXISTS Regions
(
    region_id INT PRIMARY KEY AUTO_INCREMENT,

    region_name VARCHAR(255) NOT NULL UNIQUE,           -- every region has a unique name

    lord_id INT NOT NULL,                               -- not UNIQUE bcz multiple regions may be supervised by the same lord

    region_type VARCHAR(255) NOT NULL 
        CHECK(region_type IN ('Province', 'Duchy', 'County', 'March', 'Barony', 'Viscounty')),

    area_in_acres DECIMAL(10, 2) NOT NULL 
        CHECK(area_in_acres > 0),

    FOREIGN KEY (lord_id) REFERENCES Lords(lord_id)
        ON UPDATE CASCADE
);

-- ==================================================== TAX PAYMENTS ====================================================

CREATE TABLE IF NOT EXISTS TaxPayments
(
    -- better to have a composite pk here instead of having tax_id
    -- bcz we need an index on region_id and year anyway, bcz practically and logically, that's how we're
    -- gonna look up the data in this table
    -- so why waste space and have extra indices

    region_id INT,

    year INT,

    tax_collected BIGINT DEFAULT 0 NOT NULL
        CHECK(tax_collected >= 0),

    tax_paid_to_crown BIGINT DEFAULT 0 NOT NULL                      -- can't be unknown, record only added after tax was paid
        CHECK(tax_paid_to_crown >= 0),

    FOREIGN KEY (region_id) REFERENCES Regions(region_id),

    PRIMARY KEY(region_id, year)
);

-- ==================================================== ALTERING LANDS TABLE ====================================================

ALTER TABLE Lands
ADD CONSTRAINT fk_region_id
    FOREIGN KEY (region_id) REFERENCES Regions(region_id)
    ON UPDATE CASCADE;

-- ==================================================== PRODUCTION ====================================================

-- Crops & Lands have a many-to-many relationship as there can be more than one type of crop on one plot of land
-- So one plot can have multiple crops & one type of crop can be on multiple plots
-- So we introduce a bridging table 'PRODUCTION', which uniquely identifies each plot-section with its crop and helps
-- calculate production in different ways: per crop, per land & crop, per land, per region, and so on.

CREATE TABLE IF NOT EXISTS Production
(
    crop_id INT,
    land_id INT,
    year INT,

    acres_planted DECIMAL(10, 2) NOT NULL
        CHECK(acres_planted >= 0),

    crop_qtt_bushels DECIMAL(10, 2) NOT NULL
        CHECK(crop_qtt_bushels >= 0),

    PRIMARY KEY (crop_id, land_id, year),

    FOREIGN KEY (crop_id) REFERENCES Crops(crop_id)
        ON UPDATE CASCADE,

    FOREIGN KEY (land_id) REFERENCES Lands(land_id)
        ON UPDATE CASCADE
);

-- ==================================================== SHOPS ====================================================

CREATE TABLE IF NOT EXISTS Shops
(
    shop_id INT PRIMARY KEY AUTO_INCREMENT,

    shop_name VARCHAR(255) NOT NULL,            -- not enforcing UNIQUE because a shop may have multiple branches

    owner_id INT NOT NULL,                      -- every shop has an owner
    region_id INT NOT NULL,                     -- a shop is always in some region

    annual_avg_farthings BIGINT DEFAULT 0          -- can be unknown & farthings were 1/4 of a pence, smallest fraction
        CHECK(annual_avg_farthings >= 0),

    year_established INT,                       -- can be NULL (maybe records were lost or sth)

    FOREIGN KEY (owner_id) REFERENCES People(person_id)
        ON UPDATE CASCADE,

    FOREIGN KEY (region_id) REFERENCES Regions(region_id)
        ON UPDATE CASCADE
);

-- ==================================================== OBLIGATIONS ====================================================

CREATE TABLE IF NOT EXISTS Obligations
(
    obligation_id INT PRIMARY KEY AUTO_INCREMENT,

    obligor_id INT,                         -- giver / jis pr obligation h
    obligee_id INT,                         -- reciever / jis ne obligation di, jo ab us duty ko recieve krega

    description VARCHAR(255) NOT NULL,

    date_fulfilled DATE,                             -- NULL if not yet fulfilled

    FOREIGN KEY (obligor_id) REFERENCES People(person_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL,

    FOREIGN KEY (obligee_id) REFERENCES People(person_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL
);

-- ============================================ ADDING TRIGGER BCZ YOU CAN'T OWE YOURSELF ============================================

DELIMITER $$

CREATE TRIGGER IF NOT EXISTS chk_not_self_oblg
BEFORE INSERT ON Obligations
FOR EACH ROW
BEGIN
    IF (NEW.obligor_id = NEW.obligee_id) 
    THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Cannot owe yourself!';
    END IF;
END$$
DELIMITER ;

-- ==================================================== GRANTS ====================================================

CREATE TABLE IF NOT EXISTS Grants
(
    grant_id INT PRIMARY KEY AUTO_INCREMENT,

    granter_id INT,             -- allowing NULL in case the person died
    grantee_id INT,

    grant_ VARCHAR(255) NOT NULL,                -- 'What' was granted

    date_granted DATE NOT NULL,

    FOREIGN KEY (granter_id) REFERENCES People(person_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL,  

    FOREIGN KEY (grantee_id) REFERENCES People(person_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL                
);

-- ============================================ ADDING TRIGGER BCZ YOU CAN'T REWARD YOURSELF ============================================

DELIMITER $$

CREATE TRIGGER IF NOT EXISTS chk_not_self_grant
BEFORE INSERT ON Grants
FOR EACH ROW
BEGIN
    IF (NEW.granter_id = NEW.grantee_id) 
    THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Cannot reward yourself!';
    END IF;
END$$

DELIMITER ;

-- ==================================================== LAND DEEDS ====================================================

CREATE TABLE IF NOT EXISTS LandDeeds
(
    sale_id INT PRIMARY KEY AUTO_INCREMENT,

    seller_id INT,                  -- allowing NULL bcz it also tracks ownership, so seller id NULL shows that the land already belonged to buyer
    buyer_id INT,                   -- allowing NULL in case the person died

    land_id INT NOT NULL,
    
    transfer_date DATE NOT NULL,             

    consideration_farthings BIGINT NOT NULL                -- In the context of medieval land deeds, "consideration" is the 
        CHECK(consideration_farthings >= 0),             -- precise historical and legal term for the price, value, 
                                                        -- or payment given in exchange for the land
        
    FOREIGN KEY (seller_id) REFERENCES People(person_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL, 

    FOREIGN KEY (buyer_id) REFERENCES People(person_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL,

    FOREIGN KEY (land_id) REFERENCES Lands(land_id)
        ON UPDATE CASCADE
);

-- ============================================ ADDING TRIGGER BCZ YOU CAN'T SELL TO YOURSELF ============================================

DELIMITER $$

CREATE TRIGGER IF NOT EXISTS chk_not_self_sell
BEFORE INSERT ON LandDeeds
FOR EACH ROW
BEGIN
    IF (NEW.seller_id = NEW.buyer_id) 
    THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Cannot sell to yourself!';
    END IF;
END$$


-- ============================================ ADDING TRIGGER FOR AUTOMATED OWNERSHIP TRANSFER ============================================

-- no longer using this trigger because we found out that land ownership had been redundant since it could be derived from LandDeeds

-- DELIMITER $$    -- changed delimeter for the time being, so that it doesn't execute the following in bits

-- CREATE TRIGGER IF NOT EXISTS trg_land_sale
-- AFTER INSERT ON LandDeeds               -- whenever a new insert takes place in LandDeeds, meaning land is sold
-- FOR EACH ROW                            -- for each inserted row in LandDeeds
-- BEGIN   -- start of trigger logic
--     UPDATE Lands 
--     SET owner_id = NEW.buyer_id 
--     WHERE land_id = NEW.land_id;
-- END$$   -- end of trigger logic

-- ============================================ ADDING TRIGGER FOR BARREN LAND DISALLOWANCE ============================================

CREATE TRIGGER IF NOT EXISTS trg_check_land_fertility

BEFORE INSERT ON Production
FOR EACH ROW
BEGIN
    DECLARE v_fertility    INT;
    DECLARE v_total_area   DECIMAL(10,2);
    DECLARE v_used_acres   DECIMAL(10,2);
 
    -- Fetch land attributes once
    SELECT fertility_level, area_in_acres
    INTO v_fertility, v_total_area
    FROM Lands
    WHERE land_id = NEW.land_id;
 
    -- Rule 1 - barren land cannot have plantation
    IF (v_fertility = 0)
    THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Barren land! Cannot be planted';        -- error message
    END IF;
 
    -- Rule 2 - total planted acres for this (land, year) must not exceed land area
    SELECT COALESCE(SUM(acres_planted), 0)                                                 
    INTO v_used_acres                                                                       -- like variables
    FROM Production             
    WHERE land_id = NEW.land_id AND year = NEW.year;                 -- the new row being inserted
 
    IF (v_used_acres + NEW.acres_planted) > v_total_area 
    THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Planted acreage exceeds land area for this (land, year)!';
    END IF;
END$$
 
DELIMITER ;