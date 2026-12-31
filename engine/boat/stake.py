"""1レースの予算を100円単位で配分する。表示と仮想計算だけに使い、購入はしない"""
import numpy as np
def split(w,total=1000,unit=100,least=1):
    """重みに比例して配分。各点に最低least口、端数は大きい順（合計は必ずtotal）"""
    w=np.maximum(np.asarray(w,float),1e-12);n=total//unit;b=np.full(len(w),least);r=n-b.sum()
    if r<0: raise ValueError('予算が足りない')
    x=w/w.sum()*n;x=np.maximum(x-least,0);x=x/x.sum()*r if x.sum()>0 else np.full(len(w),r/len(w));f=np.floor(x+1e-9).astype(int);k=r-f.sum()
    if k>0: f[np.argsort(-(x-f),kind='stable')[:k]]+=1
    return ((b+f)*unit).astype(int)
def plan(P,combos,total=1000):
    """買い目(文字列)の並びに対する金額。5点の合計確率が45%以上なら本命に厚く（確率の2乗）、それ以外は確率に比例"""
    from .cand import CI
    from .pick import LINE
    w=np.array([P[CI[tuple(int(v)-1 for v in c.split('-'))]] for c in combos],float)
    return split(w**2 if round(float(np.sort(P)[-5:].sum()),4)>=LINE else w,total).tolist()
