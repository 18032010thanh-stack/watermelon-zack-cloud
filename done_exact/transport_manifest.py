"""Create transport manifests from verified GitHub public-key artifact ZIPs."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from production import LOCAL_SHA


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True, type=int)
    parser.add_argument("--run-attempt", required=True, type=int)
    parser.add_argument("--mode", required=True, choices=("gate", "full"))
    parser.add_argument("--drive-file-id", required=True)
    parser.add_argument("--retry-shard", type=int, choices=(0, 276, 552, 828))
    parser.add_argument("--cipher-metadata", required=True, type=Path)
    parser.add_argument("--input-key", required=True, type=Path)
    parser.add_argument("--public-key-artifacts", required=True, type=Path, nargs="+")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]{10,100}", args.drive_file_id):
        raise ValueError("Invalid ciphertext file ID")
    metadata = json.loads(args.cipher_metadata.read_bytes())
    if (
        metadata["source_sha256"] != LOCAL_SHA or metadata["source_bytes"] != 47982929
        or len(base64.b64decode(metadata["nonce_b64"], validate=True)) != 12
        or not re.fullmatch(r"[a-f0-9]{64}", metadata["cipher_sha256"])
    ):
        raise ValueError("Input ciphertext metadata is invalid")
    key = args.input_key.read_bytes()
    if len(key) != 32:
        raise ValueError("Input key must be 32 bytes")
    wrapped = {}
    shards = set()
    for artifact in args.public_key_artifacts:
        with ZipFile(artifact) as archive:
            public_pem = archive.read("input.public.pem")
            receipt = json.loads(archive.read("receipt.json"))
        pubhash = hashlib.sha256(public_pem).hexdigest()
        shard = receipt["shard"]
        if (
            (receipt["run_id"], receipt["run_attempt"]) != (str(args.run_id), str(args.run_attempt))
            or receipt["source_sha256"] != LOCAL_SHA or receipt["public_key_sha256"] != pubhash
            or receipt["algorithm"] != "RSA-OAEP-SHA256" or receipt["private_key_exported"] is not False
            or shard in shards or pubhash in wrapped
        ):
            raise ValueError(f"Invalid public key receipt for shard {shard}")
        public = serialization.load_pem_public_key(public_pem)
        if not isinstance(public, rsa.RSAPublicKey) or public.key_size < 3072:
            raise ValueError("Runner public key must be RSA-3072 or stronger")
        encrypted = public.encrypt(
            key, padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None)
        )
        wrapped[pubhash] = {"shard": shard, "wrapped_key_b64": base64.b64encode(encrypted).decode()}
        shards.add(shard)
    expected = {0} if args.mode == "gate" else {0, 276, 552, 828}
    if args.retry_shard is not None:
        if args.run_attempt < 2 or args.retry_shard not in expected:
            raise ValueError("Retry shard does not belong to this workflow attempt")
        expected = {args.retry_shard}
    if shards != expected:
        raise ValueError("Exactly one public key per intended shard is required")
    print(json.dumps({
        "run_id": args.run_id, "run_attempt": args.run_attempt,
        "source_sha256": metadata["source_sha256"], "source_bytes": metadata["source_bytes"],
        "nonce_b64": metadata["nonce_b64"], "cipher_sha256": metadata["cipher_sha256"],
        "algorithm": "AES-256-GCM + RSA-OAEP-SHA256", "drive_file_id": args.drive_file_id,
        "keys": wrapped,
    }, indent=2))


if __name__ == "__main__":
    main()
