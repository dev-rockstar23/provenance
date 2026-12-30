"""Run the test suite with pre-configured environment."""
import os, sys

os.environ["DATABASE_URL_DIRECT"] = "sqlite+aiosqlite:///./test_provenance.db"
os.environ["DATABASE_URL_POOLER"] = "sqlite+aiosqlite:///./test_provenance.db"
os.environ["JWT_SECRET"] = "83c405e32246416c21dddc85b558af20ad8b377dba59a760e6a50680241a39cbbda734f66149f0b3193a4bc2eec8f4b97239086cae74906a4666693b30d3f85b"
os.environ["AUDIT_HMAC_KEY"] = "f4804331c223d2ee3392b7023b5d74cd6d55605e691432b77b624a3d38aef3ac7f8235e36904759145a59bf55f77c1390d4df9dcdbf5fd219bd49c7ffb327345"
os.environ["ED25519_PRIVATE_KEY"] = "qWbEv8cePnF19MRA/JJMaUGBGVALWJfh7Eyz6u9oBB0="
os.environ["ED25519_PUBLIC_KEY"] = "lZdc7yQ+w0+tajcDZJ7Nkdq348jgckpvNv8Kbf5jJ5E="
os.environ["AES_ENCRYPTION_KEY"] = "oZ3LHgugYwBXAK6lFdbTQKfg9667sZx8zV4FprCoeEY="
os.environ["CORS_ORIGINS"] = "http://localhost:5173"
os.environ["SECURE_STORAGE_PATH"] = "./test_secure_storage"
os.environ["ENV"] = "development"

import pytest
sys.exit(pytest.main(["tests/test_comprehensive.py", "-v", "--tb=short"] + sys.argv[1:]))
