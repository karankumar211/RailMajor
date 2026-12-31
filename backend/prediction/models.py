"""Pure prediction mathematics, shared by offline and read-only paths."""
from math import ceil
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression,Ridge
from sklearn.ensemble import RandomForestRegressor,HistGradientBoostingRegressor
from sklearn.preprocessing import StandardScaler,OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from .features import FEATURES,CATEGORICAL

BASE = {"runtime":["timetable","physical","mean","median","class"],
        "delay":["timetable","last","propagate","domain","mean","median","class"]}


def baseline_fit(df):
    residual = df.target_runtime-df.minimum
    return dict(mean=float(residual.mean()),median=float(residual.median()),
                classes=residual.groupby(df.train_class).median().to_dict())


def floor(df,task):
    physical = df.minimum.to_numpy(float)
    return physical if task=="runtime" else np.maximum(0,df.offset.to_numpy()+physical)


def baseline(df,task,name,params):
    if name=="timetable":
        return df.scheduled.to_numpy(float) if task=="runtime" else np.zeros(len(df))
    if name=="last":
        return df.last_delay.to_numpy(float)
    if name=="propagate":
        return (df.delay+df.minimum-df.scheduled).to_numpy(float)
    if name=="domain":
        return np.maximum(0,df.offset.to_numpy()+df.minimum.to_numpy())
    extra = (df.train_class.map(params["classes"]).fillna(params["median"]).to_numpy()
             if name=="class" else params.get(name,0.))
    t = df.minimum.to_numpy(float)+extra
    return t if task=="runtime" else np.maximum(0,t+df.offset.to_numpy())


def _xgb_estimator(params):
    # Only the offline XGB experiment needs the native XGBoost library.
    from xgboost import XGBRegressor
    return XGBRegressor(random_state=1042,n_jobs=1,device="cpu",tree_method="hist",**params)


def pipeline(algo,params,columns=FEATURES):
    nums = [k for k in columns if k not in CATEGORICAL]
    cats = [k for k in columns if k in CATEGORICAL]
    pre = ColumnTransformer([("num",make_pipeline(SimpleImputer(strategy="median"),StandardScaler()),nums),
          ("cat",OneHotEncoder(handle_unknown="ignore",sparse_output=False),cats)],verbose_feature_names_out=False)
    est = {"Linear":lambda:LinearRegression(),"Ridge":lambda:Ridge(**params),
        "Forest":lambda:RandomForestRegressor(random_state=1042,n_jobs=1,**params),
        "Hist":lambda:HistGradientBoostingRegressor(random_state=1042,early_stopping=False,**params),
        "XGB":lambda:_xgb_estimator(params)}[algo]()
    return make_pipeline(pre,est)


def fit(df,task,spec,columns=FEATURES):
    if set(df.partition)!={"train"}:
        raise ValueError("training partition required")
    y = df["target_"+task].to_numpy(float)
    if spec["residual"]:
        y = y-floor(df,task)
        if y.min()<0:
            raise ValueError("negative residual")
    return pipeline(spec["algorithm"],spec["params"],columns).fit(df[columns],y)


def predict(df,task,spec,model,params):
    bound = floor(df,task)
    if model is None:
        raw = baseline(df,task,spec["algorithm"],params)
    else:
        raw = model.predict(df[FEATURES])+(bound if spec["residual"] else 0)
    return raw,np.maximum(bound,raw)


def calibrate(errors,seeds):
    scores = pd.Series(np.asarray(errors)).groupby(np.asarray(seeds)).quantile(.9,interpolation="higher")
    return {str(level):float(np.sort(scores)[min(len(scores),ceil((len(scores)+1)*level/100))-1])
            for level in (80,90)}


def interval(point,bound,radius):
    return np.maximum(bound,point-radius),point+radius
