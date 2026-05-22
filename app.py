import os
import re
from functools import wraps

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-this')

# MySQL connection configuration
db_config = {
    'host': os.environ.get('DB_HOST', 'localhost'),
    'user': os.environ.get('DB_USER', 'root'),
    'password': os.environ.get('DB_PASSWORD', ""),
    'database': os.environ.get('DB_NAME', 'MedievalKingdom')
}

SCHEMA_TABLES = [
    "People",
    "Lords",
    "Crops",
    "Lands",
    "Regions",
    "TaxPayments",
    "Production",
    "Shops",
    "Obligations",
    "Grants",
    "LandDeeds",
]

TABLE_COLUMNS = {
    "People": ["person_id", "first_name", "last_name", "dob", "gender", "religion", "father_id", "lord_id", "social_class"],
    "Lords": ["lord_id", "title", "person_id", "rank_", "is_hereditary", "manors_owned"],
    "Crops": ["crop_id", "crop_name", "farthings_per_bushel"],
    "Lands": ["land_id", "fertility_level", "region_id", "area_in_acres"],
    "Regions": ["region_id", "region_name", "lord_id", "region_type", "area_in_acres"],
    "TaxPayments": ["region_id", "year", "tax_collected", "tax_paid_to_crown"],
    "Production": ["crop_id", "land_id", "year", "acres_planted", "crop_qtt_bushels"],
    "Shops": ["shop_id", "shop_name", "owner_id", "region_id", "annual_avg_farthings", "year_established"],
    "Obligations": ["obligation_id", "obligor_id", "obligee_id", "description", "date_fulfilled"],
    "Grants": ["grant_id", "granter_id", "grantee_id", "grant_", "date_granted"],
    "LandDeeds": ["sale_id", "seller_id", "buyer_id", "land_id", "transfer_date", "consideration_farthings"],
}

# Primary key column(s) for each table
TABLE_PK = {
    "People": ["person_id"],
    "Lords": ["lord_id"],
    "Crops": ["crop_id"],
    "Lands": ["land_id"],
    "Regions": ["region_id"],
    "TaxPayments": ["region_id", "year"],
    "Production": ["crop_id", "land_id", "year"],
    "Shops": ["shop_id"],
    "Obligations": ["obligation_id"],
    "Grants": ["grant_id"],
    "LandDeeds": ["sale_id"],
}

# Auto-increment (single PK, system-assigned) tables — these PKs are hidden on insert
AUTO_INCREMENT_TABLES = {"People", "Lords", "Crops", "Lands", "Regions", "Shops", "Obligations", "Grants", "LandDeeds"}

