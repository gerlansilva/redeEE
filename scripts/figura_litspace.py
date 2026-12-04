"""Figura da rede no estilo do LitSpace (áreas suaves por bloco, círculos translúcidos, linhas finas,
rótulos com contorno claro e legenda em cartão). Seleção, blocos e posições são as mesmas de figura_estatica.py
(motor de layout do programa Redes). Uso: python3 figura_litspace.py [grau_min] [saida.png] [rede.json]
Saída: PNG e SVG com o mesmo nome."""
import os,sys
if os.environ.get('PYTHONHASHSEED')!='0':   # Louvain depende da ordem de hash: fixa para reproduzir a mesma figura
    os.environ['PYTHONHASHSEED']='0'; os.execv(sys.executable,[sys.executable]+sys.argv)
import json,math,collections
import numpy as np, networkx as nx
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch, Circle
import matplotlib.patheffects as pe
from redes.viz import similitude

gmin=int(sys.argv[1]) if len(sys.argv)>1 else 3
out=sys.argv[2] if len(sys.argv)>2 else 'rede_figura_litspace.png'
d=json.load(open(sys.argv[3] if len(sys.argv)>3 else 'rede.json'))

AGG={'Pesquisadores anglo-americanos de EE','Pesquisadores brasileiros de EE','Pesquisadores latino-americanos em EE','Pesquisadores brasileiros formados no exterior','Pesquisa em EE de língua espanhola e portuguesa','Escola espanhola de Educação Estatística'}
syn={n['id'] for n in d['nodes'] if n['type'] in('documento','marco') or n['id'] in AGG}
G=nx.Graph(); claims=collections.defaultdict(set)
for e in d['edges']:
    a,b=e['source'],e['target']
    if a==b or a in syn or b in syn: continue
    claims[frozenset((a,b))].add((e['source'],e['relation'],e['target']))
for k,v in sorted(claims.items(),key=lambda kv:sorted(kv[0])):
    a,b=sorted(k); G.add_edge(a,b,weight=len(v))
core=[n for n in G if G.degree(n)>=gmin]
H=G.subgraph(core).copy(); H.remove_nodes_from([n for n in list(H) if H.degree(n)==0])
H=H.subgraph(max(nx.connected_components(H),key=len)).copy()
comms=nx.community.louvain_communities(H,weight='weight',seed=3)
comms=sorted(comms,key=lambda c:-sum(H.degree(n,weight='weight') for n in c))
com={n:i for i,c in enumerate(comms) for n in c}
ids={n:'n%d'%i for i,n in enumerate(H)}; inv={v:k for k,v in ids.items()}
formas=[dict(id=ids[n],forma=n if len(n)<=34 else n[:32]+'…',frequencia=int(H.degree(n,weight='weight')),comunidade=com[n],resumos=H.degree(n),idioma='pt') for n in H]
T=nx.maximum_spanning_tree(H,weight='weight'); tree={frozenset(e) for e in T.edges()}
arestas=[dict(origem=ids[a],destino=ids[b],peso=float(w['weight']),tipo='arvore' if frozenset((a,b)) in tree else 'extra') for a,b,w in H.edges(data=True)]
res=dict(formas=formas,arestas=arestas,comunidades=[],n_resumos=0,idiomas_nas_formas=['pt'],n_extras=0,parametros={})
pos=similitude.layout(res)          # x,y,r,fs,tw,txt,com por nó
for v in pos.values(): v['x']*=0.95; v['y']*=0.95

