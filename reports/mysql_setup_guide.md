# MySQL Database Setup & Loading Guide

### Current Connection Status
- **Status:** Offline / Not Connected
- **Detail:** Missing MySQL connection parameters (MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD).

The data engineering pipeline has successfully gathered, processed, and validated all tabular datasets in `data/processed/`.
To load them into MySQL 8.0, follow these steps:

---

## 1. Prerequisites
Ensure MySQL 8.0 server is installed and running:
```bash
# Verify MySQL service status (Windows PowerShell)
Get-Service -Name MySQL*
# Or start MySQL service
net start MySQL80
```

## 2. Configure Credentials
Create a `.env` file in the project root:
```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_actual_password
MYSQL_DATABASE=bengaluru_festival_demand
LOG_LEVEL=INFO
```

## 3. Automated Loading
Once `.env` is configured, run:
```bash
python scripts/08_load_mysql.py
```

## 4. Manual SQL Loading (Alternative)
You can also run the SQL scripts directly using the MySQL CLI:
```bash
mysql -u root -p < sql/01_create_database.sql
mysql -u root -p bengaluru_festival_demand < sql/02_create_tables.sql
mysql -u root -p bengaluru_festival_demand < sql/03_indexes.sql
mysql -u root -p bengaluru_festival_demand < sql/05_data_dictionary.sql
```
And import the CSV files from `data/processed/` using MySQL `LOAD DATA INFILE`.
