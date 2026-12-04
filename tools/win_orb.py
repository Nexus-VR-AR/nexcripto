#!/usr/bin/env python3
"""Simulação (paper) do rompimento da 1ª hora no mini-índice (WIN), com negócios oficiais da B3.
Uso: python3 tools/win_orb.py AAAA-MM-DD [AAAA-MM-DD ...]   -> atualiza data/win.json
Regra: faixa = máxima/mínima das 09:00 às 10:00; depois das 10:00, compra no rompimento da máxima ou
vende no rompimento da mínima (uma operação por dia); stop no lado oposto; senão sai às 17:45.
Custo: 35 pontos por operação (ida e volta). 2 minicontratos, R$ 0,20 por ponto. Capital inicial R$ 10.000."""
import sys, json, subprocess, re, os, collections, tempfile
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=os.path.join(ROOT,'data','win.json')
COST=35; N=2; PT=0.20; CAP0=10000.0
def fetch(day):
    z=tempfile.mktemp(suffix='.zip')
    subprocess.run(['curl','-s','-m','600','-A','Mozilla/5.0','-o',z,f'https://arquivos.b3.com.br/rapinegocios/tickercsv/{day}'],check=False)
    if not os.path.exists(z) or os.path.getsize(z)<1000: return None
    p=subprocess.run(f"unzip -p {z} | grep -E '^[0-9-]+;WIN[FGHJKMNQUVXZ][0-9]{{2}};'",shell=True,capture_output=True,text=True)
    os.remove(z); by=collections.defaultdict(list)
    for ln in p.stdout.splitlines():
        f=ln.split(';')
        if f[2]!='0': continue
        by[f[1]].append((f[5],float(f[3].replace(',','.')),int(f[4])))
    if not by: return None
    code=max(by,key=lambda k:sum(q for _,_,q in by[k])); t=sorted(by[code]); return code,t
def run(day):
    r=fetch(day)
    if not r: return None
    code,t=r
    rng=[p for h,p,_ in t if '090000000'<=h<'100000000']
    if len(rng)<100: return None
    hi,lo=max(rng),min(rng); d=dict(data=day,contrato=code,maxima=hi,minima=lo,direcao=None)
    pos=None
    for h,p,_ in t:
        if h<'100000000': continue
        if h>'174500000': break
        last=(h,p)
        if pos is None:
            if p>hi: pos=(1,hi,lo,h)
            elif p<lo: pos=(-1,lo,hi,h)
        else:
            s,e,st,_h=pos
            if (s==1 and p<=st) or (s==-1 and p>=st):
                d.update(direcao='COMPRA' if s==1 else 'VENDA',entrada=e,hora_entrada=_h[:2]+':'+_h[2:4],saida=st,motivo='STOP',hora_saida=h[:2]+':'+h[2:4]); pos='done'; break
    if pos and pos!='done':
        s,e,st,_h=pos; d.update(direcao='COMPRA' if s==1 else 'VENDA',entrada=e,hora_entrada=_h[:2]+':'+_h[2:4],saida=last[1],motivo='FECHAMENTO',hora_saida='17:45')
    if d['direcao']:
        s=1 if d['direcao']=='COMPRA' else -1
        d['pontos']=round(s*(d['saida']-d['entrada'])-COST,1); d['resultado_brl']=round(d['pontos']*PT*N,2)
    else: d.update(pontos=0,resultado_brl=0.0,motivo='SEM ROMPIMENTO')
    return d
def main(days):
    S=json.load(open(OUT)) if os.path.exists(OUT) else dict(operacoes=[])
    have={o['data'] for o in S['operacoes']}
    for day in days:
        if day in have: continue
        d=run(day); print(day,d and (d['direcao'],d['pontos']))
        if d: S['operacoes'].append(d)
    S['operacoes'].sort(key=lambda o:o['data'])
    # saldo com imposto de 20% sobre o lucro líquido do mês (prejuízo abate meses seguintes)
    eq=CAP0; carry=0; pk=CAP0; dd=0; meses=[]; cur=None; g=0
    def close_month():
        nonlocal eq,carry,g
        base=g-carry; tax=0.2*base if base>0 else 0; carry=0 if base>0 else -base; eq-=tax
        meses.append(dict(mes=cur,bruto=round(g,2),imposto=round(tax,2),liquido=round(g-tax,2),saldo=round(eq,2)))
    for o in S['operacoes']:
        m=o['data'][:7]
        if cur and m!=cur: close_month(); g=0
        cur=m; eq+=o['resultado_brl']; g+=o['resultado_brl']; o['saldo']=round(eq,2); pk=max(pk,eq); dd=min(dd,eq/pk-1)
    prov=max(0,0.2*(g-carry)); ops=[o for o in S['operacoes'] if o['direcao']]
    S['resumo']=dict(capital_inicial=CAP0,contratos=N,saldo=round(eq-prov,2),imposto_provisionado=round(prov,2),operacoes=len(ops),
        acerto=round(100*sum(1 for o in ops if o['pontos']>0)/len(ops),1) if ops else None,pontos=round(sum(o['pontos'] for o in ops),1),
        queda_max_pct=round(dd*100,2),inicio=S['operacoes'][0]['data'] if S['operacoes'] else None,atualizado=S['operacoes'][-1]['data'] if S['operacoes'] else None)
    S['meses']=meses
    json.dump(S,open(OUT,'w'),ensure_ascii=False,indent=1)
    print(json.dumps(S['resumo'],ensure_ascii=False))
if __name__=='__main__': main(sys.argv[1:])
