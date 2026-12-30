from io import BytesIO
from importlib.metadata import version
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor
import numpy as np
import pyarrow.parquet as pq
from .audit import ROOT,OLD,sha,save,Path
import joblib
import platform


def smoke():
    table = pq.read_table(OLD/"movement.parquet",columns=["length","target_runtime"]).slice(0,50)
    x,y = np.array(table[0]).reshape(-1,1),np.array(table[1])
    for m in [LinearRegression(),RandomForestRegressor(n_estimators=3,random_state=1),
              XGBRegressor(device="cpu",n_jobs=1,n_estimators=3)]:
        m.fit(x,y)
        buf = BytesIO()
        joblib.dump(m,buf)
        buf.seek(0)
        assert np.array_equal(m.predict(x),joblib.load(buf).predict(x))
        print(type(m).__name__,"OK")
    save(ROOT/"dependency_manifest.json",dict(python=platform.python_version(),system=platform.platform(),
        versions={k:version(k) for k in ("numpy","scipy","pandas","pyarrow","scikit-learn","xgboost","joblib","simpy")},
        locks={k:sha(Path(k).read_bytes()) for k in ("requirements.lock","requirements-dev.lock")}))


if __name__=="__main__":
    smoke()
