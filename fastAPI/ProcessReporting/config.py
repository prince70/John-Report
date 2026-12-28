# # config.py
#
# # SQL Server 连接配置
# HOSTNAME = '192.168.41.57'      # 数据库服务器地址
# DATABASE = 'department2020'           # 数据库名
# USERNAME = 'sa'             # 登录用户名
# PASSWORD = '3518i'           # 登录密码
#
# # SQLAlchemy 数据库 URI（用于 Flask-SQLAlchemy）
# SQLALCHEMY_DATABASE_URI = (
#     f"mssql+pyodbc://{USERNAME}:{PASSWORD}@{HOSTNAME}/{DATABASE}"
#     "?driver=ODBC+Driver+17+for+SQL+Server"
# )
#
# # SQLAlchemy 配置
# SQLALCHEMY_TRACK_MODIFICATIONS = False
#
# # pyodbc 单独连接字符串（供 CDC 或自定义 pyodbc 使用）
# PYODBC_CONN_STR = (
#     f"DRIVER={{ODBC Driver 17 for SQL Server}};"
#     f"SERVER={HOSTNAME};"
#     f"DATABASE={DATABASE};"
#     f"UID={USERNAME};"
#     f"PWD={PASSWORD}"
# )
#
#
# # 数据库 2
# # config.py
#
# # SQL Server 连接配置
# HOSTNAME = '192.168.10.200'      # 数据库服务器地址
# DATABASE = 'APS_SUO'           # 数据库名
# USERNAME = 'sa'             # 登录用户名
# PASSWORD = '5tgb^YHN7ujm*IK<'           # 登录密码
#
# # SQLAlchemy 数据库 URI（用于 Flask-SQLAlchemy）
# SQLALCHEMY_DATABASE_URI2 = (
#     f"mssql+pyodbc://{USERNAME}:{PASSWORD}@{HOSTNAME}/{DATABASE}"
#     "?driver=ODBC+Driver+17+for+SQL+Server"
# )
#
# # SQLAlchemy 配置
# SQLALCHEMY_TRACK_MODIFICATIONS2 = False
#
# # pyodbc 单独连接字符串（供 CDC 或自定义 pyodbc 使用）
# PYODBC_CONN_STR2 = (
#     f"DRIVER={{ODBC Driver 17 for SQL Server}};"
#     f"SERVER={HOSTNAME};"
#     f"DATABASE={DATABASE};"
#     f"UID={USERNAME};"
#     f"PWD={PASSWORD}"
# )

# ================== 数据库 1 ==================
HOSTNAME_1 = '192.168.41.57'
DATABASE_1 = 'department2020'
USERNAME_1 = 'sa'
PASSWORD_1 = '3518i'

SQLALCHEMY_DATABASE_URI_1 = (
    f"mssql+pyodbc://{USERNAME_1}:{PASSWORD_1}@{HOSTNAME_1}/{DATABASE_1}"
    "?driver=ODBC+Driver+17+for+SQL+Server"
)

PYODBC_CONN_STR_1 = (
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={HOSTNAME_1};DATABASE={DATABASE_1};UID={USERNAME_1};PWD={PASSWORD_1}"
)


# ================== 数据库 2 ==================
HOSTNAME_2 = '192.168.10.200'
DATABASE_2 = 'APS_SUO'
USERNAME_2 = 'sa'
PASSWORD_2 = '5tgb^YHN7ujm*IK<'

SQLALCHEMY_DATABASE_URI_2 = (
    f"mssql+pyodbc://{USERNAME_2}:{PASSWORD_2}@{HOSTNAME_2}/{DATABASE_2}"
    "?driver=ODBC+Driver+17+for+SQL+Server"
)

PYODBC_CONN_STR_2 = (
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={HOSTNAME_2};DATABASE={DATABASE_2};UID={USERNAME_2};PWD={PASSWORD_2}"
)


# # ================== 数据库 3 ==================
# HOSTNAME_3 = '192.168.1.1'
# DATABASE_3 = 'huayueerp'
# USERNAME_3 = 'sa'
# PASSWORD_3 = '3518i'
#
# SQLALCHEMY_DATABASE_URI_3 = (
#     f"mssql+pyodbc://{USERNAME_3}:{PASSWORD_3}@{HOSTNAME_3}/{DATABASE_3}"
#     "?driver=ODBC+Driver+17+for+SQL+Server"
# )
#
# PYODBC_CONN_STR_3 = (
#     f"DRIVER={{ODBC Driver 17 for SQL Server}};"
#     f"SERVER={HOSTNAME_3};DATABASE={DATABASE_3};UID={USERNAME_3};PWD={PASSWORD_3}"
# )
#
#
# SQLALCHEMY_TRACK_MODIFICATIONS = False
# ================== 数据库 3（SQL Server 2000）==================
HOSTNAME_3 = '192.168.1.1'
DATABASE_3 = 'huayueerp'
USERNAME_3 = 'sa'
PASSWORD_3 = '3518i'

# ❌ 禁用 SQLAlchemy（必须）
SQLALCHEMY_DATABASE_URI_3 = None

# ✅ 唯一允许的连接方式
PYODBC_CONN_STR_3 = (
    "DRIVER={SQL Server};"
    f"SERVER={HOSTNAME_3};"
    f"DATABASE={DATABASE_3};"
    f"UID={USERNAME_3};"
    f"PWD={PASSWORD_3};"
)

SQLALCHEMY_TRACK_MODIFICATIONS = False