# Field metadata: type hints for the form renderer
# 'select' → enum dropdown, 'bool' → yes/no, 'date' → date input,
# 'int' → integer, 'float' → decimal, 'text' → plain text, 'fk_*' → FK reference
FIELD_META = {
    "People": {
        "person_id":    {"type": "int",    "label": "Person ID",     "readonly": True},
        "first_name":   {"type": "text",   "label": "First Name",    "required": True},
        "last_name":    {"type": "text",   "label": "Last Name"},
        "dob":          {"type": "date",   "label": "Date of Birth", "required": True},
        "gender":       {"type": "select", "label": "Gender",        "required": True, "options": ["M", "F"]},
        "religion":     {"type": "text",   "label": "Religion"},
        "father_id":    {"type": "int",    "label": "Father ID (Person ID)"},
        "lord_id":      {"type": "fk_lords", "label": "Lord"},
        "social_class": {"type": "select", "label": "Social Class",  "required": True,
                         "options": ["Commoner", "Noble", "Royal", "Crown", "Slave"]},
    },
    "Lords": {
        "lord_id":       {"type": "int",    "label": "Lord ID",       "readonly": True},
        "title":         {"type": "text",   "label": "Title",         "required": True},
        "person_id":     {"type": "fk_people", "label": "Person"},
        "rank_":         {"type": "select", "label": "Rank",          "required": True,
                          "options": ["Duke", "Crown", "Prince", "Earl", "Viscount", "Baron", "Knight"]},
        "is_hereditary": {"type": "bool",   "label": "Hereditary?",   "required": True},
        "manors_owned":  {"type": "int",    "label": "Manors Owned"},
    },
    "Crops": {
        "crop_id":             {"type": "int",   "label": "Crop ID",              "readonly": True},
        "crop_name":           {"type": "text",  "label": "Crop Name",            "required": True},
        "farthings_per_bushel":{"type": "float", "label": "Farthings per Bushel", "required": True},
    },
    "Lands": {
        "land_id":        {"type": "int",      "label": "Land ID",          "readonly": True},
        "fertility_level":{"type": "int",      "label": "Fertility (0–5)",  "required": True},
        "region_id":      {"type": "fk_regions","label": "Region"},
        "area_in_acres":  {"type": "float",    "label": "Area in Acres",    "required": True},
    },
    "Regions": {
        "region_id":    {"type": "int",    "label": "Region ID",   "readonly": True},
        "region_name":  {"type": "text",   "label": "Region Name", "required": True},
        "lord_id":      {"type": "fk_lords","label": "Lord"},
        "region_type":  {"type": "select", "label": "Region Type", "required": True,
                         "options": ["Province", "Duchy", "County", "March", "Barony", "Viscounty"]},
        "area_in_acres":{"type": "float",  "label": "Area in Acres","required": True},
    },
    "TaxPayments": {
        "region_id":        {"type": "fk_regions", "label": "Region",              "required": True},
        "year":             {"type": "int",         "label": "Year",                "required": True},
        "tax_collected":    {"type": "float",       "label": "Tax Collected (f)",   "required": True},
        "tax_paid_to_crown":{"type": "float",       "label": "Tax Paid to Crown (f)","required": True},
    },
    "Production": {
        "crop_id":          {"type": "fk_crops",  "label": "Crop",              "required": True},
        "land_id":          {"type": "fk_lands",  "label": "Land ID",           "required": True},
        "year":             {"type": "int",        "label": "Year",              "required": True},
        "acres_planted":    {"type": "float",      "label": "Acres Planted",     "required": True},
        "crop_qtt_bushels": {"type": "float",      "label": "Crop Qty (bushels)","required": True},
    },
    "Shops": {
        "shop_id":             {"type": "int",        "label": "Shop ID",                "readonly": True},
        "shop_name":           {"type": "text",       "label": "Shop Name",              "required": True},
        "owner_id":            {"type": "fk_people",  "label": "Owner (Person)"},
        "region_id":           {"type": "fk_regions", "label": "Region"},
        "annual_avg_farthings":{"type": "float",      "label": "Annual Avg Farthings"},
        "year_established":    {"type": "int",        "label": "Year Established"},
    },
    "Obligations": {
        "obligation_id": {"type": "int",       "label": "Obligation ID",  "readonly": True},
        "obligor_id":    {"type": "fk_people", "label": "Obligor (Person)","required": True},
        "obligee_id":    {"type": "fk_people", "label": "Obligee (Person)","required": True},
        "description":   {"type": "text",      "label": "Description",     "required": True},
        "date_fulfilled":{"type": "date",      "label": "Date Fulfilled"},
    },
    "Grants": {
        "grant_id":   {"type": "int",       "label": "Grant ID",          "readonly": True},
        "granter_id": {"type": "fk_people", "label": "Granter (Person)",  "required": True},
        "grantee_id": {"type": "fk_people", "label": "Grantee (Person)",  "required": True},
        "grant_":     {"type": "text",      "label": "Grant Description",  "required": True},
        "date_granted":{"type": "date",     "label": "Date Granted",       "required": True},
    },
    "LandDeeds": {
        "sale_id":                {"type": "int",       "label": "Sale ID",               "readonly": True},
        "seller_id":              {"type": "fk_people", "label": "Seller (Person)",        "required": True},
        "buyer_id":               {"type": "fk_people", "label": "Buyer (Person)",         "required": True},
        "land_id":                {"type": "fk_lands",  "label": "Land",                   "required": True},
        "transfer_date":          {"type": "date",      "label": "Transfer Date",           "required": True},
        "consideration_farthings":{"type": "float",     "label": "Price (Farthings)",       "required": True},
    },
}

TABLE_LABELS = {
    "People": "People",
    "Lords": "Lords",
    "Crops": "Crops",
    "Lands": "Lands",
    "Regions": "Regions",
    "TaxPayments": "Tax Payments",
    "Production": "Production",
    "Shops": "Shops",
    "Obligations": "Obligations",
    "Grants": "Grants",
    "LandDeeds": "Land Deeds",
}

