"""I evaluate historical RMS methods with causal validation and reproducible uncertainty audits."""
from __future__ import annotations
import argparse
import hashlib
import json
import logging
import math
import os
import platform
import shutil
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from src.ewma_signal import ewma_rms

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "configs/robustness_2026.json"
METHODS = ["constant", "rolling_20d_rms", "ridge", "ewma", "ridge_ewma"]
LABEL = {"constant":"Constant", "rolling_20d_rms":"Rolling-20", "ridge":"Ridge",
         "ewma":"EWMA", "ridge_ewma":"Ridge + EWMA"}
LOG = logging.getLogger("robustness")

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def read_config(path):
    c=json.loads(Path(path).read_text())
    if c["target_sessions"] != 5 or c["gap_sessions"] != 0:
        raise ValueError("This extension measures five sessions immediately after the origin.")
    if not 0 < c["nominal_coverage"] < 1 or not 0 < c["regime_quantile"] < 1 or not 0 < c["ewma_decay"] < 1:
        raise ValueError("Invalid probability or decay.")
    if c["calibration_windows"] < 1 or c["bootstrap_draws"] < 1 or c["minimum_daily_training_rows"] < 1:
        raise ValueError("Sample size must be positive.")
    if c["calibration_start_month"] >= c["assessment_start_month"] or c["assessment_start_month"] > c["assessment_end_month"]:
        raise ValueError("Invalid chronological split.")
    if c["benchmark"] not in METHODS or any(x < 1 for x in c["bootstrap_block_months"]):
        raise ValueError("Invalid bootstrap design.")
    if len(c["assets"]) != 8 or len(set(c["assets"])) != 8 or "SPY" not in c["assets"]:
        raise ValueError("Expected original eight-ETF universe.")
    return c

def load_input(c, root=ROOT):
    px_path=Path(root)/c["data"]; cal_path=Path(root)/c["calendar"]
    for p,key in [(px_path,"data_sha256"),(cal_path,"calendar_sha256")]:
        if sha(p) != c[key]:
            raise ValueError(f"Input SHA-256 mismatch: {p.name}")
    px=pd.read_csv(px_path, index_col="Date", parse_dates=True, float_precision="round_trip")
    if set(px.columns) != set(c["assets"]) or px.columns.has_duplicates:
        raise ValueError("Unexpected ETF columns.")
    if px.index.has_duplicates or not px.index.is_monotonic_increasing or px.index.hasnans:
        raise ValueError("Require unique chronological session dates.")
    if str(px.index[0].date()) != c["first_price_date"] or str(px.index[-1].date()) != c["last_price_date"]:
        raise ValueError("Unexpected snapshot boundaries.")
    calendar=pd.DatetimeIndex(pd.read_csv(cal_path, parse_dates=["Date"])["Date"])
    expected=calendar[(calendar>=px.index[0]) & (calendar<=px.index[-1])]
    if not px.index.equals(expected):
        raise ValueError("Price dates differ from the saved market calendar.")
    px=px[c["assets"]].apply(pd.to_numeric,errors="raise")
    if not np.isfinite(px.to_numpy()).all() or (px<=0).any().any():
        raise ValueError("Prices must be finite and strictly positive.")
    return px

def make_window_design(px,c):
    """I select the first five scheduled sessions with their preceding session."""
    windows=[]
    for period in pd.period_range(c["calibration_start_month"],c["assessment_end_month"],freq="M"):
        ids=np.flatnonzero(px.index.to_period("M")==period)
        if len(ids)<c["target_sessions"] or ids[0]==0:
            raise ValueError(f"Incomplete target or anchor: {period}")
        first=int(ids[0]); last=int(ids[c["target_sessions"]-1])
        if last-first+1 != c["target_sessions"]:
            raise ValueError("Nonconsecutive target sessions.")
        windows.append((str(period),first-1,last))
    if any(a[2] >= b[1]+1 for a,b in zip(windows,windows[1:])):
        raise ValueError("Target windows overlap.")
    return windows

