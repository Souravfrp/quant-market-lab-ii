"""I visualize completed-window results without fitting or changing forecasts."""
from pathlib import Path
import argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from src.evaluate_november_december_2026 import ROOT, OUTPUTS, METHODS, ASSETS, rows

LABELS = dict(zip(METHODS, ["Ridge", "Constant", "Rolling-20", "EWMA", "Ridge + EWMA"]))
COLORS = ["#376B91", "#BB721D", "#247C78"]
INK = "#162F43"
SUB = "#486275"
GRID = "#DCE5EB"
ACCENT = "#247C78"
NEG = "#B55547"
POS = "#287F77"
MONTHS = ["October", "November", "December"]
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.titlesize":14,
    "axes.labelsize":11,"axes.labelcolor":SUB,"xtick.color":INK,"ytick.color":INK,
    "text.color":INK,"axes.edgecolor":GRID,"axes.spines.top":False,
    "axes.spines.right":False,"axes.spines.left":False,"axes.spines.bottom":False,
    "figure.facecolor":"white","axes.facecolor":"white","savefig.facecolor":"white"})

def tidy(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)

def header(fig, title, subtitle):
    fig.text(.055,.958,title,fontsize=22,weight="bold",ha="left",va="top")
    fig.text(.055,.890,subtitle,fontsize=11.5,color=SUB,ha="left",va="top")

def footer(fig, note):
    fig.text(.055,.026,note,fontsize=9.2,color=SUB,ha="left",va="bottom")

def save(fig, path):
    fig.savefig(path,dpi=145,bbox_inches=None)
    plt.close(fig)

def monthly(month, results, destination):
    name = "November" if month=="2026-11" else "December"
    folder = results / OUTPUTS[month]
    daily=rows(folder/"daily_log_returns.csv")
    scores=[r for r in rows(folder/"forecast_errors.csv") if r["archive"]=="original"]
    profile=rows(folder/"etf_observed_profile.csv")
    actual=100*float(scores[0]["actual_decimal"])
    fig, axes=plt.subplots(2,2,figsize=(13,9))
    fig.subplots_adjust(left=.09,right=.96,top=.82,bottom=.105,hspace=.43,wspace=.33)
    header(fig,f"{name} 2026  |  Five-session SPY evaluation",
           f"Observed daily RMS: {actual:.4f}%  ·  Original forecasts use information through 31 August 2026")
    # Signed data: days are discrete, same vertical scales for both months.
    ax=axes[0,0]
    y=[100*float(r["SPY"]) for r in daily]
    bars=ax.bar(range(5),y,color=[POS if v>=0 else NEG for v in y],width=.62)
    ax.axhline(0,color=SUB,lw=.9)
    ax.set_xticks(range(5),[r["Date"][-2:] for r in daily])
    ax.set_xlabel(f"{name} session date")
    ax.set_ylabel("Daily log return (%)"); ax.set_ylim(-5.3,2.35)
    ax.set_title("1  What I observed each day",loc="left",weight="bold")
    for b,v in zip(bars,y):
        ax.annotate(f"{v:+.2f}%",(b.get_x()+b.get_width()/2,v),
                    xytext=(0,6 if v>=0 else -6),textcoords="offset points",
                    ha="center",va="bottom" if v>=0 else "top",fontsize=10)
    tidy(ax)
    # Values against observed horizontal reference.
    ax=axes[0,1]
    v=[100*float(r["forecast_decimal"]) for r in scores]
    bars=ax.bar(range(3),v,color=COLORS,width=.59)
    ax.axhline(actual,color=INK,linestyle=(0,(4,3)),lw=1.8)
    ax.text(.98,actual+.055,f"Observed {actual:.4f}%",transform=ax.get_yaxis_transform(),
        ha="right",va="bottom",fontsize=10,weight="bold")
    # Put labels inside bars so December's observed line cannot collide.
    for b,x in zip(bars,v):
        ax.text(b.get_x()+b.get_width()/2, x-.075,f"{x:.4f}%",ha="center",va="top",
                fontsize=10,color="white",weight="bold")
    ax.set_xticks(range(3),[LABELS[r["method"]] for r in scores]);ax.set_ylim(0,2.55)
    ax.set_ylabel("Daily RMS (%)")
    ax.set_title("2  Frozen forecast vs. observed RMS",loc="left",weight="bold");tidy(ax)
    # Error scale shared across windows; label very small December errors.
    ax=axes[1,0]
    v=[100*float(r["absolute_error_decimal"]) for r in scores]
    bars=ax.bar(range(3),v,color=COLORS,width=.59)
    for b,x in zip(bars,v):
        ax.annotate(f"{x:.4f}",(b.get_x()+b.get_width()/2,x),xytext=(0,5),
                    textcoords="offset points",ha="center",fontsize=10,weight="bold")
    ax.set_xticks(range(3),[LABELS[r["method"]] for r in scores]);ax.set_ylim(0,1.85)
    ax.set_ylabel("Absolute error (percentage points)")
    ax.set_title("3  How far my forecasts missed",loc="left",weight="bold");tidy(ax)
    # Same asset ordering in each month; no forecast rankings for non-SPY assets.
    ax=axes[1,1]
    v=[100*float(r["five_return_rms_decimal"]) for r in profile]
    bars=ax.barh(range(8),v,color=[ACCENT]+["#97B1C2"]*7,height=.62)
    ax.set_yticks(range(8),[r["asset"] for r in profile]);ax.invert_yaxis();ax.set_xlim(0,5.8)
    ax.set_xlabel("Observed daily RMS (%)")
    for b,x in zip(bars,v):
        ax.annotate(f"{x:.2f}",(x,b.get_y()+b.get_height()/2),xytext=(5,0),
                    textcoords="offset points",va="center",fontsize=9)
    ax.set_title("4  Eight-ETF observed move sizes",loc="left",weight="bold");tidy(ax,"x")
    footer(fig,"I use archived Yahoo adjusted closes and frozen forecast CSVs.  Five returns form one RMS target; other ETFs are descriptive only.")
    save(fig,destination/f"{name.lower()}_2026_evaluation.png")