LOGIN_USERS = {
    'high_chancellor': {
        'password': 'Chancellor123!',
        'role': 'High Chancellor',
    },
    'master_of_rolls': {
        'password': 'RollsMaster456!',
        'role': 'Master of Rolls',
    },
    'royal_scribe': {
        'password': 'subScribeToMyDB234!',
        'role': 'Royal Scribe',
    },
    'remembrancer': {
        'password': 'Remembrancer123!',
        'role': 'Remembrancer',
    },
}

ROLE_TABLE_ACCESS = {
    'High Chancellor': set(SCHEMA_TABLES),
    'Master of Rolls': set(SCHEMA_TABLES),
    'Royal Scribe': set(SCHEMA_TABLES),   # can VIEW all tables
    'Remembrancer': set(SCHEMA_TABLES),
}

# Tables each role can INSERT/UPDATE (Scribe has restricted write access)
ROLE_EDITABLE_TABLES = {
    'High Chancellor': set(SCHEMA_TABLES),
    'Master of Rolls': set(SCHEMA_TABLES),
    'Royal Scribe': {'People', 'Production', 'Shops', 'LandDeeds', 'Grants', 'Lands', 'Obligations', 'TaxPayments'},
    'Remembrancer': set(),
}

# Roles allowed to INSERT/UPDATE at all
EDITABLE_ROLES = {'High Chancellor', 'Master of Rolls', 'Royal Scribe'}

_fallback_table_cache = None


def _strip_sql_line_comments(sql_text):
    lines = []
    for line in sql_text.splitlines():
        lines.append(line.split('--', 1)[0])
    return '\n'.join(lines)


def _parse_sql_value(raw_value):
    token = raw_value.strip()
    if not token:
        return None
    upper_token = token.upper()
    if upper_token == 'NULL':
        return None
    if upper_token == 'TRUE':
        return True
    if upper_token == 'FALSE':
        return False
    if token.startswith("'") and token.endswith("'"):
        return token[1:-1].replace("''", "'")
    try:
        if '.' in token:
            return float(token)
        return int(token)
    except ValueError:
        return token


def _parse_values_block(values_sql):
    rows = []
    in_string = False
    depth = 0
    current_token = []
    current_row = []
    i = 0
    while i < len(values_sql):
        ch = values_sql[i]
        if ch == "'":
            current_token.append(ch)
            if in_string and i + 1 < len(values_sql) and values_sql[i + 1] == "'":
                current_token.append(values_sql[i + 1])
                i += 1
            else:
                in_string = not in_string
        elif not in_string and ch == '(':
            depth += 1
            if depth == 1:
                current_row = []
                current_token = []
            else:
                current_token.append(ch)
        elif not in_string and ch == ')':
            if depth == 1:
                current_row.append(_parse_sql_value(''.join(current_token)))
                rows.append(current_row)
                current_row = []
                current_token = []
            else:
                current_token.append(ch)
            depth -= 1
        elif not in_string and ch == ',' and depth == 1:
            current_row.append(_parse_sql_value(''.join(current_token)))
            current_token = []
        else:
            if depth >= 1:
                current_token.append(ch)
        i += 1
    return rows


def _load_fallback_table_cache():
    cache = {table: [] for table in SCHEMA_TABLES}
    # Track per-table auto-increment counters for PK assignment
    pk_counters = {table: 1 for table in AUTO_INCREMENT_TABLES}
    data_dir = os.path.join(os.path.dirname(__file__), 'data')
    if not os.path.isdir(data_dir):
        return cache
    insert_pattern = re.compile(
        r"INSERT\s+INTO\s+([A-Za-z_][A-Za-z0-9_]*)\s*\((.*?)\)\s*VALUES\s*(.*?);",
        re.IGNORECASE | re.DOTALL,
    )
    for file_name in os.listdir(data_dir):
        if not file_name.lower().endswith('.sql'):
            continue
        file_path = os.path.join(data_dir, file_name)
        try:
            with open(file_path, 'r', encoding='utf-8') as sql_file:
                sql_text = _strip_sql_line_comments(sql_file.read())
        except OSError:
            continue
        for match in insert_pattern.finditer(sql_text):
            table_name = match.group(1)
            if table_name not in cache:
                continue
            columns = [column.strip() for column in match.group(2).split(',')]
            value_rows = _parse_values_block(match.group(3))
            for row_values in value_rows:
                row_dict = {column: value for column, value in zip(columns, row_values)}
                for expected_column in TABLE_COLUMNS.get(table_name, []):
                    row_dict.setdefault(expected_column, None)
                # Assign synthetic auto-increment PK if the INSERT omitted it
                if table_name in AUTO_INCREMENT_TABLES:
                    pk_col = TABLE_PK[table_name][0]
                    if row_dict.get(pk_col) is None:
                        row_dict[pk_col] = pk_counters[table_name]
                        pk_counters[table_name] += 1
                cache[table_name].append(row_dict)
    return cache