def build_features(returns,c):
    """I construct only backward-looking features as of each close."""
    dispersion=returns.std(axis=1,ddof=1)
    features={}
    for a in c["assets"]:
        r=returns[a]
        features[a]=pd.DataFrame({
            "return":r,
            "sample_sd_20":r.rolling(c["rms_window"],min_periods=c["rms_window"]).std(ddof=1),
            "dispersion":dispersion,
            "ewma_rms":ewma_rms(r,c["ewma_decay"],c["ewma_seed"]),
            "rolling_rms":np.sqrt(r.pow(2).rolling(c["rms_window"],min_periods=c["rms_window"]).mean())
        })
    return features

def target_end_rms(returns,h):
    # Label indexed by its completion date, not its origin.
    return np.sqrt(returns.pow(2).rolling(h,min_periods=h).mean())

def predictions_at_origin(returns, features, cutoff, c, asset):
    """I restrict both scaling and all training labels to the observed prefix."""
    r=returns.loc[:cutoff,asset]; f=features[asset].loc[:cutoff]
    h=c["target_sessions"]
    y=target_end_rms(r,h).shift(-h)
    xcols=["return","sample_sd_20","dispersion","ewma_rms"]
    # shift inside the observed prefix: the last h feature rows cannot have completed labels.
    train=f[xcols].join(y.rename("label")).dropna()
    if len(train)<c["minimum_daily_training_rows"] or not np.isfinite(train.to_numpy()).all():
        raise ValueError("Insufficient or invalid completed training rows.")
    last_training_origin=train.index[-1]
    end=r.index[r.index.get_loc(last_training_origin)+h]
    if end>cutoff:
        raise AssertionError("Training completed after the origin.")
    now=f.loc[[cutoff]]
    if not np.isfinite(now.to_numpy()).all():
        raise ValueError("Invalid origin features.")
    out={"constant":float(train.label.mean()),"rolling_20d_rms":float(now.rolling_rms.iloc[0]),
         "ewma":float(now.ewma_rms.iloc[0])}
    for method,cols in [("ridge",xcols[:-1]),("ridge_ewma",xcols)]:
        fit=make_pipeline(StandardScaler(),Ridge(alpha=c["ridge_alpha"],solver="svd"))
        fit.fit(train[cols],train.label)
        out[method]=max(0.,float(fit.predict(now[cols])[0]))
    if not all(math.isfinite(v) and v>=0 for v in out.values()):
        raise ValueError("Invalid forecast.")
    return out,len(train),end

def conformal_radius(errors,coverage):
    """I use the finite-sample absolute-residual order statistic; no IID claim."""
    values=np.asarray(errors,dtype=float)
    n=len(values); k=math.ceil((n+1)*coverage)
    if n==0 or k>n or not np.isfinite(values).all() or (values<0).any():
        raise ValueError("Insufficient or invalid calibration residuals.")
    return float(np.partition(values,k-1)[k-1])

def interval_score(y,lo,hi,coverage):
    alpha=1-coverage
    return hi-lo+2/alpha*max(lo-y,0.)+2/alpha*max(y-hi,0.)

