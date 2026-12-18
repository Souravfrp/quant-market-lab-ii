"""I visualize the historical robustness extension with explicit units and matched samples."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from src.robustness_study import METHODS,LABEL

INK="#183448"; SUB="#4a6476"; GRID="#dbe4e9"; BLUE="#376a91"; GREEN="#287f77"; ORANGE="#bd7326"; RED="#b75549"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"text.color":INK,"axes.labelcolor":SUB,
 "xtick.color":INK,"ytick.color":INK,"axes.spines.left":False,"axes.spines.right":False,
 "axes.spines.top":False,"axes.spines.bottom":False,"savefig.facecolor":"white"})

def title(fig,main,sub):
    fig.text(.055,.96,main,fontsize=20,weight="bold",va="top")
    fig.text(.055,.88,sub,fontsize=11,color=SUB,va="top")

def foot(fig,msg):
    fig.text(.055,.035,msg,fontsize=9,color=SUB,va="bottom")

def save(fig,path):
    fig.savefig(path,dpi=135);plt.close(fig)

def make_figures(frame,metrics,regime,bootstrap,c,out):
    out=Path(out)
    x=frame[(frame.phase=="assessment")&(frame.asset=="SPY")&(frame.method==c["benchmark"])].sort_values("month")
    pos=np.arange(len(x)); actual=100*x.actual_decimal.to_numpy(); forecast=100*x.forecast_decimal.to_numpy()
    lo=100*x.interval_lower_decimal.to_numpy();hi=100*x.interval_upper_decimal.to_numpy()
    covered=x.covered.to_numpy().astype(bool)
    fig,ax=plt.subplots(figsize=(13,5.6));fig.subplots_adjust(left=.08,right=.97,top=.67,bottom=.19)
    title(fig,"My historical uncertainty audit  |  SPY Rolling-20",
          f"{len(x)} disjoint first-five-session windows · prior {c['calibration_windows']} completed residuals · {c['nominal_coverage']:.0%} nominal coverage")
    ax.vlines(pos,lo,hi,color="#b4c9d7",lw=2,label="Historical interval")
    ax.scatter(pos,forecast,facecolors="white",edgecolors=BLUE,s=34,label="Point estimate",zorder=3)
    ax.scatter(pos[covered],actual[covered],color=GREEN,s=20,label="Observed (inside)",zorder=4)
    ax.scatter(pos[~covered],actual[~covered],marker="x",color=RED,s=45,label="Observed (outside)",zorder=5)
    ticks=list(range(0,len(x),6));ax.set_xticks(ticks,x.month.iloc[ticks],rotation=35,ha="right")
    ax.set_ylabel("Daily RMS (%)");ax.set_ylim(0,max(hi.max(),actual.max())*1.12);ax.grid(axis="y",color=GRID);ax.set_axisbelow(True)
    ax.set_title(f"Empirical coverage: {covered.mean():.1%} ({covered.sum()}/{len(covered)})",fontsize=12,loc="left",weight="bold")
    handles,labels=ax.get_legend_handles_labels();fig.legend(handles,labels,ncol=4,frameon=False,loc="upper center",bbox_to_anchor=(.55,.805),fontsize=10)
    foot(fig,"I use archived Yahoo adjusted closes; each interval uses only earlier residuals. I do not claim guaranteed coverage under market dependence.")
    save(fig,out/"spy_interval_audit.png")

    fig,axes=plt.subplots(1,2,figsize=(13,7.2));fig.subplots_adjust(left=.10,right=.97,top=.76,bottom=.16,wspace=.24)
    title(fig,"My evaluation across eight ETFs",
          f"Matched {x.month.nunique()} retrospective windows · one model score per asset and window · cells show measured values")
    ma=metrics.pivot(index="asset",columns="method",values="mae_decimal").reindex(index=c["assets"],columns=METHODS)*100
    co=metrics.pivot(index="asset",columns="method",values="coverage").reindex(index=c["assets"],columns=METHODS)*100
    for ax,table,heading,cmap,vmin,vmax,fmt in [
        (axes[0],ma,"Mean absolute error (pp)","Blues",0,float(ma.to_numpy().max()),".2f"),
        (axes[1],co,"Empirical interval coverage (%)","Blues",0,100,".0f")]:
        im=ax.imshow(table.to_numpy(),cmap=cmap,vmin=vmin,vmax=vmax,aspect="auto")
        ax.set_xticks(range(len(METHODS)),[LABEL[m] for m in METHODS],rotation=27,ha="right")
        ax.set_yticks(range(len(c["assets"])),c["assets"])
        ax.set_title(heading,loc="left",weight="bold",pad=12)
        for i in range(table.shape[0]):
            for j in range(table.shape[1]):
                val=table.iloc[i,j]; ratio=(val-vmin)/(vmax-vmin)
                ax.text(j,i,format(val,fmt),ha="center",va="center",fontsize=11,
                        color="white" if ratio>.68 else INK,weight="medium")
        ax.tick_params(length=0)
        cbar=fig.colorbar(im,ax=ax,fraction=.046,pad=.03);cbar.outline.set_visible(False);cbar.ax.tick_params(labelsize=9,length=0)
    foot(fig,"I compare identical target definitions and dates. Coverage nearer 90% is informative only alongside interval width and interval score.")
    save(fig,out/"cross_asset_metrics.png")

    fig,axes=plt.subplots(1,2,figsize=(13,6.4),sharex=True)
    fig.subplots_adjust(left=.13,right=.96,top=.67,bottom=.16,wspace=.37)
    title(fig,"My paired error comparison  |  Circular block bootstrap",
          "Difference in MAE versus Rolling-20 (pp) · empirical 95% percentile intervals · exploratory, not simultaneous inference")
    others=[m for m in METHODS if m!=c["benchmark"]]
    xmin=100*bootstrap.ci95_lower_decimal.min();xmax=100*bootstrap.ci95_upper_decimal.max()
    lim=max(abs(xmin),abs(xmax))*1.16
    for ax,group,name in zip(axes,["SPY","equal_asset_month_mean"],["SPY only","Equal-weight asset mean by month"]):
        sub=bootstrap[bootstrap.comparison_group.eq(group)]
        ax.axvline(0,color=SUB,ls="--",lw=1.1)
        for block,off,color in [(3,-.13,BLUE),(6,.13,ORANGE)]:
            for i,m in enumerate(others):
                r=sub[(sub.method==m)&(sub.block_months==block)].iloc[0]
                mean=100*r.mae_difference_decimal;low=100*r.ci95_lower_decimal;high=100*r.ci95_upper_decimal
                ax.errorbar(mean,i+off,xerr=[[mean-low],[high-mean]],color=color,fmt="o",ms=5,capsize=3,label=f"{block}-month blocks" if i==0 else None)
        ax.set_yticks(range(len(others)),[LABEL[m] for m in others]);ax.set_ylim(len(others)-.5,-.5)
        ax.set_xlim(-lim,lim);ax.set_xlabel("MAE difference (percentage points)")
        ax.set_title(name,loc="left",weight="bold");ax.grid(axis="x",color=GRID);ax.set_axisbelow(True)
    h,l=axes[0].get_legend_handles_labels();fig.legend(h,l,ncol=2,loc="upper center",bbox_to_anchor=(.55,.815),frameon=False)
    foot(fig,"Negative = lower historical error than Rolling-20. I resample common month blocks, not individual correlated asset observations.")
    save(fig,out/"paired_bootstrap_intervals.png")

def table(headers,body):
    return "| "+" | ".join(headers)+" |\n| "+" | ".join(["---"]*len(headers))+" |\n"+"\n".join("| "+" | ".join(map(str,r))+" |" for r in body)+"\n"

def write_dashboard(metrics,regime,bootstrap,c,n,out):
    s=metrics[metrics.asset.eq("SPY")]
    format_pct=lambda v:f"{100*v:.4f}"
    report=f"""# My historical robustness dashboard

