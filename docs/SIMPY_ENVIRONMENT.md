# Environment

Existing backend/.venv312 with Python 3.12.6, SimPy 4.1.1 and PyArrow 20.0.0. requirements.txt pins both additions. Existing package versions were retained in both locks. uv pip check checked 54 compatible packages. Run from backend with the existing interpreter.

~~~powershell
$py=".\.venv312\Scripts\python.exe"
& $py -m experiments.phase9.smoke
& $py -m pytest -q --tb=short
~~~

Two competing processes acquire a unit resource, spend three integer seconds, release it and terminate. The repeated trace is (0,0), (0,3), (1,3), (1,6). The smoke check also round-trips an Arrow table through in-memory Parquet. No real-time environment, sleeps in simulation, GPU, new ML dependency or service infrastructure.