def get_fallback_rows(table_name):
    global _fallback_table_cache
    if _fallback_table_cache is None:
        _fallback_table_cache = _load_fallback_table_cache()
    return list(_fallback_table_cache.get(table_name, []))


def _safe_sort_value(value):
    if value is None:
        return ''
    return str(value).lower()


def login_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if 'username' not in session:
            return redirect(url_for('login', next=request.path))
        return view_function(*args, **kwargs)
    return wrapped_view


def current_user_label():
    return session.get('display_name', 'Guest')


def current_user_role():
    return session.get('role', 'Guest')


def can_access_table(table_name):
    role = current_user_role()
    return table_name in ROLE_TABLE_ACCESS.get(role, set())


def can_edit(table_name=None):
    role = current_user_role()
    if role not in EDITABLE_ROLES:
        return False
    if table_name:
        return table_name in ROLE_EDITABLE_TABLES.get(role, set())
    return True


@app.before_request
def load_current_user():
    g.current_user = current_user_label()
    g.current_role = current_user_role()


@app.context_processor
def inject_user_context():
    return {
        'current_user': current_user_label(),
        'current_role': current_user_role(),
        'is_logged_in': 'username' in session,
        'role_tables': sorted(ROLE_TABLE_ACCESS.get(current_user_role(), set())),
        'all_tables': SCHEMA_TABLES,
        'can_edit': can_edit,  # callable — pass table_name for per-table check
    }


def get_db_connection():
    try:
        connection = mysql.connector.connect(**db_config)
        return connection
    except Error as e:
        print(f"Error while connecting to MySQL: {e}")
        return None


def execute_query(query, params=None, fetch=True):
    """Read-only queries — returns list of rows or None on failure."""
    connection = get_db_connection()
    if not connection:
        return None
    try:
        cursor = connection.cursor(dictionary=True)
        if params is not None:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        if fetch:
            result = cursor.fetchall()
        else:
            connection.commit()
            result = cursor.rowcount
        cursor.close()
        connection.close()
        return result
    except Error as e:
        print(f"Error executing query: {e}")
        try:
            connection.rollback()
            connection.close()
        except Exception:
            pass
        return None


def db_write(query, params=None):
    """Write query — returns (rowcount, error_message). error_message is None on success."""
    connection = get_db_connection()
    if not connection:
        return None, "Could not connect to the database."
    try:
        cursor = connection.cursor(dictionary=True)
        if params is not None:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        connection.commit()
        rowcount = cursor.rowcount
        cursor.close()
        connection.close()
        return rowcount, None
    except Error as e:
        err_msg = str(e)
        print(f"DB write error: {err_msg}")
        try:
            connection.rollback()
            connection.close()
        except Exception:
            pass
        return None, err_msg


def get_schema_overview():
    connection = get_db_connection()
    if not connection:
        table_counts = []
        total_records = 0
        for table_name in SCHEMA_TABLES:
            count = len(get_fallback_rows(table_name))
            table_counts.append({'name': table_name, 'count': count})
            total_records += count
        return {
            "total_tables": len(SCHEMA_TABLES),
            "table_counts": table_counts,
            "total_records": total_records,
        }
    table_counts = []
    total_records = 0
    try:
        cursor = connection.cursor(dictionary=True)
        for table_name in SCHEMA_TABLES:
            cursor.execute(f"SELECT COUNT(*) AS count FROM {table_name}")
            count = cursor.fetchone()["count"]
            table_counts.append({"name": table_name, "count": count})
            total_records += count
        cursor.close()
        connection.close()
        return {
            "total_tables": len(SCHEMA_TABLES),
            "table_counts": table_counts,
            "total_records": total_records,
        }
    except Error as e:
        print(f"Error collecting schema overview: {e}")
        return {"total_tables": len(SCHEMA_TABLES), "table_counts": [], "total_records": 0}