def original_comparison(results,destination):
    comp=results/"october_december_2026_comparison"
    data=rows(comp/"original_forecast_errors.csv")
    windows=rows(comp/"observed_windows.csv")
    fig,ax=plt.subplots(1,2,figsize=(13,6.5))
    fig.subplots_adjust(left=.075,right=.96,top=.71,bottom=.16,wspace=.29)
    header(fig,"Three completed windows  |  Original baseline experiment",
           "Same information cutoff: 31 August 2026  ·  Three discrete five-session target windows")
    x=np.arange(3);w=.19
    for i,m in enumerate(METHODS[:3]):
        v=[100*float(next(r["forecast_decimal"] for r in data if r["method"]==m and r["target_month"]==s["target_month"])) for s in windows]
        ax[0].bar(x+(i-1.5)*w,v,w,color=COLORS[i],label=LABELS[m])
        errs=[100*float(next(r["absolute_error_decimal"] for r in data if r["method"]==m and r["target_month"]==s["target_month"])) for s in windows]
        b=ax[1].bar(x+(i-1)*.24,errs,.22,color=COLORS[i],label=LABELS[m])
        for bar,value in zip(b,errs):
            ax[1].annotate(f"{value:.3f}",(bar.get_x()+bar.get_width()/2,value),
                xytext=(0,5),textcoords="offset points",ha="center",fontsize=8.8,rotation=0)
    actual=[100*float(s["actual_decimal"]) for s in windows]
    b=ax[0].bar(x+1.5*w,actual,w,color=INK,label="Observed")
    for bar,value in zip(b,actual):
        ax[0].annotate(f"{value:.4f}",(bar.get_x()+bar.get_width()/2,value),
               xytext=(0,5),textcoords="offset points",ha="center",fontsize=9,weight="bold")
    ax[0].set_title("Observed RMS vs. frozen predictions",loc="left",weight="bold")
    ax[0].set_ylabel("Daily RMS (%)");ax[0].set_ylim(0,2.55)
    ax[1].set_title("Absolute forecast errors",loc="left",weight="bold")
    ax[1].set_ylabel("Absolute error (percentage points)");ax[1].set_ylim(0,1.85)
    for a in ax:
        a.set_xticks(x,MONTHS);tidy(a)
    handles,labels=ax[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="upper center",bbox_to_anchor=(.53,.825),ncol=4,frameon=False,fontsize=10)
    footer(fig,"I use the October Yahoo reconciliation and December 18 Yahoo snapshots.  I treat each error as a window-specific result.")
    save(fig,destination/"original_three_window_comparison.png")

def vintage_comparison(results,destination):
    data=rows(results/"october_december_2026_comparison"/"all_forecast_errors.csv")
    fig,axes=plt.subplots(1,2,figsize=(13,6.6),sharex=True)
    fig.subplots_adjust(left=.14,right=.96,top=.73,bottom=.17,wspace=.30)
    header(fig,"Does the later information cutoff improve accuracy?",
           "Matched November and December windows  ·  Separate five-method EWMA experiment archives")
    positions=np.arange(5)
    for ax,month,name in zip(axes,["2026-11","2026-12"],MONTHS[1:]):
        for archive,color,offset,label in [("august_ewma","#537C9A",-.17,"August 31 cutoff"),("october_ewma","#D18A38",.17,"October 7 cutoff")]:
            values=[100*float(next(r["absolute_error_decimal"] for r in data if r["archive"]==archive and r["method"]==m and r["target_month"]==month)) for m in METHODS]
            bars=ax.barh(positions+offset,values,.31,color=color,label=label)
            for b,v in zip(bars,values):
                ax.annotate(f"{v:.4f}",(v,b.get_y()+b.get_height()/2),xytext=(4,0),
                    textcoords="offset points",va="center",fontsize=8.7)
        ax.set_yticks(positions,[LABELS[m] for m in METHODS]);ax.invert_yaxis()
        ax.set_xlim(0,2.03);tidy(ax,"x");ax.set_xlabel("Absolute error (percentage points)")
        ax.set_title(name,loc="left",weight="bold")
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="upper center",bbox_to_anchor=(.54,.825),ncol=2,frameon=False)
    footer(fig,"I compare information sets, not a controlled change in one feature.  The October-cutoff forecasts were not used for the October target.")
    save(fig,destination/"ewma_cutoff_comparison.png")

def plot(results,destination):
    destination=Path(destination)
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite {destination}")
    destination.mkdir(parents=True)
    for month in OUTPUTS: monthly(month,results,destination)
    original_comparison(results,destination)
    vintage_comparison(results,destination)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results",type=Path,default=ROOT/"results"/"rebuilt_nov_dec_2026")
    p.add_argument("--output",type=Path,default=ROOT/"results"/"rebuilt_nov_dec_figures")
    a=p.parse_args()
    plot(a.results,a.output)
