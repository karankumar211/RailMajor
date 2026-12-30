"""Run the existing Chrome workflow on a disposable migrated SQLite store."""
from pathlib import Path
import os,sys,secrets,subprocess,tempfile,time,shutil
from threading import Thread


def main():
    with tempfile.TemporaryDirectory(prefix='phase17-') as tmp:
        # Preserve the gateway's fixed development path in an isolated project tree.
        root=Path(tmp).resolve()
        (root/'.console16').mkdir()
        gateway=root/'backend'/'console16'
        gateway.mkdir(parents=True)
        shutil.copyfile('console16/gateway.py',gateway/'gateway.py')
        shutil.copytree('../frontend/dist',root/'frontend'/'dist')
        sys.path.insert(0,str(root/'backend'))
        url='sqlite:///'+(root/'.console16'/'development.sqlite').as_posix()
        os.environ.update(DATABASE_URL=url,ENABLE_DEMO='false',ENVIRONMENT='development',
                          JWT_SECRET=secrets.token_hex(40),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
        for opts in ([],['-c','audit.ini']):
            subprocess.run([sys.executable,'-m','alembic',*opts,'upgrade','head'],check=True)
        import uvicorn
        from console16.gateway import app
        from app.database.db import engine
        assert engine.url.database==url[10:]
        server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=8016,access_log=False))
        worker=Thread(target=server.run)
        worker.start()
        try:
            for _ in range(300):
                if server.started:break
                assert worker.is_alive()
                time.sleep(.1)
            assert server.started
            subprocess.run(['node','e2e16.mjs','--phase17'],cwd='../frontend',check=True,timeout=360)
        finally:
            server.should_exit=True
            worker.join()
            engine.dispose()


if __name__=='__main__':main()