def fetch_table_rows(table_name, search_text="", filter_value=""):
    if table_name not in TABLE_COLUMNS:
        return [], []
    columns = TABLE_COLUMNS[table_name]
    select_columns = ", ".join(columns)
    query = f"SELECT {select_columns} FROM {table_name}"
    params = []

    # Build WHERE only — no ORDER BY, rows come back in natural PK order
    TEXT_SKIP = {"person_id","lord_id","crop_id","land_id","region_id","shop_id",
                 "obligation_id","grant_id","sale_id","year","farthings_per_bushel",
                 "area_in_acres","tax_collected","tax_paid_to_crown","acres_planted",
                 "crop_qtt_bushels","annual_avg_farthings","consideration_farthings","manors_owned"}

    if table_name == "People":
        where = []
        if search_text:
            where.append("(first_name LIKE %s OR last_name LIKE %s)")
            params.extend([f"%{search_text}%", f"%{search_text}%"])
        if filter_value:
            where.append("social_class = %s")
            params.append(filter_value)
        if where:
            query += " WHERE " + " AND ".join(where)
    elif table_name == "Lords":
        where = []
        if search_text:
            where.append("title LIKE %s")
            params.append(f"%{search_text}%")
        if filter_value:
            where.append("rank_ = %s")
            params.append(filter_value)
        if where:
            query += " WHERE " + " AND ".join(where)
    elif table_name == "Regions":
        where = []
        if search_text:
            where.append("region_name LIKE %s")
            params.append(f"%{search_text}%")
        if filter_value:
            where.append("region_type = %s")
            params.append(filter_value)
        if where:
            query += " WHERE " + " AND ".join(where)
    else:
        if search_text and columns:
            first_text_col = next((col for col in columns
                                   if not col.endswith("_id") and col not in TEXT_SKIP), None)
            if first_text_col:
                query += f" WHERE {first_text_col} LIKE %s"
                params.append(f"%{search_text}%")

    rows = execute_query(query, params if params else None)
    if rows is not None:
        return rows, columns

    # --- fallback: SQL file cache (no DB connection) ---
    fallback_rows = get_fallback_rows(table_name)
    if table_name == 'People':
        if search_text:
            needle = search_text.lower()
            fallback_rows = [r for r in fallback_rows
                             if needle in str(r.get('first_name','')).lower()
                             or needle in str(r.get('last_name','')).lower()]
        if filter_value:
            fallback_rows = [r for r in fallback_rows if str(r.get('social_class','')) == filter_value]
    elif table_name == 'Lords':
        if search_text:
            needle = search_text.lower()
            fallback_rows = [r for r in fallback_rows if needle in str(r.get('title','')).lower()]
        if filter_value:
            fallback_rows = [r for r in fallback_rows if str(r.get('rank_','')) == filter_value]
    elif table_name == 'Regions':
        if search_text:
            needle = search_text.lower()
            fallback_rows = [r for r in fallback_rows if needle in str(r.get('region_name','')).lower()]
        if filter_value:
            fallback_rows = [r for r in fallback_rows if str(r.get('region_type','')) == filter_value]
    else:
        if search_text and columns:
            first_text_col = next((col for col in columns
                                   if not col.endswith("_id") and col not in TEXT_SKIP), None)
            if first_text_col:
                needle = search_text.lower()
                fallback_rows = [r for r in fallback_rows
                                 if needle in str(r.get(first_text_col,'')).lower()]
    # No sorting — preserve insertion order from SQL files
    return fallback_rows, columns


def get_table_filters(table_name):
    if table_name == "People":
        return ["Commoner", "Noble", "Royal", "Crown", "Slave"]
    if table_name == "Lords":
        return ["Duke", "Crown", "Prince", "Earl", "Viscount", "Baron", "Knight"]
    if table_name == "Regions":
        return ["Province", "Duchy", "County", "March", "Barony", "Viscounty"]
    return []


def get_fk_options():
    """Return lookup dicts for FK dropdowns."""
    options = {}
    options['lords'] = execute_query("SELECT lord_id, title FROM Lords ORDER BY title") or get_fallback_rows('Lords')
    options['people'] = execute_query("SELECT person_id, first_name, last_name FROM People ORDER BY first_name, last_name") or get_fallback_rows('People')
    options['regions'] = execute_query("SELECT region_id, region_name FROM Regions ORDER BY region_name") or get_fallback_rows('Regions')
    options['crops'] = execute_query("SELECT crop_id, crop_name FROM Crops ORDER BY crop_name") or get_fallback_rows('Crops')
    options['lands'] = execute_query("SELECT land_id, region_id, area_in_acres FROM Lands ORDER BY land_id") or get_fallback_rows('Lands')
    return options