# ---- redistribuição: afasta os blocos e remove sobreposição de círculos e rótulos ----
def redistribuir(pos,esc_bloco=1.25,it=600):
    ks=list(pos)
    cs={}
    for k in ks: cs.setdefault(pos[k]['com'],[]).append(k)
    gx=np.mean([pos[k]['x'] for k in ks]); gy=np.mean([pos[k]['y'] for k in ks])
    for c,m in cs.items():          # afasta cada bloco do centro geral (os blocos ficam mais distintos)
        cx=np.mean([pos[k]['x'] for k in m]); cy=np.mean([pos[k]['y'] for k in m])
        nx_,ny_=gx+(cx-gx)*esc_bloco,gy+(cy-gy)*esc_bloco
        for k in m: pos[k]['x']+=nx_-cx; pos[k]['y']+=ny_-cy
    hw={k:max(pos[k]['tw']*0.5,pos[k]['r']*1.7+8)+8 for k in ks}     # meia-largura reservada (rótulo)
    hh={k:max(pos[k]['fs']*0.95,pos[k]['r']*1.7+6)+4 for k in ks}      # meia-altura reservada
    for _ in range(it):
        mov=False
        for a in range(len(ks)):
            for b in range(a+1,len(ks)):
                i,j=ks[a],ks[b]
                dx=pos[j]['x']-pos[i]['x']; dy=pos[j]['y']-pos[i]['y']
                ox=hw[i]+hw[j]-abs(dx); oy=hh[i]+hh[j]-abs(dy)
                if ox>0 and oy>0:
                    mov=True
                    if oy<=ox*0.6 or ox<=0:
                        s_=(1 if dy>=0 else -1)*(oy/2+0.5); pos[i]['y']-=s_; pos[j]['y']+=s_
                    else:
                        s_=(1 if dx>=0 else -1)*(ox/2+0.5)*0.6; pos[i]['x']-=s_; pos[j]['x']+=s_
        if not mov: break
redistribuir(pos)

# ---- estilo LitSpace (paleta "Tinta", áreas suaves, círculos 0,78, linhas finas, rótulos com contorno) ----
TINTA=[(73,122,195),(209,159,37),(181,73,82),(23,193,179),(173,149,247),(139,136,22),(233,120,115),(145,90,150),(97,158,191),(44,120,101)]
cor=lambda c:np.array(TINTA[c%len(TINTA)])/255
ids_l=list(pos); X=np.array([[pos[i]['x'],pos[i]['y']] for i in ids_l])
tw=np.array([pos[i]['tw']*0.65+pos[i]['r']*2 for i in ids_l])
x0=(X[:,0]-tw).min()-40; x1=(X[:,0]+tw).max()+40; y0=X[:,1].min()-60; y1=X[:,1].max()+50
RH=34
NLEG=len(set(pos[i]['com'] for i in ids_l)); y0-=NLEG*RH+16+40   # faixa livre no topo para a legenda
W=x1-x0; Hh=y1-y0
S=1.0                                   # fator de escala dos símbolos (a figura é maior que a tela do programa)
freq=np.array([pos[i]['freq'] for i in ids_l],float); nrm=np.sqrt((freq-freq.min())/max(freq.max()-freq.min(),1))
nrm_d=dict(zip(ids_l,nrm))
fam='Inter'
try: fm.findfont('Inter',fallback_to_default=False)
except Exception: fam='DejaVu Sans'
DPI=200; FW=12.0; FH=FW*Hh/W
fig=plt.figure(figsize=(FW,FH),dpi=DPI); ax=fig.add_axes([0,0,1,1]); ax.set_xlim(x0,x1); ax.set_ylim(y1,y0); ax.axis('off')
fig.patch.set_facecolor('white')
pt=lambda px: px*(FW*72/W)               # unidades do desenho -> pontos tipográficos

# áreas suaves: união de discos por bloco, com alfa 0,11
gx=np.linspace(x0,x1,int(W/2)); gy=np.linspace(y0,y1,int(Hh/2)); XX,YY=np.meshgrid(gx,gy)
for c in sorted(set(com.values())):
    mem=[i for i in ids_l if pos[i]['com']==c]
    if len(mem)<2: continue
    m=np.zeros_like(XX,bool)
    for i in mem:
        r=pos[i]['r']*1.7+20+16*nrm_d[i]
        m|=(XX-pos[i]['x'])**2+(YY-pos[i]['y'])**2<=r*r
    img=np.zeros(m.shape+(4,)); img[...,:3]=cor(c); img[...,3]=m*0.11
    ax.imshow(img,extent=(x0,x1,y1,y0),origin='upper',zorder=1,interpolation='bilinear')

