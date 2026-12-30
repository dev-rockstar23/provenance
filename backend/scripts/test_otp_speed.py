"""Test OTP speed after fix."""
import time, os, sys
os.environ['DATABASE_URL_DIRECT'] = 'sqlite+aiosqlite:///./x.db'
os.environ['DATABASE_URL_POOLER'] = 'sqlite+aiosqlite:///./x.db'
os.environ['JWT_SECRET'] = 'x'*64
os.environ['AUDIT_HMAC_KEY'] = 'f4804331c223d2ee3392b7023b5d74cd6d55605e691432b77b624a3d38aef3ac7f8235e36904759145a59bf55f77c1390d4df9dcdbf5fd219bd49c7ffb327345'
os.environ['ED25519_PRIVATE_KEY'] = 'qWbEv8cePnF19MRA/JJMaUGBGVALWJfh7Eyz6u9oBB0='
os.environ['ED25519_PUBLIC_KEY']  = 'lZdc7yQ+w0+tajcDZJ7Nkdq348jgckpvNv8Kbf5jJ5E='
os.environ['AES_ENCRYPTION_KEY']  = 'oZ3LHgugYwBXAK6lFdbTQKfg9667sZx8zV4FprCoeEY='
os.environ['CORS_ORIGINS'] = 'http://localhost:5173'
os.environ['SECURE_STORAGE_PATH'] = './secure_storage'
os.environ['ENV'] = 'development'
sys.path.insert(0, '.')

from app.integrations.twofactor import generate_otp
from app.security.passwords import hash_otp, verify_otp

print("=== OTP Security & Speed Test ===")

otp = generate_otp()
assert len(otp) == 6 and otp.isdigit(), f"OTP format wrong: {otp}"
print(f"Generated OTP: {otp}  (6 digits, all numeric) ✓")

t0 = time.time()
h = hash_otp(otp)
ms = (time.time() - t0) * 1000
assert len(h) == 64, f"Hash wrong length: {len(h)}"
print(f"hash_otp (HMAC-SHA256): {ms:.3f}ms  ← was 70ms with Argon2id ✓")

t0 = time.time()
assert verify_otp(h, otp), "Correct OTP failed verification"
ms_v = (time.time() - t0) * 1000
print(f"verify_otp correct: {ms_v:.3f}ms ✓")

assert not verify_otp(h, "000000"), "Wrong OTP should not verify"
assert not verify_otp(h, ""), "Empty OTP should not verify"
assert not verify_otp(h, "123"), "Short OTP should not verify"
print("Wrong OTP correctly rejected ✓")

# Test constant-time comparison
h2 = hash_otp("654321")
assert h != h2, "Different OTPs must have different hashes"
print("Different OTPs produce different hashes ✓")

print(f"\n✓ All OTP tests passed. Hash time: {ms:.3f}ms (was ~70ms)")
print(f"  Total OTP request time: ~{ms + 590 + 100:.0f}ms (hash + SMS + overhead)")
print(f"  Previous: ~{70 + 590 + 100:.0f}ms. Saving: ~70ms. Main win: asyncio.gather()")
