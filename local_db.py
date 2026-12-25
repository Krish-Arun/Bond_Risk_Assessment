"""Initialize an isolated local development cluster, never the system service."""
from pathlib import Path
import os
import secrets
import subprocess
import sys
import psycopg
from psycopg import sql
from dotenv import dotenv_values

root = Path(__file__).resolve().parent
local = root / ".local"
data = local / "pgdata"
env = root / ".env"
bin_dir = Path(os.getenv("PG_BIN", "C:/Program Files/PostgreSQL/18/bin"))


def run(tool, *args):
    subprocess.run([bin_dir / tool, *args], check=True)


if sys.argv[1:] == ["stop"]:
    run("pg_ctl", "-D", data, "stop")
    sys.exit()

local.mkdir(exist_ok=True)
if not env.exists():
    template = (root / ".env.example").read_text()
    env.write_text(template.replace("SECRET_KEY=", "SECRET_KEY=" + secrets.token_hex(40))
                   .replace("DB_PASSWORD=", "DB_PASSWORD=" + secrets.token_hex(24)))
config = dotenv_values(env)
if config["DB_HOST"] != "127.0.0.1" or config["DB_PORT"] != "55432":
    sys.exit("Use this helper only for the default isolated local cluster.")
pw = local / "admin-password"
if not data.exists():
    pw.write_text(secrets.token_hex(32))
    run("initdb", "-D", data, "-U", "local_admin", "-A", "scram-sha-256",
        "--pwfile", pw, "-E", "UTF8", "--locale=C")
if not (data / "postmaster.pid").exists():
    run("pg_ctl", "-D", data, "-l", local / "postgres.log", "-o",
        "-h 127.0.0.1 -p 55432", "-w", "start")
with psycopg.connect(host="127.0.0.1", port=55432, user="local_admin",
                     password=pw.read_text(), dbname="postgres", autocommit=True) as db:
    user, name = config["DB_USER"], config["DB_NAME"]
    if not db.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (user,)).fetchone():
        db.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
            sql.Identifier(user), sql.Literal(config["DB_PASSWORD"])))
    if not db.execute("SELECT 1 FROM pg_database WHERE datname=%s", (name,)).fetchone():
        db.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(
            sql.Identifier(name), sql.Identifier(user)))
