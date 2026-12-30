"""Local-only launcher. No default database or inherited database URL."""
import os
from pathlib import Path
import secrets
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    data = root.parent / ".console16"
    data.mkdir(exist_ok=True)
    path = data / "development.sqlite"
    if data.resolve().parent != root.parent or data.is_symlink() or data.is_junction():
        raise RuntimeError("Expected local development directory")
    for suffix in ("", "-shm", "-wal", "-journal"):
        f = Path(str(path)+suffix)
        if f.is_symlink() or (f.exists() and f.stat().st_nlink != 1):
            raise RuntimeError("Refusing linked database files")
    os.environ.update(DATABASE_URL="sqlite:///"+path.as_posix(),ENABLE_DEMO="false",
        JWT_SECRET=secrets.token_urlsafe(48),ENVIRONMENT="development",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1")
    for options in ([],["-c","audit.ini"]):
        subprocess.run([sys.executable,"-m","alembic",*options,"upgrade","head"],check=True)
    import uvicorn
    uvicorn.run("console16.gateway:app",host="127.0.0.1",port=8016)


if __name__=="__main__":
    main()
