"""Serve reproducible outlook artifacts; never deserialize uploaded models."""
import json
from functools import lru_cache
from climate import ROOT
CROPS={
'General farming':'Review local soil moisture, irrigation access and district agrometeorological advisories before choosing a crop or sowing date.',
'Jowar / sorghum':'Discuss sowing timing and water conservation practices with the local agriculture office; annual rain alone cannot identify establishment moisture.',
'Bajra / pearl millet':'Compare seasonal water availability and soil conditions before planning a rainfed millet crop.',
'Soybean':'Review field drainage and local sowing advisories. An annual total cannot identify damaging dry spells or waterlogging during crop growth.',
'Cotton':'Plan water access around locally advised crop stages and check field drainage; no yield or pest prediction is made here.',
'Rice':'Assess reliable water supply and drainage for your field; regional annual rainfall does not establish paddy suitability.',
'Wheat':'Assess stored soil moisture and irrigation availability for the rabi season; annual mean temperature does not predict heat during grain filling.'}
@lru_cache(maxsize=1)
def records():return json.loads((ROOT/'models/forecast/districts.json').read_text())
@lru_cache(maxsize=1)
def metrics():return json.loads((ROOT/'models/forecast/metrics.json').read_text())

def predict(body):
    district=body.get('district');year=body.get('year',2026)
    if district not in records():raise ValueError('Choose a valid Maharashtra district.')
    if isinstance(year,bool) or str(year) not in [str(y) for y in range(2026,2031)]:raise ValueError('Choose a whole year from 2026 to 2030.')
    year=int(year);crop=body.get('crop','General farming');farming=body.get('farming','Rainfed')
    if crop not in CROPS or farming not in ['Rainfed','Irrigated','Not specified']:raise ValueError('Choose a supported crop and farming context.')
    r=json.loads(json.dumps(records()[district]));selected=next(x for x in r['outlooks'] if x['year']==year)
    changes={t:round(selected[t]['value']-r['baseline'][t],2) for t in ['temperature','rainfall','monsoon']}
    rain_pct=round(changes['rainfall']/r['baseline']['rainfall']*100,1)
    notes=[CROPS[crop]]
    notes.append('Rainfed planning: retain contingency options for dry spells and use local sowing advisories.' if farming=='Rainfed' else 'Irrigation planning: assess your actual water source and field requirements before budgeting water.')
    if rain_pct<-10:notes.append('Estimated annual rain is below the project baseline. Review storage and water-saving options; this is not a drought declaration.')
    elif rain_pct>10:notes.append('Estimated annual rain is above the project baseline. Review drainage and storage options; this is not a flood forecast.')
    else:notes.append('Estimated annual rainfall is near the project baseline. Individual rain spells can still vary substantially.')
    if changes['temperature']>.5:notes.append('The estimate is warmer than the project baseline. Review heat exposure and locally recommended crop calendars.')
    r.update(year=year,selected=selected,changes=changes,rain_change_pct=rain_pct,crop=crop,farming=farming,guidance=notes,mode='Future outlook',disclaimer='Experimental annual climate outlook based on data through 2025. Not a daily weather forecast, official alert, crop-yield forecast or emissions-scenario climate projection.',band_note=metrics()['band_note'],evaluation=metrics()['horizons'][str(year-2025)])
    return r
