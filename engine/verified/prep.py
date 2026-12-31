# 入力(inputs)と結果(results)を別ファイルに分離。inputsにはresult由来の値を一切入れない
import json,glob,os,sys,pandas as pd,numpy as np
def n(x):
    try: return float(x)
    except: return np.nan
def parse(f):
    J=json.load(open(f))['programs']['stadiums'];I=[];Q=[]
    for s,S in J.items():
        for rn,r in S['races'].items():
            res=r.pop('result',None) or {}          # ここで結果を切り離す
            rs=r.get('racers') or {};pv=r.get('preview') or {};P=pv.get('racers') or {}
            if len(rs)!=6: continue
            day=r['date'].replace('-','');rid=f"{day}_{int(s):02d}_{int(rn):02d}"
            for k in '123456':
                a=rs[k];p=P.get(k) or {}
                I.append(dict(rid=rid,day=day,closed=r['closed_at'],lane=int(k),st=int(s),rn=int(rn),grade=n(r['grade_number']),dayno=n(r['day_number']),num=int(a['number'] or 0),
                 rank=n(a['rank_number']),age=n(a['age']),wt=n(a['weight']),F=n(a['flying_count']),ast=n(a['average_start_timing']),nwr=n(a['national_win_rate']),n2=n(a['national_top_2_percent']),n3=n(a['national_top_3_percent']),
                 lwr=n(a['local_win_rate']),l2=n(a['local_top_2_percent']),l3=n(a['local_top_3_percent']),m2=n(a['motor_top_2_percent']),m3=n(a['motor_top_3_percent']),b2=n(a['boat_top_2_percent']),
                 course=n(p.get('course_number')),est=n(p.get('start_timing')),ext=n(p.get('exhibition_time')),tilt=n(p.get('tilt_adjustment')),pwt=n(p.get('weight')),
                 wind=n(pv.get('wind_speed')),wdir=n(pv.get('wind_direction_number')),wave=n(pv.get('wave_height')),temp=n(pv.get('air_temperature')),wtemp=n(pv.get('water_temperature'))))
            tri=[t for t in ((res.get('payouts') or {}).get('trifecta') or []) if t.get('amount') and str(t.get('combination')).count('-')==2]
            rr=res.get('racers') or {}
            if tri: Q.append(dict(rid=rid,day=day,tri='|'.join(t['combination'] for t in tri),pay='|'.join(str(t['amount']) for t in tri),refund=json.dumps(res.get('refunds') or []),
                **{f'pl{k}':n((rr.get(k) or {}).get('place_number')) for k in '123456'},**{f'co{k}':n((rr.get(k) or {}).get('course_number')) for k in '123456'},**{f'rs{k}':n((rr.get(k) or {}).get('start_timing')) for k in '123456'}))
    return I,Q
def results(d='.'):
    """前日までの結果。1日ごとのファイル results_YYYYMMDD.pkl を順に足す"""
    return pd.concat([pd.read_pickle(f) for f in [os.path.join(d,'results_known.pkl'),os.path.join(d,'results_SEALED_1228.pkl')]+sorted(glob.glob(os.path.join(d,'results_2*.pkl')))],ignore_index=True)
if __name__=='__main__':
    I=[];Q=[]
    for f in sorted(glob.glob('raw/b_*.json')):
        a,b=parse(f);I+=a;Q+=b
    I=pd.DataFrame(I);Q=pd.DataFrame(Q);I.to_pickle('inputs.pkl')
    Q[Q.day<'20261228'].to_pickle('results_known.pkl');Q[Q.day=='20261228'].to_pickle('results_SEALED_1228.pkl')
    print(len(I)//6,len(Q),(Q.day=='20261228').sum(),[c for c in I.columns])
