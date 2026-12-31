import os,sys,re,struct,pytest
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,os.path.join(R,'cloud'));import app
F=os.environ.get('SHARE_HTML')
def test_icon():
    b=app.icon(180);assert b[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',b[16:24])==(180,180)
@pytest.mark.skipif(not F,reason='元のページがない')
def test_same_content():
    h=open(F,encoding='utf-8').read();o=app.build(h,'20261231')
    for t in('<li data-','class=pg','class=sw','<table'): assert h.count(t)==o.count(t)
    g=lambda s:re.findall(r'<div class=k>.*?</div>',s,re.S);assert sorted(g(h))==sorted(g(o));assert '番人気を' not in o and 'claude' not in o and o.count('<main>')==1
