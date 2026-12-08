from pathlib import Path
from functools import lru_cache
import json, math
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parent
DISTRICTS=pd.read_csv(ROOT/'data/districts.csv')
DISCLAIMER='Academic screening indicator, not an official warning, disaster probability, or validated climate projection.'
@lru_cache(maxsize=1)
def daily():
    p=ROOT/'data/processed/daily.csv'
    if not p.exists():raise ValueError('Dataset missing. Run python scripts/fetch_data.py first.')
    d=pd.read_csv(p,parse_dates=['date'])
    if d[['tmean','tmax','rain']].isna().any().any():raise ValueError('Incomplete weather data. Redownload the dataset before analysis.')
    if d.duplicated(['district','date']).any():raise ValueError('Duplicate district/date records detected.')
    d['year']=d.date.dt.year;d['month']=d.date.dt.month
    return d
@lru_cache(maxsize=1)
def annual():
    d=daily().copy();d['heat_day']=(d.tmax>=35).astype(int);d['heavy_day']=(d.rain>=64.5).astype(int)
    a=d.groupby(['district','year']).agg(temp=('tmean','mean'),rain=('rain','sum'),heat_days=('heat_day','sum'),heavy_days=('heavy_day','sum'),count=('date','size')).reset_index()
    expected=pd.to_datetime(a.year.astype(str)+'-12-31').dt.dayofyear
    if (a['count']!=expected).any():raise ValueError('Incomplete year detected; partial years cannot be scored.')
    return a

def clamp(x):return max(0,min(100,float(x)))
def calculate_risk(temp, rain, baseline_rain, heat_days, heavy_days):
    if not all(math.isfinite(float(x)) for x in [temp,rain,baseline_rain,heat_days,heavy_days]):raise ValueError('Inputs must be finite numbers.')
    if not (-30<=temp<=55 and 0<=rain<=15000 and baseline_rain>0 and 0<=heat_days<=366 and 0<=heavy_days<=366):raise ValueError('Climate inputs are outside supported ranges.')
    deficit=max(0,1-rain/baseline_rain)
    heat=clamp(heat_days/90*100);dry=clamp(deficit/0.5*100);wet=clamp(heavy_days/10*100)
    score=round(.35*heat+.40*dry+.25*wet,1)
    return dict(score=score,level='Low' if score<25 else 'Moderate' if score<50 else 'High' if score<75 else 'Very high',heat=round(heat,1),water_deficit=round(dry,1),heavy_rain=round(wet,1),rain_departure_pct=round((rain/baseline_rain-1)*100,1))

def analysis(district,year,inputs=None):
    inputs=inputs or {};a=annual();a=a[a.district==district].sort_values('year');selected=a[a.year==year]
    if selected.empty:raise ValueError('No data for the selected district/year.')
    b=a[a.year.between(2000,2019)];r=selected.iloc[0];v={k:float(r[k]) for k in ['temp','rain','heat_days','heavy_days']}
    overrides={}
    for k in v:
        if inputs.get(k) not in (None,''):
            overrides[k]=float(inputs[k]);v[k]=overrides[k]
    for key in ['heat_days','heavy_days']:
        if not math.isfinite(v[key]) or not v[key].is_integer() or not 0<=v[key]<=int(r['count']):
            raise ValueError(f'{key} must be a whole-day count within the selected year.')
    score=calculate_risk(**v,baseline_rain=float(b.rain.mean()))
    suggestions=[]
    if score['heat']>=25:suggestions.append('Heat: plan outdoor tasks for cooler hours and check local heat advisories before scheduling field work.')
    if score['water_deficit']>=25:suggestions.append('Water: review stored water and irrigation needs; discuss suitable sowing dates and water-saving practices with your local agriculture office.')
    if score['heavy_rain']>=25:suggestions.append('Heavy rain: inspect drainage, keep electrical equipment above likely water entry points, and follow official local warnings.')
    if inputs.get('farming')=='Rainfed':suggestions.append('Rainfed farming: use local agrometeorological advisories for sowing decisions; this annual indicator cannot predict the next rain spell.')
    if inputs.get('farming')=='Irrigated':suggestions.append('Irrigated farming: review irrigation efficiency and water availability; local soil and crop measurements are needed for irrigation quantities.')
    if not suggestions:suggestions.append('Maintain water storage and drainage plans and review official district advisories during extreme weather.')
    months=daily();months=months[(months.district==district)&(months.year==year)].groupby('month').agg(temp=('tmean','mean'),rain=('rain','sum')).reset_index().round(2)
    meta=DISTRICTS[DISTRICTS.district==district].iloc[0]
    return dict(district=district,year=year,taluka=str(inputs.get('taluka',''))[:100],village=str(inputs.get('village',''))[:100],farming=inputs.get('farming','Not specified'),mode='User scenario' if overrides else 'Historical reanalysis',overrides=overrides,values=v,risk=score,baseline={'period':'2000–2019','rain':round(float(b.rain.mean()),2),'temp':round(float(b.temp.mean()),2)},trends={'temperature_c_per_decade':round(float(np.polyfit(a.year,a.temp,1)[0])*10,3),'rain_mm_per_decade':round(float(np.polyfit(a.year,a.rain,1)[0])*10,2),'period':f'{int(a.year.min())}–{int(a.year.max())}'},annual=a.round(2).to_dict('records'),monthly=months.to_dict('records'),suggestions=suggestions,location={'latitude':float(meta.latitude),'longitude':float(meta.longitude),'grid_latitude':round(float(meta.latitude)*2)/2,'grid_longitude':round(float(meta.longitude)/.625)*.625,'scope':'NASA POWER / MERRA-2 cell near district headquarters (0.5° × 0.625°). Nearby districts can share a cell. Taluka/village names are annotations only.'},disclaimer=DISCLAIMER)

def coverage():
    a=annual();rows=[]
    for d in DISTRICTS.district:
        x=a[a.district==d];rows.append(dict(district=d,years=len(x),start=int(x.year.min()) if len(x) else None,end=int(x.year.max()) if len(x) else None))
    return rows