def evaluate(px,c):
    """I replay a rolling-origin historical experiment; I issue no live forecasts."""
    returns=np.log(px/px.shift(1)).iloc[1:]
    features=build_features(returns,c)
    windows=make_window_design(px,c)
    records=[]; history={(a,m):[] for a in c["assets"] for m in METHODS}
    for month,anchor,endpos in windows:
        origin=px.index[anchor]; end=px.index[endpos]
        start=px.index[anchor+1]
        phase="assessment" if month>=c["assessment_start_month"] else "calibration"
        # Common regime for every asset; strictly previous rolling values define threshold.
        prior=features["SPY"].loc[:origin,"rolling_rms"].iloc[:-1].dropna()
        threshold=float(prior.quantile(c["regime_quantile"]))
        origin_rms=float(features["SPY"].loc[origin,"rolling_rms"])
        regime="elevated" if origin_rms>=threshold else "ordinary"
        actual=np.sqrt(np.mean(returns.loc[start:end].to_numpy()**2,axis=0))
        if len(returns.loc[start:end])!=c["target_sessions"]:
            raise AssertionError("Wrong number of target returns.")
        for i,a in enumerate(c["assets"]):
            forecast,n_train,train_end=predictions_at_origin(returns,features,origin,c,a)
            for method in METHODS:
                pred=forecast[method]; y=float(actual[i]); err=pred-y
                hist=history[a,method]
                eligible=[(d,s) for d,s in hist if d<=origin]
                if len(eligible)!=len(hist):
                    raise AssertionError("Calibration outcome crossed the origin.")
                cal=eligible[-c["calibration_windows"]:]
                lo=hi=covered=width=score=np.nan
                if phase=="assessment":
                    if len(cal)!=c["calibration_windows"]:
                        raise ValueError("Assessment requires the full previous calibration window.")
                    q=conformal_radius([s for _,s in cal],c["nominal_coverage"])
                    lo=max(0.,pred-q); hi=pred+q
                    covered=int(lo<=y<=hi); width=hi-lo; score=interval_score(y,lo,hi,c["nominal_coverage"])
                records.append({
                    "month":month,"asset":a,"method":method,"phase":phase,"origin":origin.date().isoformat(),
                    "target_start":start.date().isoformat(),"target_end":end.date().isoformat(),
                    "training_rows":n_train,"last_training_target_end":train_end.date().isoformat(),
                    "regime":regime,"origin_spy_rms_decimal":origin_rms,"regime_threshold_decimal":threshold,
                    "actual_decimal":y,"forecast_decimal":pred,"signed_error_decimal":err,
                    "absolute_error_decimal":abs(err),"squared_error_decimal":err**2,
                    "calibration_n":len(cal),"calibration_last_end":cal[-1][0].date().isoformat() if cal else "",
                    "interval_lower_decimal":lo,"interval_upper_decimal":hi,"covered":covered,
                    "interval_width_decimal":width,"interval_score_decimal":score
                })
                hist.append((end,abs(err)))
    return pd.DataFrame(records)

def summarize(frame,groups):
    x=frame.loc[frame.phase.eq("assessment")].copy()
    return x.groupby(groups,sort=False,observed=True).agg(
        n_windows=("actual_decimal","size"),
        mae_decimal=("absolute_error_decimal","mean"),
        mse_decimal=("squared_error_decimal","mean"),
        mean_error_decimal=("signed_error_decimal","mean"),
        coverage=("covered","mean"),
        mean_interval_width_decimal=("interval_width_decimal","mean"),
        mean_interval_score_decimal=("interval_score_decimal","mean")
    ).reset_index().assign(rmse_decimal=lambda t:np.sqrt(t.pop("mse_decimal")))

def circular_block_indices(n,block,draws,seed):
    if not 1<=block<=n or draws<1:
        raise ValueError("Invalid bootstrap block or draw count.")
    rng=np.random.default_rng(seed)
    starts=rng.integers(0,n,size=(draws,math.ceil(n/block)))
    return ((starts[:,:,None]+np.arange(block))%n).reshape(draws,-1)[:,:n]

def paired_bootstrap(frame,c):
    """I resample paired month blocks, keeping all assets together for pooled comparisons."""
    x=frame.loc[frame.phase.eq("assessment")]
    results=[]
    for group in ["SPY","equal_asset_month_mean"]:
        sub=x[x.asset.eq("SPY")] if group=="SPY" else x
        monthly=sub.groupby(["month","method"],sort=True).absolute_error_decimal.mean().unstack()
        if monthly.isna().any().any() or set(monthly.columns)!=set(METHODS):
            raise ValueError("Unmatched observations.")
        for block in c["bootstrap_block_months"]:
            ids=circular_block_indices(len(monthly),block,c["bootstrap_draws"],c["bootstrap_seed"]+block)
            for method in METHODS:
                if method==c["benchmark"]: continue
                d=(monthly[method]-monthly[c["benchmark"]]).to_numpy()
                estimates=d[ids].mean(axis=1)
                lo,hi=np.quantile(estimates,[.025,.975])
                results.append({"comparison_group":group,"method":method,"benchmark":c["benchmark"],
                    "n_months":len(d),"block_months":block,"draws":len(estimates),
                    "mae_difference_decimal":d.mean(),"ci95_lower_decimal":lo,"ci95_upper_decimal":hi})
    return pd.DataFrame(results)