I evaluate {n} disjoint five-session target windows ({c['assessment_start_month']}–{c['assessment_end_month']}), after {c['calibration_windows']} earlier monthly calibration windows. I use the original verified adjusted-close history and evaluate five methods across eight assets. This is a separate **retrospective** experiment, not a new prospective forecast archive.

## My SPY results

"""
    report+=table(["Method","MAE (pp)","RMSE (pp)","Coverage","Mean interval width (pp)","Interval score (pp)"],
      [[LABEL[r.method],format_pct(r.mae_decimal),format_pct(r.rmse_decimal),f"{r.coverage:.1%}",format_pct(r.mean_interval_width_decimal),format_pct(r.mean_interval_score_decimal)] for r in s.itertuples()])
    report+="\nI interpret intervals using both coverage and width rather than rewarding an arbitrarily wide interval.\n\n![My historical SPY uncertainty audit](spy_interval_audit.png)\n\n## My cross-asset results\n\n![My cross-asset metrics](cross_asset_metrics.png)\n\nI see heterogeneity across assets; I do not interpret low forecasting error as a reason to buy or sell an asset.\n\n## My paired statistical comparisons\n\n![My two-block-length comparison](paired_bootstrap_intervals.png)\n\nI interpret negative differences as lower mean absolute error on matched historical windows. I do not infer general superiority from exploratory percentile intervals.\n\n"
    report+="## My SPY regime diagnostics\n\n"
    report+=table(["Regime","Method","Windows","MAE (pp)","Coverage"],[[r.regime,LABEL[r.method],r.n_windows,format_pct(r.mae_decimal),f"{r.coverage:.1%}"] for r in regime[regime.asset.eq("SPY")].itertuples()])
    report+="\nI define elevated regimes from the prior SPY 20-session RMS and an expanding historical 75th percentile, not the realized target. I retain the counts because the groups can be small.\n\nI preserve [asset metrics](asset_metrics.csv), [regime metrics](regime_metrics.csv), [paired bootstrap estimates](paired_bootstrap.csv), [per-window SPY evidence](windows_SPY.csv), [all source hashes](manifest.json), and [the research method and limitations](../../docs/robustness_study_2026.md).\n"
    (Path(out)/"dashboard.md").write_text(report)
