from sqlalchemy import BigInteger, Integer

# Portable BIGINT on MySQL 8.0, INTEGER on SQLite (enables AUTOINCREMENT in tests)
PK_TYPE = BigInteger().with_variant(Integer, "sqlite")