def get_record_by_pk(table_name, pk_values):
    """Fetch a single record by its composite PK values (list, matching TABLE_PK order)."""
    pk_cols = TABLE_PK[table_name]
    where = " AND ".join(f"{col} = %s" for col in pk_cols)
    cols = ", ".join(TABLE_COLUMNS[table_name])
    rows = execute_query(f"SELECT {cols} FROM {table_name} WHERE {where}", pk_values)
    if rows:
        return rows[0]
    # fallback
    fallback = get_fallback_rows(table_name)
    for row in fallback:
        if all(str(row.get(col, '')) == str(val) for col, val in zip(pk_cols, pk_values)):
            return row
    return None


def pk_values_from_args(table_name):
    """Extract PK values from query args."""
    pk_cols = TABLE_PK[table_name]
    vals = []
    for col in pk_cols:
        v = request.args.get(col, '').strip()
        if not v:
            return None
        vals.append(v)
    return vals


# ==================== ROUTES ====================

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'username' in session:
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = LOGIN_USERS.get(username)
        if not user or user['password'] != password:
            flash('Invalid credentials. Check the chosen user and password.', 'error')
            return render_template('login.html', users=LOGIN_USERS)
        session['username'] = username
        session['display_name'] = username.replace('_', ' ').title()
        session['role'] = user['role']
        flash(f'Logged in as {session["display_name"]} ({user["role"]}).', 'success')
        next_page = request.args.get('next') or url_for('index')
        return redirect(next_page)
    return render_template('login.html', users=LOGIN_USERS)


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))


@app.route('/')
@login_required
def index():
    try:
        schema_overview = get_schema_overview()
        regions_result = execute_query("""
            SELECT region_name AS region, area_in_acres AS area
            FROM Regions ORDER BY area_in_acres DESC, region_name
        """)
        if regions_result is None:
            regions_result = [
                {'region': r.get('region_name'), 'area': r.get('area_in_acres')}
                for r in sorted(get_fallback_rows('Regions'),
                    key=lambda r: (-(float(r.get('area_in_acres')) if r.get('area_in_acres') is not None else 0), _safe_sort_value(r.get('region_name'))))
            ]
        regions_data = [{'region': r['region'], 'area': float(r['area'])} for r in (regions_result or [])]
        return render_template('index.html',
            total_tables=schema_overview['total_tables'],
            total_records=schema_overview['total_records'],
            table_counts=schema_overview['table_counts'],
            regions_data=regions_data)
    except Exception as e:
        flash(f'Error loading dashboard: {str(e)}', 'error')
        return render_template('index.html', total_tables=0, total_records=0, table_counts=[], regions_data=[])


@app.route('/tables')
@login_required
def tables_index():
    return render_template('kingdoms.html', tables=SCHEMA_TABLES, table_labels=TABLE_LABELS)


@app.route('/table/<table_name>')
@login_required
def browse_table(table_name):
    if table_name not in TABLE_COLUMNS:
        flash('Unknown table requested', 'error')
        return redirect(url_for('tables_index'))
    if not can_access_table(table_name):
        flash('Your royal clearance does not permit access to that table.', 'error')
        return redirect(url_for('index'))
    search = request.args.get('search', '').strip()
    filter_value = request.args.get('filter', '').strip()
    rows, columns = fetch_table_rows(table_name, search, filter_value)
    filters = get_table_filters(table_name)
    pk_cols = TABLE_PK[table_name]
    return render_template('kingdoms.html',
        table_name=table_name,
        table_label=TABLE_LABELS[table_name],
        columns=columns,
        rows=rows,
        search=search,
        filter_value=filter_value,
        filters=filters,
        tables=SCHEMA_TABLES,
        table_labels=TABLE_LABELS,
        pk_cols=pk_cols,
    )


