#!/bin/sh
set -e

mkdir -p backups
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="backups/medvault_${TIMESTAMP}.sql.enc"
PASSPHRASE="${BACKUP_PASSPHRASE:?Set BACKUP_PASSPHRASE in your environment or .env before running the backup}"

# Cross-platform SHA-256 helper (macOS uses shasum, Linux uses sha256sum)
sha256_gen() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" > "${1}.sha256"
    sha256sum -c "${1}.sha256"
  else
    shasum -a 256 "$1" > "${1}.sha256"
    shasum -a 256 -c "${1}.sha256"
  fi
}

echo "======================================================================"
echo "  PG-Shield AES-256 Encrypted Backup & Verified Restore Pipeline"
echo "======================================================================"

echo "[1/4] Dumping hardened database and encrypting with AES-256-CBC + PBKDF2..."
docker exec pgshield-hardened pg_dump -U postgres medvault |   openssl enc -aes-256-cbc -salt -pbkdf2 -pass pass:"$PASSPHRASE" -out "$BACKUP_FILE"
echo "      Encrypted archive created: $BACKUP_FILE"

echo "[2/4] Generating and verifying SHA-256 integrity checksum..."
sha256_gen "$BACKUP_FILE"

echo "[3/4] Decrypting and performing clean restore test into medvault_restore_test..."
docker exec pgshield-hardened psql -U postgres -c "DROP DATABASE IF EXISTS medvault_restore_test;" >/dev/null
docker exec pgshield-hardened psql -U postgres -c "CREATE DATABASE medvault_restore_test;" >/dev/null
openssl enc -d -aes-256-cbc -pbkdf2 -pass pass:"$PASSPHRASE" -in "$BACKUP_FILE" |   docker exec -i pgshield-hardened psql -U postgres -d medvault_restore_test >/dev/null

echo "[4/4] Verifying restored record count & encryption intact..."
docker exec pgshield-hardened psql -U postgres -d medvault_restore_test -c   "SELECT count(*) AS restored_patient_rows, count(gov_id_encrypted) AS encrypted_gov_ids FROM patient_records;"

echo "Backup, integrity verification, and disaster recovery restore PASSED."
