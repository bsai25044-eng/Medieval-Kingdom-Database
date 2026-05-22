-- ====================================================
-- FILE: main.sql
-- DESCRIPTION: Main installation script for Medieval Kingdom Database
-- USAGE: mysql -u username -p < main.sql
--        OR within MySQL: source main.sql
-- ====================================================

-- ====================================================
-- Drop and recreate database
-- ====================================================
DROP DATABASE IF EXISTS MedievalKingdom;
CREATE DATABASE IF NOT EXISTS MedievalKingdom;
USE MedievalKingdom;

-- ====================================================
-- Create schema (tables, constraints, triggers)
-- ====================================================
source schema.sql;

-- ====================================================
-- Sample data (hierarchical order)
-- ====================================================

-- Core tables (no dependencies)
source data/Crops.sql;

-- People and Lords (circular FK, inserted hierarchically)
source data/People_and_Lords.sql;

-- Regions (depends on Lords)
source data/Regions.sql;

-- Lands (depends on People and Regions)
source data/Lands.sql;

-- Production (depends on Crops and Lands)
source data/Production.sql;

-- Shops (depends on People and Regions)
source data/Shops.sql;

-- Obligations (depends on People)
source data/Obligations.sql;

-- Grants (depends on People)
source data/Grants.sql;

-- LandDeeds (depends on People and Lands)
source data/LandDeeds.sql;

-- TaxPayments (depends on Regions)
source data/TaxPayments.sql;

-- CREATE ROLES
source RBAC.sql;

