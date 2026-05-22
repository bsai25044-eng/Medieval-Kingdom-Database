# Medieval Kingdom Database Makefile
# MySQL with no root password

DB_NAME = MedievalKingdom
DB_USER = root

# Install the database
install:
	@echo "📦 Installing Medieval Kingdom Database..."
	mysql -e "DROP DATABASE IF EXISTS $(DB_NAME);"
	mysql -e "CREATE DATABASE $(DB_NAME);"
	@echo "✅ Schema created..."
	mysql  $(DB_NAME) < schema.sql
	@echo "✅ Crops..."
	mysql  $(DB_NAME) < data/Crops.sql
	@echo "✅ People and Lords..."
	mysql  $(DB_NAME) < data/People_and_Lords.sql
	@echo "✅ Regions..."
	mysql  $(DB_NAME) < data/Regions.sql
	@echo "✅ Lands..."
	mysql  $(DB_NAME) < data/Lands.sql
	@echo "✅ Production..."
	mysql  $(DB_NAME) < data/Production.sql
	@echo "✅ Shops..."
	mysql  $(DB_NAME) < data/Shops.sql
	@echo "✅ Obligations..."
	mysql  $(DB_NAME) < data/Obligations.sql
	@echo "✅ Grants..."
	mysql  $(DB_NAME) < data/Grants.sql
	@echo "✅ LandDeeds..."
	mysql  $(DB_NAME) < data/LandDeeds.sql
	@echo "✅ TaxPayments..."
	mysql  $(DB_NAME) < data/TaxPayments.sql
	@echo "🎉 Medieval Kingdom Database installed successfully!"
	@echo "✅ RBAC..."
	mysql $(DB_NAME) < RBAC.sql
	@echo "🎉 Medieval Kingdom Roles created successfully!"

# Remove the database
drop:
	@echo "🗑️ Dropping database..."
	mysql -e "DROP DATABASE IF EXISTS $(DB_NAME);"
	@echo "✅ Database dropped!"

# Reinstall (drop + install)
reinstall: drop install
	@echo "🔄 Database reinstalled!"

# Check if database exists
check:
	mysql -e "SHOW DATABASES LIKE '$(DB_NAME)';"

# Show all tables
tables:
	@echo "📋 Tables in $(DB_NAME):"
	mysql  $(DB_NAME) -e "SHOW TABLES;"

# Count rows in main tables
counts:
	@echo "📊 Row Counts:"
	@echo "People: $$(mysql  $(DB_NAME) -sN -e "SELECT COUNT(*) FROM People;")"
	@echo "Lords: $$(mysql  $(DB_NAME) -sN -e "SELECT COUNT(*) FROM Lords;")"
	@echo "Regions: $$(mysql  $(DB_NAME) -sN -e "SELECT COUNT(*) FROM Regions;")"
	@echo "Lands: $$(mysql  $(DB_NAME) -sN -e "SELECT COUNT(*) FROM Lands;")"
	@echo "Crops: $$(mysql  $(DB_NAME) -sN -e "SELECT COUNT(*) FROM Crops;")"
	@echo "Production: $$(mysql  $(DB_NAME) -sN -e "SELECT COUNT(*) FROM Production;")"
	@echo "Shops: $$(mysql  $(DB_NAME) -sN -e "SELECT COUNT(*) FROM Shops;")"
	@echo "Obligations: $$(mysql  $(DB_NAME) -sN -e "SELECT COUNT(*) FROM Obligations;")"
	@echo "Grants: $$(mysql  $(DB_NAME) -sN -e "SELECT COUNT(*) FROM Grants;")"
	@echo "LandDeeds: $$(mysql  $(DB_NAME) -sN -e "SELECT COUNT(*) FROM LandDeeds;")"
	@echo "TaxPayments: $$(mysql  $(DB_NAME) -sN -e "SELECT COUNT(*) FROM TaxPayments;")"
	
# Show verification summary
verify:
	@echo "🔍 Verification Summary:"
	mysql  $(DB_NAME) -e "SELECT (SELECT COUNT(*) FROM People) AS TotalPeople, (SELECT COUNT(*) FROM Lords) AS TotalLords, (SELECT COUNT(*) FROM Regions) AS TotalRegions, (SELECT COUNT(*) FROM Production) AS TotalProduction;"

# Help menu
help:
	@echo "═══════════════════════════════════════════════════════════"
	@echo "🏰 Medieval Kingdom Database Commands"
	@echo "═══════════════════════════════════════════════════════════"
	@echo "  make install   - Install/Reinstall database"
	@echo "  make drop      - Delete database"
	@echo "  make reinstall - Drop and reinstall"
	@echo "  make check     - Check if database exists"
	@echo "  make tables    - Show all tables"
	@echo "  make counts    - Show row counts"
	@echo "  make verify    - Quick verification summary"
	@echo "  make help      - Show this menu"
	@echo "═══════════════════════════════════════════════════════════"

.DEFAULT_GOAL := help