def csv_save(frame,path):
    frame.to_csv(path,index=False,float_format="%.12g",lineterminator="\n")

def log_event(event,**fields):
    LOG.info(json.dumps({"event":event,**fields},sort_keys=True))

def run(config_path,output):
    cfg=read_config(config_path)
    output=Path(output).resolve()
    if output.exists(): raise FileExistsError(f"I do not overwrite archived output: {output}")
    px=load_input(cfg)
    log_event("inputs_verified",n_dates=len(px),n_assets=len(px.columns))
    output.parent.mkdir(parents=True,exist_ok=True)
    tmp=Path(tempfile.mkdtemp(prefix=".robustness-",dir=output.parent))
    try:
        frame=evaluate(px,cfg)
        log_event("walk_forward_complete",rows=len(frame))
        assess=frame[frame.phase.eq("assessment")]
        n_months=assess.month.nunique()
        if len(assess)!=n_months*len(METHODS)*len(cfg["assets"]):
            raise AssertionError("Incomplete matched assessment.")
        for a,block in frame.groupby("asset",sort=False):
            csv_save(block,tmp/f"windows_{a}.csv")
        metrics=summarize(frame,["asset","method"])
        regime=summarize(frame,["asset","regime","method"])
        bootstrap=paired_bootstrap(frame,cfg)
        csv_save(metrics,tmp/"asset_metrics.csv"); csv_save(regime,tmp/"regime_metrics.csv")
        csv_save(bootstrap,tmp/"paired_bootstrap.csv")
        from src.plot_robustness_study import make_figures,write_dashboard
        make_figures(frame,metrics,regime,bootstrap,cfg,tmp)
        write_dashboard(metrics,regime,bootstrap,cfg,n_months,tmp)
        log_event("outputs_built",assessment_months=n_months,asset_windows=n_months*len(cfg["assets"]))
        import matplotlib
        hashes={p.name:sha(p) for p in sorted(tmp.iterdir()) if p.is_file()}
        evidence={"study_id":cfg["study_id"],"status":"retrospective_research_only",
            "price_date_count":len(px),"calibration_months":frame[frame.phase.eq("calibration")].month.nunique(),
            "assessment_months":n_months,"assessment_asset_windows":n_months*len(cfg["assets"]),
            "assessment_model_scores":len(assess),"all_model_rows":len(frame),
            "source_sha256":{cfg["data"]:sha(ROOT/cfg["data"]),cfg["calendar"]:sha(ROOT/cfg["calendar"])},
            "configuration_sha256":sha(config_path),
            "code_sha256":{p:sha(ROOT/p) for p in ["src/robustness_study.py","src/plot_robustness_study.py","src/ewma_signal.py","requirements-research.txt"]},
            "versions":{"python":platform.python_version(),"numpy":np.__version__,"pandas":pd.__version__,
                        "scikit_learn":sklearn.__version__,"matplotlib":matplotlib.__version__},
            "output_sha256":hashes}
        (tmp/"manifest.json").write_text(json.dumps(evidence,indent=2,allow_nan=False)+"\n")
        if output.exists(): raise FileExistsError(output)
        os.rename(tmp,output)
        log_event("archive_written",output=str(output),files=len(hashes)+1)
    except BaseException:
        shutil.rmtree(tmp,ignore_errors=True)
        raise
    return evidence

def verify_output(path):
    path=Path(path); m=json.loads((path/"manifest.json").read_text())
    actual={p.name:sha(p) for p in path.iterdir() if p.is_file() and p.name!="manifest.json"}
    if actual!=m["output_sha256"]: raise ValueError("Output manifest mismatch.")
    log_event("output_verified",files=len(actual))

if __name__=="__main__":
    logging.basicConfig(level=logging.INFO,format="%(message)s")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,default=DEFAULT_CONFIG)
    p.add_argument("--output",type=Path,default=ROOT/"results"/"rebuilt_robustness")
    p.add_argument("--verify",action="store_true",help="Verify previously generated hashes instead of running.")
    a=p.parse_args()
    if a.verify: verify_output(a.output)
    else: run(a.config,a.output)
