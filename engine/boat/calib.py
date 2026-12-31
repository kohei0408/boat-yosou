"""5点の合計確率を、実際の当たりやすさに合わせる補正。係数は10/30〜11/28の過去データだけで決める。予想と5点は変えない"""
import json,os
import numpy as np
F=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'data','calib.json')
def adjust(s,ver):
    if not os.path.exists(F): return None
    k=json.load(open(F,encoding='utf-8')).get(('motor' if 'motor' in ver else 'v6')+('1' if 'あり' in ver else '0'))
    return None if not k else float(1/(1+np.exp(-(k[0]+k[1]*np.log(s/(1-s))))))
def fit():
    from .improve import data,lab,W,VA,CI,pickle
    from scipy.optimize import minimize
    _,Q=data();O={};sg=lambda x:1/(1+np.exp(-x))
    for m in(0,1):
        for pv in(0,1):
            E=pickle.load(open(os.path.join(W,f'ev_{pv}{m}.pkl'),'rb'));a=E['r']<VA;P=E['P'][a];y=np.array([CI[tuple(t)] for t in lab(E['r'][a],Q)]);o=np.argsort(-P,1,kind='stable')[:,:5]
            s=np.take_along_axis(P,o,1).sum(1);h=(o==y[:,None]).any(1);x=np.log(s/(1-s));t=minimize(lambda t:-np.log(np.where(h,sg(t[0]+t[1]*x),1-sg(t[0]+t[1]*x))).mean(),[0,1]).x;O[('v6','motor')[m]+str(pv)]=[float(v) for v in t]
    json.dump(O,open(F,'w',encoding='utf-8'));print(O)
if __name__=='__main__': fit()
