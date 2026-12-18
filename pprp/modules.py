import csv
import io
import math
from datetime import date, datetime
from flask import request, abort, flash, redirect, session, render_template_string, url_for


def register_modules(app, db, base, periods, current_period):
    def page(**context):
        return render_template_string(base.replace('BODY', "{% include 'modules.html' %}"), **context)

    with db() as c:
        c.execute("""create table if not exists piezometer_readings(
            point text not null, dt text not null, level real not null,
            primary key(point,dt))""")

    from pathlib import Path
    maps_ready=all(Path(__file__).with_name(f).is_file() for f in ('project.json','jps.json'))

    @app.get('/project-map')
    def project_map():
        return page(maps_ready=maps_ready,map_mode='project',title='Project Map')

    @app.get('/canal-blocks')
    def canal_blocks():
        return page(maps_ready=maps_ready,map_mode='canal',title='Canal Blocks')

    @app.get('/project-map/jps')
    def jps_data():
        from flask import send_file
        from pathlib import Path
        return send_file(Path(__file__).with_name('jps.json'),mimetype='application/json')

    @app.get('/project-map/data')
    def project_data():
        from flask import send_file
        from pathlib import Path
        response=send_file(Path(__file__).with_name('project.json'),mimetype='application/json')
        response.headers['Cache-Control']='private, no-store'
        return response

    if __package__:
        from .grm import register_grm
        from .assets import register_assets
    else:
        from grm import register_grm
        from assets import register_assets
    register_grm(app, db, page)
    register_assets(app, db, page)

    @app.post('/piezometer/upload')
    def piezo_upload():
        file=request.files.get('file')
        if not file or not file.filename.lower().endswith('.csv'):
            abort(400)
        line=1
        try:
            rows=csv.DictReader(io.TextIOWrapper(file.stream,encoding='utf-8-sig',newline=''),strict=True)
            if set(rows.fieldnames or []) != {'piezometer_id','timestamp','water_level_cm'}:
                raise ValueError
            added=skipped=0
            with db() as c:
                for row in rows:
                    line=rows.line_num
                    if None in row or None in row.values():
                        raise ValueError
                    point=row['piezometer_id'].strip()
                    dt=datetime.fromisoformat(row['timestamp'].strip())
                    level=float(row['water_level_cm'])
                    if not point or len(point)>100 or dt.tzinfo or not math.isfinite(level):
                        raise ValueError
                    result=c.execute('insert or ignore into piezometer_readings values(?,?,?)',
                                     (point,str(dt),level))
                    added+=result.rowcount
                    skipped+=1-result.rowcount
                if not added+skipped:
                    raise ValueError
                message=f'Piezometer CSV · {added:,} added · {skipped:,} existing timestamps skipped.'
                c.execute('insert into audit(actor,action) values(?,?)',(session['user'],message))
            flash(message)
        except (ValueError,csv.Error):
            flash(f'Invalid CSV near row {line}. Nothing saved. Check the template and date format.')
        return redirect(url_for('piezometer',mr=request.form.get('mr','MR3')))

    @app.get('/piezometer')
    def piezometer():
        mr=current_period()
        if mr not in periods:
            abort(400)
        start,end=periods[mr]
        with db() as c:
            points=[r[0] for r in c.execute('select distinct point from piezometer_readings order by point')]
            point=request.args.get('point') or (points[0] if points else '')
            data=c.execute("""select substr(dt,1,7),count(*),round(avg(level),2),min(level),max(level)
                from piezometer_readings where point=? and dt>=? and dt<? group by 1 order by 1""",
                (point,start,end+'Z')).fetchall()
        first=date.fromisoformat(start)
        last=date.fromisoformat(end)
        keys=[date(i//12,i%12+1,1) for i in range(first.year*12+first.month-1,last.year*12+last.month)]
        values={r[0]:r[2] for r in data}
        low=math.floor(min(values.values(),default=0))-1
        high=math.ceil(max(values.values(),default=0))+1
        series=[(point,'#45f79b')]
        lines=[(point,series[0][1],[values.get(d.strftime('%Y-%m')) for d in keys])]
        return page(piezo=True,points=points,point=point,current_mr=mr,periods=periods,
                    monthly=data,series=series,months=[d.strftime('%b %y') for d in keys],
                    charts=[('Mean water level','cm',low,high,lines)])
