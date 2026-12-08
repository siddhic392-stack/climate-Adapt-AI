from pathlib import Path
import os,json,sqlite3,uuid,io,csv
from datetime import datetime,timezone
from flask import Flask,render_template,request,jsonify,session,send_file,send_from_directory,render_template_string
from climate import ROOT,DISTRICTS,analysis,coverage
import forecasts

def create_app(config=None):
    app=Flask(__name__);instance=ROOT/'instance';instance.mkdir(exist_ok=True)
    secret=instance/'secret.key'
    if not secret.exists():secret.write_text(uuid.uuid4().hex+uuid.uuid4().hex);secret.chmod(0o600)
    app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY',secret.read_text()),DATABASE=str(instance/'climate.sqlite3'),MAX_CONTENT_LENGTH=64*1024,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax')
    if config:app.config.update(config)
    with sqlite3.connect(app.config['DATABASE']) as db:
        db.execute('CREATE TABLE IF NOT EXISTS predictions (id TEXT PRIMARY KEY, owner TEXT NOT NULL, created TEXT NOT NULL, result TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS analyses (id TEXT PRIMARY KEY, owner TEXT NOT NULL, created TEXT NOT NULL, result TEXT NOT NULL)')
    @app.before_request
    def identify():
        if 'owner' not in session:session['owner']=uuid.uuid4().hex
        if 'csrf' not in session:session['csrf']=uuid.uuid4().hex
        if request.method=='POST' and request.headers.get('X-CSRF-Token')!=session['csrf']:return jsonify(error='Session expired; reload the page.'),403
    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options']='nosniff';response.headers['X-Frame-Options']='DENY';response.headers['Referrer-Policy']='same-origin';response.headers['Cache-Control']='no-store';return response
    @app.get('/')
    def index():
        path=ROOT/'frontend/dist/index.html'
        if not path.exists():return 'Frontend build missing. Run npm ci and npm run build in frontend/.',503
        return render_template_string(path.read_text(),csrf=session['csrf'])
    @app.get('/assets/<path:filename>')
    def frontend_assets(filename):return send_from_directory(ROOT/'frontend/dist/assets',filename)
    @app.get('/api/bootstrap')
    def bootstrap():return jsonify(csrf=session['csrf'],districts=DISTRICTS.district.tolist(),years=list(range(2026,2031)),crops=list(forecasts.CROPS))
    @app.get('/api/forecast-metrics')
    def forecast_metrics():return jsonify(forecasts.metrics())
    @app.post('/api/predict')
    def prediction():
        body=request.get_json(silent=True)
        if not isinstance(body,dict):return jsonify(error='Send a JSON object.'),400
        try:r=forecasts.predict(body)
        except (ValueError,TypeError) as e:return jsonify(error=str(e)),400
        r['id']=uuid.uuid4().hex;r['created']=datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(app.config['DATABASE']) as db:db.execute('INSERT INTO predictions VALUES (?,?,?,?)',(r['id'],session['owner'],r['created'],json.dumps(r)))
        return jsonify(r)
    def saved_prediction(ident):
        with sqlite3.connect(app.config['DATABASE']) as db:row=db.execute('SELECT result FROM predictions WHERE id=? AND owner=?',(ident,session['owner'])).fetchone()
        return json.loads(row[0]) if row else None
    @app.get('/api/predictions')
    def predictions():
        with sqlite3.connect(app.config['DATABASE']) as db:rows=db.execute('SELECT result FROM predictions WHERE owner=? ORDER BY created DESC LIMIT 30',(session['owner'],)).fetchall()
        return jsonify([{k:r[k] for k in ['id','district','year','mode','created','crop']} for row in rows for r in [json.loads(row[0])]])
    @app.get('/api/predictions/<ident>')
    def prediction_detail(ident):
        r=saved_prediction(ident)
        return jsonify(r) if r else (jsonify(error='Prediction not found.'),404)
    @app.get('/forecast-report/<ident>')
    def prediction_report(ident):
        r=saved_prediction(ident)
        return render_template('forecast_report.html',r=r) if r else ('Not found',404)
    @app.get('/forecast-export/<ident>')
    def prediction_export(ident):
        r=saved_prediction(ident)
        if not r:return jsonify(error='Prediction not found.'),404
        s=io.StringIO();w=csv.writer(s);w.writerow(['year','temperature_C','temperature_lower','temperature_upper','rainfall_mm','rainfall_lower','rainfall_upper','monsoon_mm','monsoon_lower','monsoon_upper'])
        for row in r['outlooks']:w.writerow([row['year']]+[row[t][k] for t in ['temperature','rainfall','monsoon'] for k in ['value','lower','upper']])
        return send_file(io.BytesIO(s.getvalue().encode()),mimetype='text/csv',as_attachment=True,download_name=r['district'].replace(' ','_')+'_outlook_2026_2030.csv')
    @app.get('/api/coverage')
    def data_coverage():return jsonify(coverage())
    @app.post('/api/analyze')
    def analyze():
        body=request.get_json(silent=True)
        if not isinstance(body,dict):return jsonify(error='Send a JSON object.'),400
        if body.get('district') not in DISTRICTS.district.values:return jsonify(error='Choose a valid Maharashtra district.'),400
        try:
            result=analysis(body['district'],int(body.get('year',2025)),body)
        except (ValueError,TypeError,OverflowError) as e:return jsonify(error=str(e)),400
        result['id']=uuid.uuid4().hex;result['created']=datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(app.config['DATABASE']) as db:
            db.execute('INSERT INTO analyses VALUES (?,?,?,?)',(result['id'],session['owner'],result['created'],json.dumps(result)))
        return jsonify(result)
    def stored(ident):
        with sqlite3.connect(app.config['DATABASE']) as db:return db.execute('SELECT result FROM analyses WHERE id=? AND owner=?',(ident,session['owner'])).fetchone()
    @app.get('/api/history')
    def history():
        with sqlite3.connect(app.config['DATABASE']) as db:rows=db.execute('SELECT result FROM analyses WHERE owner=? ORDER BY created DESC LIMIT 30',(session['owner'],)).fetchall()
        return jsonify([dict((k,r[k]) for k in ['id','district','year','created','mode','risk']) for row in rows for r in [json.loads(row[0])]])
    @app.get('/api/history/<ident>')
    def detail(ident):
        row=stored(ident)
        return jsonify(json.loads(row[0])) if row else (jsonify(error='Analysis not found.'),404)
    @app.get('/report/<ident>')
    def report(ident):
        row=stored(ident)
        return render_template('report.html',r=json.loads(row[0])) if row else ('Not found',404)
    @app.get('/export/<ident>')
    def export(ident):
        row=stored(ident)
        if not row:return jsonify(error='Analysis not found.'),404
        r=json.loads(row[0]);s=io.StringIO();w=csv.DictWriter(s,fieldnames=r['annual'][0].keys());w.writeheader();w.writerows(r['annual'])
        return send_file(io.BytesIO(s.getvalue().encode()),mimetype='text/csv',as_attachment=True,download_name=r['district'].replace(' ','_')+'_annual.csv')
    @app.get('/api/kaggle')
    def kaggle():
        import pandas as pd
        region=request.args.get('region','MADHYA MAHARASHTRA')
        allowed=['KONKAN & GOA','MADHYA MAHARASHTRA','MARATHWADA','VIDARBHA']
        if region not in allowed:return jsonify(error='Unknown region.'),400
        frame=pd.read_csv(ROOT/'data/processed/kaggle_regional_rainfall.csv')
        frame=frame[frame.SUBDIVISION==region];skipped=int(frame.ANNUAL.isna().sum())
        rows=frame[['YEAR','ANNUAL']].dropna().to_dict('records')
        normals=pd.read_csv(ROOT/'data/processed/kaggle_maharashtra_normals.csv')[['DISTRICT','ANNUAL','Jun-Sep']].to_dict('records')
        return jsonify(regional=rows,normals=normals,skipped=skipped)
    @app.get('/api/models')
    def models():
        paths=[ROOT/'models/metrics.json',ROOT/'models/estimates.json']
        if not all(p.exists() for p in paths):return jsonify(error='Run python scripts/train_model.py.'),404
        return jsonify(metrics=json.loads(paths[0].read_text()),estimates=json.loads(paths[1].read_text()))
    return app
if __name__=='__main__':create_app().run(host='127.0.0.1',port=int(os.environ.get('PORT',5000)),debug=False)