# linhas: do mesmo bloco, na cor do item (0,4); entre blocos, cinza (0,16); espessura pela força
pmax=max(a['peso'] for a in arestas)
for a in sorted(arestas,key=lambda a:a['peso']):
    u,v=a['origem'],a['destino']; mesmo=pos[u]['com']==pos[v]['com']
    rel=math.sqrt(a['peso']/pmax)
    col=cor(pos[u]['com']) if mesmo else np.array([140,140,140])/255
    al=(0.45 if mesmo else 0.30)*(1.0 if a['tipo']=='arvore' else 0.7)
    ax.plot([pos[u]['x'],pos[v]['x']],[pos[u]['y'],pos[v]['y']],color=col,alpha=al,lw=pt(0.5+2.0*rel)*0.55,solid_capstyle='round',zorder=2)

# círculos (maiores por último ficam atrás dos menores? como no LitSpace: de trás para a frente = menores por cima)
ordem=sorted(ids_l,key=lambda i:-nrm_d[i])
for i in reversed(ordem):
    r=pos[i]['r']*1.7
    ax.add_patch(Circle((pos[i]['x'],pos[i]['y']),r,facecolor=cor(pos[i]['com']),alpha=0.78,edgecolor='white',lw=0.9,zorder=3))

# rótulos: tamanho pela frequência, maiores primeiro, sem colisão, contorno claro
fig.canvas.draw(); rend=fig.canvas.get_renderer(); caixas=[]
def cabe(bb):
    return not any(bb.x0<c.x1 and bb.x1>c.x0 and bb.y0<c.y1 and bb.y1>c.y0 for c in caixas)
colocados=0
for i in ordem:
    tam=pos[i]['fs']*pt(1)*1.12
    t=ax.text(pos[i]['x'],pos[i]['y'],pos[i]['txt'],fontsize=tam,family=fam,color='#111',ha='center',va='center',zorder=5,
              path_effects=[pe.withStroke(linewidth=2.8,foreground=(1,1,1,0.8))])
    bb=t.get_window_extent(rend).expanded(1.03,1.05)
    if cabe(bb): caixas.append(bb); colocados+=1; continue
    t.remove()
    for dx in (1,-1):   # sem espaço no centro: rótulo ao lado do círculo
        r=pos[i]['r']*1.7
        t=ax.text(pos[i]['x']+dx*(r+4),pos[i]['y'],pos[i]['txt'],fontsize=tam,family=fam,color='#111',ha='left' if dx>0 else 'right',va='center',zorder=5,
                  path_effects=[pe.withStroke(linewidth=2.8,foreground=(1,1,1,0.8))])
        bb=t.get_window_extent(rend).expanded(1.03,1.05)
        if cabe(bb): caixas.append(bb); colocados+=1; break
        t.remove()

# legenda em cartão (canto superior direito), como no LitSpace
cs=collections.Counter(com.values()); nomes={}
for c in cs:
    mem=sorted([n for n in H if com[n]==c],key=lambda n:-H.degree(n,weight='weight'))[:2]
    nomes[c]=', '.join((m.split(' (')[0] if len(m)>24 else m) if len(m)<=28 else m[:26]+'…' for m in mem)
linhas=[f'Bloco {c+1}: {nomes[c]} ({cs[c]})' for c in sorted(cs)]
fs=7.6
tt=[fig.text(0,0,l,fontsize=fs,family=fam) for l in linhas]; fig.canvas.draw()
lw=max(t.get_window_extent(rend).width for t in tt); [t.remove() for t in tt]
tw_ax=lw*(W/(FW*DPI)); bw=tw_ax+46; bh=len(linhas)*RH+16
lx=x1-bw-10; ly=y0+14
ax.add_patch(FancyBboxPatch((lx,ly),bw,bh,boxstyle='round,pad=0,rounding_size=10',facecolor=(1,1,1,0.95),edgecolor='#d0d5dd',lw=0.9,zorder=8))
for k,c in enumerate(sorted(cs)):
    cy=ly+8+RH/2+k*RH
    ax.add_patch(Circle((lx+16,cy),5.2,facecolor=cor(c),edgecolor='none',zorder=9))
    ax.text(lx+30,cy,linhas[k],fontsize=fs*(W/(FW*DPI))*0+fs,family=fam,color='#222',ha='left',va='center',zorder=9)

fig.savefig(out,dpi=DPI,facecolor='white')
fig.savefig(os.path.splitext(out)[0]+'.svg',facecolor='white')
print('nós',len(H),'ligações',H.number_of_edges(),'blocos',len(comms),'rótulos',colocados,'/',len(H))
