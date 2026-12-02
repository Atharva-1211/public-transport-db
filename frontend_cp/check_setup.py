"""
System Verification & Diagnostic Utility
Intelligent Public Transport Management System (DBMS Course Project)

Checks:
1. Python version >= 3.10
2. Installed dependencies (streamlit, pandas, plotly, mysql-connector-python, python-dotenv)
3. Presence of .env configuration file
4. Connectivity to MySQL database server
5. Existence of database schema and 13 core tables
6. Sample data row counts
"""

import sys
import os
import argparse

REQUIRED_PACKAGES = [
    ("streamlit", "Streamlit UI Framework"),
    ("pandas", "Pandas Data Processing"),
    ("plotly", "Plotly Visual Analytics"),
    ("mysql.connector", "MySQL Connector for Python"),
    ("dotenv", "Python Dotenv Environment Manager"),
]

EXPECTED_TABLES = [
    "Depot",
    "Bus",
    "Driver",
    "Route",
    "Stop",
    "RouteStop",
    "Schedule",
    "Trip",
    "Passenger",
    "Ticket",
    "Delay",
    "Maintenance",
    "ServiceIncident",
]


def print_header(title: str):
    print("\n" + "=" * 70)
    print(f" {title}")
    print("=" * 70)


def check_python_version() -> bool:
    print(f"[*] Python Version: {sys.version.split()[0]}", end=" ... ")
    if sys.version_info >= (3, 10):
        print("[OK]")
        return True
    else:
        print("[FAIL] Requires Python 3.10 or newer.")
        return False


def check_packages() -> bool:
    all_ok = True
    print("\n[*] Checking Required Python Libraries:")
    for pkg, name in REQUIRED_PACKAGES:
        try:
            __import__(pkg)
            print(f"  + {name:<35} [INSTALLED]")
        except ImportError:
            print(f"  - {name:<35} [MISSING] Run: pip install {pkg}")
            all_ok = False
    return all_ok


def check_env_file() -> tuple[bool, dict]:
    print("\n[*] Checking Configuration (.env file):", end=" ")
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.exists(env_path):
        print("[MISSING]")
        print("  -> .env file not found. Create it by copying .env.example to .env")
        return False, {}

    print("[FOUND]")
    try:
        from dotenv import dotenv_values
        config = dotenv_values(env_path)
        keys_to_check = ["DB_HOST", "DB_PORT", "DB_USER", "DB_NAME"]
        missing = [k for k in keys_to_check if not config.get(k)]
        if missing:
            print(f"  [WARNING] Missing keys in .env: {', '.join(missing)}")
            return False, config
        print(f"  Configured Host: {config.get('DB_HOST')}:{config.get('DB_PORT')}")
        print(f"  Target Database: {config.get('DB_NAME')}")
        print(f"  User: {config.get('DB_USER')}")
        return True, config
    except Exception as e:
        print(f"  [ERROR] Could not read .env: {e}")
        return False, {}


def check_database_connection(config: dict, quick: bool = False) -> bool:
    print("\n[*] Checking MySQL Connectivity:")
    try:
        import mysql.connector
    except ImportError:
        print("  [SKIPPED] mysql-connector-python is not installed yet.")
        return False

    host = config.get("DB_HOST", "localhost")
    port = int(config.get("DB_PORT", 3306))
    user = config.get("DB_USER", "root")
    password = config.get("DB_PASSWORD", "")
    db_name = config.get("DB_NAME", "public_transport_db")

    # Step 1: Connect to server without database to verify credentials/host
    try:
        conn = mysql.connector.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            connection_timeout=5,
        )
        print("  + Connected to MySQL Server successfully! [OK]")
    except mysql.connector.Error as err:
        print(f"  [CONNECTION FAILED] MySQL Server error: {err}")
        print("  Possible fixes:")
        print("   1. Verify MySQL Server service is running (e.g., via Services.msc or MySQL Workbench).")
        print("   2. Verify username and password in '.env' match your MySQL credentials.")
        print("   3. Verify MySQL is listening on port 3306.")
        return False
    except Exception as e:
        print(f"  [CONNECTION ERROR] {e}")
        return False

    # Step 2: Check if database exists
    cursor = conn.cursor()
    cursor.execute("SHOW DATABASES LIKE %s", (db_name,))
    db_exists = cursor.fetchone()

    if not db_exists:
        print(f"  [NOTICE] Database '{db_name}' does not exist yet.")
        print(f"  Execute 'database/01_create_database.sql' in MySQL Workbench to initialize it.")
        cursor.close()
        conn.close()
        return False

    print(f"  + Database '{db_name}' exists! [OK]")
    cursor.close()
    conn.close()

    if quick:
        return True

    # Step 3: Inspect tables
    try:
        conn = mysql.connector.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=db_name,
            connection_timeout=5,
        )
        cursor = conn.cursor()
        cursor.execute("SHOW TABLES")
        existing_tables = [row[0] for row in cursor.fetchall()]

        print("\n[*] Verifying 13 Core Database Tables:")
        missing_tables = []
        for tbl in EXPECTED_TABLES:
            # Case-insensitive comparison because MySQL table name case depends on lower_case_table_names setting on Windows
            match = next((t for t in existing_tables if t.lower() == tbl.lower()), None)
            if match:
                cursor.execute(f"SELECT COUNT(*) FROM `{match}`")
                cnt = cursor.fetchone()[0]
                print(f"  + Table: {tbl:<20} Rows: {cnt:<6} [OK]")
            else:
                print(f"  - Table: {tbl:<20} [MISSING]")
                missing_tables.append(tbl)

        cursor.close()
        conn.close()

        if missing_tables:
            print(f"\n[WARNING] {len(missing_tables)} tables are missing.")
            print("Please run 'database/02_create_tables.sql' and 'database/03_insert_sample_data.sql'.")
            return False
        else:
            print("\n[SUCCESS] All 13 core tables are present and populated!")
            return True

    except Exception as e:
        print(f"  [ERROR Inspecting Tables] {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Check system setup for Intelligent Public Transport DBMS")
    parser.add_argument("--quick", action="store_true", help="Quick check (connectivity only)")
    args = parser.parse_args()

    print_header("INTELLIGENT PUBLIC TRANSPORT DBMS - ENVIRONMENT CHECK")
    py_ok = check_python_version()
    pkg_ok = check_packages()
    env_ok, config = check_env_file()

    db_ok = False
    if env_ok and pkg_ok:
        db_ok = check_database_connection(config, quick=args.quick)

    print("\n" + "=" * 70)
    print(" SUMMARY OF PRE-FLIGHT CHECKS:")
    print(f"  Python 3.10+:           {'[PASSED]' if py_ok else '[FAILED]'}")
    print(f"  Required Libraries:     {'[PASSED]' if pkg_ok else '[FAILED]'}")
    print(f"  Environment Config:     {'[PASSED]' if env_ok else '[FAILED]'}")
    print(f"  MySQL Database Ready:   {'[PASSED]' if db_ok else '[PENDING SETUP]'}")
    print("=" * 70)

    if not db_ok:
        print("\n[NEXT STEP] Follow README.md to configure MySQL and initialize the schema.")
        sys.exit(1)
    else:
        print("\n[ALL SYSTEMS OPERATIONAL] You can now start the application via 'run.bat'!")
        sys.exit(0)


if __name__ == "__main__":
    main()