@app.route('/table/<table_name>/manage', methods=['GET', 'POST'])
@login_required
def manage_record(table_name):
    if table_name not in TABLE_COLUMNS:
        flash('Unknown table.', 'error')
        return redirect(url_for('tables_index'))
    if not can_access_table(table_name):
        flash('Your royal clearance does not permit access to that table.', 'error')
        return redirect(url_for('index'))
    if not can_edit(table_name):
        flash('Your royal office may view records, but cannot add or update them.', 'error')
        return redirect(url_for('browse_table', table_name=table_name))

    columns = TABLE_COLUMNS[table_name]
    pk_cols = TABLE_PK[table_name]
    field_meta = FIELD_META.get(table_name, {})
    fk_options = get_fk_options()
    selected_record = None
    is_edit = False

    if request.method == 'POST':
        action = request.form.get('_action', 'save')
        form_data = {col: request.form.get(col, '').strip() for col in columns}

        # Determine insert vs update
        pk_vals_raw = [form_data.get(col, '') for col in pk_cols]
        is_update = all(v for v in pk_vals_raw) and table_name in AUTO_INCREMENT_TABLES and all(
            form_data.get(col) for col in pk_cols)

        # For composite PK tables (TaxPayments, Production) check if record exists
        if table_name not in AUTO_INCREMENT_TABLES:
            existing = get_record_by_pk(table_name, pk_vals_raw) if all(pk_vals_raw) else None
            is_update = existing is not None

        # Convert empty strings to None
        cleaned = {}
        for col in columns:
            val = form_data[col].strip() if form_data[col] else ''
            meta = field_meta.get(col, {})
            if val == '':
                cleaned[col] = None
            elif meta.get('type') == 'bool':
                cleaned[col] = 1 if val in ('1', 'true', 'True', 'yes') else 0
            else:
                cleaned[col] = val

        if is_update:
            non_pk = [col for col in columns if col not in pk_cols]
            set_clause = ", ".join(f"{col} = %s" for col in non_pk)
            where_clause = " AND ".join(f"{col} = %s" for col in pk_cols)
            params = [cleaned[col] for col in non_pk] + [cleaned[col] for col in pk_cols]
            result, err = db_write(f"UPDATE {table_name} SET {set_clause} WHERE {where_clause}", params)
            if result is None:
                flash(f'Could not update record: {err}', 'error')
                selected_record = cleaned
                is_edit = True
            else:
                flash(f'Record updated successfully in {TABLE_LABELS[table_name]}.', 'success')
                return redirect(url_for('manage_record', table_name=table_name))
        else:
            # Insert — skip auto-increment PK
            if table_name in AUTO_INCREMENT_TABLES:
                insert_cols = [col for col in columns if col not in pk_cols]
            else:
                insert_cols = columns
            col_clause = ", ".join(insert_cols)
            val_clause = ", ".join(["%s"] * len(insert_cols))
            params = [cleaned[col] for col in insert_cols]
            result, err = db_write(f"INSERT INTO {table_name} ({col_clause}) VALUES ({val_clause})", params)
            if result is None:
                flash(f'Could not insert record: {err}', 'error')
                selected_record = cleaned
                is_edit = False
            else:
                flash(f'New record added to {TABLE_LABELS[table_name]}.', 'success')
                return redirect(url_for('manage_record', table_name=table_name))

    elif request.method == 'GET':
        pk_vals = pk_values_from_args(table_name)
        if pk_vals:
            selected_record = get_record_by_pk(table_name, pk_vals)
            is_edit = selected_record is not None

    rows, _ = fetch_table_rows(table_name)

    return render_template('record_manage.html',
        table_name=table_name,
        table_label=TABLE_LABELS[table_name],
        columns=columns,
        pk_cols=pk_cols,
        field_meta=field_meta,
        fk_options=fk_options,
        rows=rows,
        selected_record=selected_record,
        is_edit=is_edit,
        auto_increment=table_name in AUTO_INCREMENT_TABLES,
    )


# Legacy redirect for old region manage URL
@app.route('/regions/manage', methods=['GET', 'POST'])
@login_required
def manage_regions():
    return redirect(url_for('manage_record', table_name='Regions', **request.args.to_dict()))


@app.route('/people')
@login_required
def browse_people():
    return redirect(url_for('browse_table', table_name='People', **request.args.to_dict(flat=True)))

@app.route('/regions')
@login_required
def browse_regions():
    return redirect(url_for('browse_table', table_name='Regions', **request.args.to_dict(flat=True)))

@app.route('/lords')
@login_required
def browse_lords():
    return redirect(url_for('browse_table', table_name='Lords', **request.args.to_dict(flat=True)))

@app.route('/kingdoms')
@login_required
def browse_kingdoms():
    return redirect(url_for('browse_table', table_name='Regions'))


# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(error):
    return render_template('500.html'), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
