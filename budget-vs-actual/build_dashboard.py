"""Create an offline OPEX report from the SQLite project. Python 3.9+, no extra packages.
Run from the project folder: python3 build_dashboard.py
Optional: python3 build_dashboard.py --database /path/to/finance_analytics.db --no-open
Uses only the five source views and vw_monthly_opex, opening SQLite read-only.
The HTML contains aggregated financial data. Only share the synthetic dataset.
"""
import argparse
import json
import sqlite3
import webbrowser
from decimal import Decimal
from pathlib import Path
from datetime import datetime
from collections import defaultdict

def cents(value):
    if value is None:
        raise ValueError("A required financial amount is missing.")
    scaled = Decimal(str(value)) * 100
    if scaled != scaled.to_integral_value() or not scaled.is_finite():
        raise ValueError("Expected an amount with at most two decimal places.")
    return int(scaled)

def extract(db):
    """One row per company, year, period, cost center and account."""
    fields = """SELECT company_code, currency, fiscal_year, month, department_type,
                       cost_center_id, cost_center_name, gl_account_id, account_name,
                       budget, net_expense, reversal_amount, expense_before_reversals,
                       variance_amount
                FROM vw_monthly_opex
                ORDER BY company_code, fiscal_year, month, cost_center_id, gl_account_id"""
    rows, seen, company_currency = [], set(), {}
    totals = {}
    for r in db.execute(fields):
        if any(x is None or not str(x).strip() for x in r[:9]):
            raise ValueError("A company, month or account label is missing.")
        co, yr, mo, cc, gl = (int(r[i]) for i in (0,2,3,5,7))
        key = (co,yr,mo,cc,gl)
        if key in seen or not 1 <= mo <= 12:
            raise ValueError("Duplicate or invalid reporting key: " + str(key))
        seen.add(key)
        if r[1] not in ('USD','EUR','INR') or company_currency.setdefault(co,r[1]) != r[1]:
            raise ValueError("Unexpected or mixed company currency.")
        budget, actual, rev, before, variance = map(cents,r[9:])
        if before + rev != actual or actual - budget != variance:
            raise ValueError("Amounts do not reconcile for " + str(key))
        totals[key] = (budget,actual)
        rows.append([co,r[1],yr,mo,r[4],cc,r[6],gl,r[8],budget,actual,rev])
    if not rows:
        raise ValueError("No OPEX data available.")
    # Compare each amount with independently aggregated source entries.
    control = defaultdict(lambda: [0,0])
    budget_sql = """SELECT company_code, fiscal_year, month, cost_center_id, gl_account_id,
                           planned_amount FROM vw_financial_plan
                    WHERE plan_version=1 AND financial_category='OPEX' AND month BETWEEN 1 AND 12"""
    actual_sql = """SELECT company_code, fiscal_year, accounting_period, cost_center_id,
                           gl_account_id, local_currency_amount
                    FROM vw_actual_transactions JOIN vw_gl_account USING(gl_account_id)
                    WHERE financial_category='OPEX' AND accounting_period BETWEEN 1 AND 12"""
    for idx,sql in enumerate((budget_sql,actual_sql)):
        keys = set()
        for r in db.execute(sql):
            key = tuple(map(int,r[:5]))
            if not idx and key in keys:
                raise ValueError("Duplicate budget key: " + str(key))
            control[key][idx] += cents(r[5])
            keys.add(key)
        if keys != seen:
            raise ValueError("The source and reporting keys differ. Review missing data.")
    if any(tuple(control[k]) != totals[k] for k in seen):
        raise ValueError("Source amounts differ from the reporting view.")
    return rows

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database',type=Path,default=Path('sap-fpa-dataset-main/data/finance_analytics.db'))
    parser.add_argument('--no-open', action='store_true')
    args = parser.parse_args()
    path = args.database.expanduser().resolve()
    if not path.is_file():
        raise SystemExit("Database not found. Run from the Budget vs Actual Analysis folder or specify --database.")
    try:
        db = sqlite3.connect(path.as_uri()+'?mode=ro', uri=True)
        try:
            db.execute("BEGIN")
            rows = extract(db)
        finally:
            db.close()
        data = json.dumps(rows, ensure_ascii=True, separators=(',',':')).replace('<',r'\u003c')
        html = TEMPLATE.replace('__REPORT_DATA__', data)
        out = Path.cwd() / ('OPEX_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.html')
        with out.open('x',encoding='utf-8') as dest:
            dest.write(html)
    except (sqlite3.Error,ValueError,OSError,ArithmeticError) as e:
        raise SystemExit('Dashboard generation stopped: '+str(e))
    print(f'Validated {len(rows):,} records. Saved {out}')
    if not args.no_open:
        webbrowser.open(out.as_uri())


TEMPLATE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Atlas • Budget vs actual</title>
<style>
:root{--ink:#162c36;--mut:#556a75;--teal:#087669;--green:#007769;--red:#b64322;--line:#dce4e5;--bg:#f4f7f7;--pale:#e5f4ee;--coral:#d46743;--gray:#617788;--shadow:0 2px 3px #1a394104}
*{box-sizing:border-box} html{font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;color:var(--ink);background:var(--bg);font-variant-numeric:tabular-nums}body,h1,h2,p{margin:0}
main,.nav{width:94%;max-width:1392px;margin:auto}
header{background:white;border-bottom:1px solid var(--line)}.nav,.h,.actions,.brand,.tabs,.legend,.inline{display:flex;align-items:center;gap:12px}.nav,.h{justify-content:space-between}.nav{min-height:66px}.brand{gap:10px;font-size:21px;font-weight:740;letter-spacing:-.8px}.brand small{border-left:1px solid var(--line);padding-left:17px;margin-left:7px;font-weight:500;font-size:14px;letter-spacing:.1px;color:var(--mut)}
.mark{display:flex;align-items:flex-end;gap:3px;transform:skewX(-13deg);width:30px;height:27px}.mark i{display:block;width:7px;border-radius:2px;background:#087669;height:90%}.mark i:first-child{height:45%;background:#75cbb3}.mark i:nth-child(2){height:68%;background:#1e9b85}
button,select{font:inherit;font-weight:540;background:white;color:var(--ink);border:1px solid var(--line);border-radius:8px;cursor:pointer;min-height:38px;padding:7px 13px}button:hover,select:hover{background:#eef6f4;border-color:#97b8b2}button:focus-visible,select:focus-visible,a:focus-visible{outline:3px solid #2c81b3;outline-offset:2px}.primary{background:var(--ink);color:white;border-color:var(--ink);display:flex;align-items:center;gap:10px}.primary:hover{background:#255162}.down{width:14px;height:14px;line-height:10px;border-bottom:1px solid;text-align:center;font-size:18px}
.ghost{border:0;background:transparent;color:var(--mut);padding:6px 9px}.ghost:hover{color:var(--teal)}.circ{font:700 12px Georgia;border:1.5px solid;display:inline-grid;place-items:center;width:16px;height:16px;border-radius:50%;margin-right:5px}
.intro{margin:26px 0 19px;flex-wrap:wrap}.intro h1{font-size:32px;letter-spacing:-1.2px;line-height:1.2;margin-bottom:5px}.sub{color:var(--mut);font-size:13px}.shortcut{border:1px solid #bcdcd4;background:#ecf7f2;color:#06675e;font-weight:600}.shortcut span{margin-left:8px;font-size:16px}
.filters{display:grid;grid-template-columns:1.08fr .72fr 1fr 1.3fr 1.39fr auto;align-items:end;gap:12px;margin-bottom:19px}
label{min-width:0;display:block;font-size:12px;font-weight:600;color:var(--mut)}select{display:block;font-size:14px;font-weight:450;width:100%;min-width:0;padding:8px 10px;height:40px;text-overflow:ellipsis}label select{margin-top:6px}.filters .ghost{height:40px}
.panel{background:white;border:1px solid var(--line);border-radius:15px;box-shadow:var(--shadow);min-width:0}
.stats{display:grid;grid-template-columns:repeat(4,1fr);margin-bottom:16px;overflow:hidden}
.stat{position:relative;padding:20px 23px;min-width:0}.stat+.stat:before{content:"";position:absolute;left:0;top:22px;bottom:22px;border-left:1px solid var(--line)}
.stat .tag{display:block;font-weight:550;color:var(--mut);font-size:13px}.number{display:block;font-size:clamp(23px,2.25vw,34px);line-height:1.22;letter-spacing:-1px;font-weight:650;margin:7px 0 6px;white-space:nowrap}
.stat .sub{font-size:12px;display:flex;align-items:center;gap:7px;min-height:21px}.count{font-weight:450;font-size:.66em;color:#778993}
.ticks{display:flex;gap:4px;max-width:184px;height:8px;margin-top:14px;margin-bottom:6px}.ticks i{border-radius:2px;flex:auto;height:100%;background:#9ad5c3}.ticks .high{background:var(--coral)}.ticks .flat{background:var(--line)}
.charts{display:grid;grid-template-columns:1.53fr 1fr;gap:16px;margin-bottom:16px}
.charts .panel{padding:19px 22px 14px}h2{font-size:17px;font-weight:650;letter-spacing:-.4px}.legend{font-size:12px;color:var(--mut);gap:14px}.legend span{display:flex;align-items:center;gap:6px}.sw{width:10px;height:10px;border-radius:3px;display:inline-block;background:#149480}.sw.dot{width:16px;border-radius:0;height:0;border-top:2px dashed #364b78}.sw.orange{background:var(--coral)}
#trend{position:relative;height:231px;margin:10px -5px 0}canvas{display:block;position:absolute;width:100%;height:100%}
.hotspot{background:transparent;border-radius:4px;position:absolute;top:1px;height:calc(100% - 22px);border:none;padding:0}.hotspot:hover,.hotspot:focus-visible{background:#4177710c}
#tip{z-index:9;position:absolute;pointer-events:none;top:0;color:white;background:#142d37fa;padding:13px 16px;box-shadow:0 5px 18px #12344128;border-radius:10px;width:235px;font-size:12px}.tline{display:flex;justify-content:space-between;gap:10px;margin-top:7px}.tline:last-child{border-top:1px solid #ffffff38;padding-top:6px}#tip strong{font-size:14px}.caption{margin-top:6px;color:var(--mut);font-size:12px;line-height:1.5;min-height:18px}
#group{font-size:12px;min-height:30px;height:31px;width:auto;padding:3px 6px}
#bars{display:flex;flex-direction:column;justify-content:center;min-height:207px;margin:8px 0 4px}.barrow{display:grid;align-items:center;grid-template-columns:minmax(105px,1.35fr) minmax(60px,1.1fr) 75px;gap:11px;font-size:13px;min-height:34px}.barrow .bname{white-space:nowrap;text-overflow:ellipsis;overflow:hidden}.track{display:flex;position:relative;align-items:center;height:100%;min-height:34px}.track:before{position:absolute;left:50%;width:1px;background:#d4dee0;top:0;bottom:0;content:""}.track i{display:block;background:#149480;height:12px;position:absolute;right:50%;border-radius:3px 0 0 3px}.track i.high{left:50%;right:auto;background:var(--coral);border-radius:0 3px 3px 0}.amt{text-align:right;font-weight:600}.good{color:var(--green)}.bad{color:var(--red)}.chip{display:inline-block;border-radius:5px;background:var(--pale);padding:2px 7px;font-size:12px;color:var(--green);font-weight:650}.chip.bad{background:#ffede5;color:var(--red)}.chip.zero{background:#e9eef0;color:var(--mut)}.break .legend{margin:12px 0}
.detail{overflow:hidden}.tablehead{padding:17px 22px;flex-wrap:wrap}.tabs{background:#eef2f3;gap:2px;padding:3px;border-radius:8px}.tabs button{background:transparent;min-height:29px;border:0;font-size:12px;color:var(--mut);padding:6px 12px;border-radius:6px}.tabs button:hover{color:var(--ink)}.tabs button[aria-pressed=true]{background:white;color:var(--ink);box-shadow:0 1px 3px #2f474828;font-weight:600}.scroll{overflow:auto}table{width:100%;font-size:13px;white-space:nowrap;border-collapse:collapse}td,th{text-align:right;padding:12px 16px;border-top:1px solid #e7eced}th{background:#f8fafa;color:var(--mut);font-size:12px;font-weight:550}th:first-child,td:first-child{text-align:left;padding-left:22px}td:first-child{font-weight:530}td:last-child,th:last-child{padding-right:22px}tbody tr:hover{background:#f4faf8}tfoot{font-weight:650;background:#f3f8f7}tbody tr.reversed{background:#f2f7fc}.zero{color:#73858a}
footer{display:flex;justify-content:space-between;gap:18px;margin:16px 0 30px;font-size:12px;color:var(--mut);flex-wrap:wrap}dialog{border:0;max-width:510px;width:92%;color:var(--ink);border-radius:17px;box-shadow:0 20px 90px #05182844;padding:25px}dialog::backdrop{background:#14283666}dialog p{margin:15px 0;font-size:14px}dialog a{color:var(--teal)}#notice{background:#f1f8fb;border-left:3px solid #567ca8;padding:12px 16px;line-height:1.6;font-size:13px;margin:0 20px 15px}#notice[hidden]{display:none}
@media(max-width:1100px){.charts{grid-template-columns:1.3fr 1fr}.charts .panel{padding:16px}.stat{padding:18px 16px}.barrow{font-size:12px;gap:7px}.filters{gap:7px}.brand small{font-size:13px}select{font-size:13px}}
@media(max-width:900px){.charts{grid-template-columns:1fr}.filters{grid-template-columns:1fr 1fr 1fr;gap:9px 12px}.stats{grid-template-columns:1fr 1fr}.stat:nth-child(3):before{border:none}.stat:nth-child(n+3){border-top:1px solid var(--line)}.barrow{grid-template-columns:1fr 1.6fr 78px}.brand small{display:none}#bars{min-height:0}.number{font-size:26px}.nav{min-height:60px}}
@media(max-width:600px){.intro{margin:18px 0 13px}.intro h1{font-size:27px}.filters{grid-template-columns:1fr 1fr;gap:8px}.nav,.actions{gap:6px}.brand{font-size:18px}.mark{height:23px;width:24px}.primary,.ghost,.shortcut{font-size:12px}.actions .ghost{padding:5px}.stat .tag,.stat .sub,.sub{font-size:11px}.stat{padding:14px 11px}.number{font-size:22px}.stat .sub{gap:4px;flex-wrap:wrap}.stat .sub .chip{font-size:11px}.stats{margin-bottom:12px}.charts .panel{padding:14px 12px}h2{font-size:15px}.legend{font-size:11px;gap:8px}.h{gap:6px}.tablehead{padding:14px 12px;gap:10px}.tabs{width:100%}.tabs button{flex:auto;padding:6px 3px;font-size:11px}.barrow{grid-template-columns:1.6fr 1fr 68px;font-size:11px}.charts{gap:12px;margin-bottom:12px}#trend{height:210px}.scroll td:first-child,.scroll th:first-child{position:sticky;left:0;background:white;box-shadow:2px 0 4px #162c3612;max-width:125px;white-space:normal;padding-left:12px}.tablehead .sub{font-size:12px}#notice{margin:0 10px 12px}.down{display:none}.intro .shortcut{padding:4px 8px;min-height:32px}.circ{margin-right:2px}}
</style>
</head>
<body>
<header><div class="nav"><div class="brand"><span class="mark" aria-hidden="true"><i></i><i></i><i></i></span>Atlas<small>Finance Engineering Lab</small></div><div class="actions"><button id="notes" class="ghost"><span class="circ">i</span>Data notes</button><button class="primary" id="export"><span class="down">↓</span>Export CSV</button></div></div></header>
<main>
<section class="h intro"><div><h1>Budget vs actual</h1><p class="sub" id="scope">Operating expenses</p></div><button class="shortcut" id="case">Explore R&amp;D travel <span>↗</span></button></section>
<div class="filters">
<label>Company<select id="company"></select></label>
<label>Fiscal year<select id="year"></select></label>
<label>Department<select id="dept"></select></label>
<label>Cost center<select id="center"></select></label>
<label>Expense category<select id="category"></select></label>
<button class="ghost" id="reset">↺ &nbsp;Reset</button>
</div>
<section class="panel stats" id="stats" aria-live="polite"></section>
<section class="charts">
<div class="panel"><div class="h"><h2>Monthly spending</h2><div class="legend"><span><i class="sw"></i>Actual</span><span><i class="sw dot"></i>Budget</span></div></div>
<div id="trend"><canvas id="canvas" aria-hidden="true"></canvas><div id="hit"></div><div id="tip" hidden></div></div>
<p class="caption" id="insight"></p></div>
<div class="panel break"><div class="h"><h2>Variance drivers</h2><select id="group" aria-label="Group variances by"><option value="category">Category</option><option value="dept">Department</option><option value="center">Cost center</option></select></div>
<div class="legend"><span><i class="sw"></i>Under budget</span><span><i class="sw orange"></i>Over budget</span></div>
<div id="bars"></div>
<p id="driver" class="caption"></p></div></section>
<section class="panel detail">
<div class="h tablehead"><div class="inline"><h2>Expense breakdown</h2><span class="sub" id="unit"></span></div>
<div class="tabs" id="tabs" aria-label="Group the table by"><button data-k="month">Month</button><button data-k="category">Category</button><button data-k="dept">Department</button><button data-k="center">Cost center</button></div></div>
<div id="notice" hidden></div>
<div class="scroll" tabindex="0" aria-label="Detailed expense table"><table><thead><tr><th id="dim">Month</th><th>Budget</th><th>Before reversals</th><th>Reversals</th><th>Net actual</th><th>Variance</th><th>Variance %</th></tr></thead><tbody id="detail"></tbody><tfoot id="total"></tfoot></table></div></section>
<footer><span id="recordCount"></span><span>Variance = net actual − budget &nbsp;·&nbsp; Positive amounts indicate overspending.</span></footer>
</main>
<dialog id="info"><div class="h"><h2>About this report</h2><button id="close" aria-label="Close notes">Close</button></div>
<p><b>Coverage.</b> Synthetic operating expenses from the six accounts classified as OPEX. Regular periods 1–12 only. Personnel, depreciation and special closing periods are separate. Budget uses version 1.</p>
<p><b>Amounts.</b> Each company uses its own currency. Net actual includes signed reversals. Before reversals excludes entries linked to an original document. A reversal alone cannot establish savings or explain the reason for spending.</p>
<p><b>Variance.</b> The report divides the total difference by the total budget. A zero budget has no percentage. Charts use rounded labels, and the table shows cents. Export CSV saves the current breakdown with the selected filters.</p>
<p><b>Offline snapshot.</b> Source amounts were checked against the original plan and journal by company, month, cost center and account. To see database changes, regenerate the file.</p>
<p class="sub">Adapted from <a href="https://doi.org/10.5281/zenodo.21888240" target="_blank" rel="noopener">A Synthetic SAP-Structured FP&amp;A Dataset with Plan Versions</a> by Ajay Kumar and Utkarsh Khaire, <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC BY 4.0</a>. Entries were filtered, grouped and compared in SQLite.</p></dialog>
<script id="dataset" type="application/json">__REPORT_DATA__</script>
<script>
"use strict";
const $=id=>document.getElementById(id);
const data=JSON.parse($('dataset').textContent).map(([company,currency,year,month,dept,center,centerText,category,account,b,a,r])=>({company:String(company),currency,year:String(year),month,dept,center:String(center),centerText,category:String(category),account,b,a,r}));
const names={1000:'Germany',2000:'United States',3000:'India',RND:'R&D',ADMIN:'Admin',PRODUCTION:'Production',SALES:'Sales'};
const months='January February March April May June July August September October November December'.split(' ');
const dim={month:'Month',dept:'Department',category:'Category',center:'Cost center'};
const keys=['company','year','dept','center','category'];
const full={dept:'All departments',center:'All cost centers',category:'All categories'};
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
let breakdown='category', scope=[], current=[], annual, chart=[], currency='', sign='',company='',year='';
function label(k,s){if(k==='month')return months[s.month-1];if(k==='category')return s.account;if(k==='center')return s.centerText.replace(/^Rnd /,'R&D ');if(k==='company')return (names[s.company]||s.company)+' · '+s.currency;return names[s[k]]||s[k]}
function setOptions(wanted){
 let rows=data;
 for(const k of keys){
  let opts=Array.from(new Map(rows.map(d=>[d[k],label(k,d)])));
  if(k==='year')opts.sort((a,b)=>b[0]-a[0]);else if(k==='center')opts.sort((a,b)=>a[0]-b[0]);else opts.sort((a,b)=>a[1].localeCompare(b[1]));
  if(full[k])opts.unshift(['',full[k]]);
  $(k).replaceChildren(...opts.map(([v,n])=>new Option(n,v)));
  $(k).value=opts.some(x=>x[0]===wanted[k])?wanted[k]:opts[0][0];
  if($(k).value)rows=rows.filter(s=>s[k]===$(k).value);
 }
 scope=rows;currency=rows[0].currency;sign=({EUR:'€',USD:'$',INR:'₹'})[currency];company=rows[0].company;year=rows[0].year;
 render()
}
function sum(rows,name){let b=0,a=0,r=0;for(let s of rows){b+=s.b;a+=s.a;r+=s.r}return {name,b,a,r,p:a-r,v:a-b}}
function group(k){let bins=new Map();for(let s of scope){if(!bins.has(s[k]))bins.set(s[k],[]);bins.get(s[k]).push(s)}
 let out=[...bins.values()].map(rows=>sum(rows,label(k,rows[0])));return k==='month'?out:out.sort((l,r)=>r.v-l.v)}
const fmt=n=>(Math.abs(n)/100).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
const dir=n=>n<0?'−':n>0?'+':'';
const money=(n,signed=false)=>(signed?dir(n):n<0?'−':'')+sign+fmt(n);
function short(n,signed=false,digits=2){const v=Math.abs(n)/100,div=v>=1e6?1e6:v>=1000?1000:1;
return (signed?dir(n):n<0?'−':'')+sign+(v/div).toFixed(digits)+(div===1e6?'M':div===1000?'K':'')}
const color=n=>n>0?'bad':n<0?'good':'zero';
const pct=t=>t.b?dir(t.v)+(100*Math.abs(t.v/t.b)).toFixed(2)+'%':'—';
const state=n=>n>0?'over budget':n<0?'under budget':'on budget';
function render(){
 $('tip').hidden=true;
 annual=sum(scope,'Total');chart=group('month');const t=annual;
 $('scope').textContent='Operating expenses  /  '+(names[company]||company)+'  /  FY '+year+'  /  '+currency;
 const stat=(label,value,sub,klass='')=>'<div class="stat"><span class="tag">'+label+'</span><span class="number '+klass+'">'+value+'</span><div class="sub">'+sub+'</div></div>';
 const times=chart.filter(t=>t.v>0).length;
 $('stats').innerHTML=stat('Total budget',short(t.b),money(t.b))+stat('Net actual',short(t.a),money(t.a))+
 stat('Variance',short(t.v,true),'<span class="chip '+color(t.v)+'">'+pct(t)+'</span>'+state(t.v),color(t.v))+
 stat('Months over budget',times+' <span class="count">/ '+chart.length+'</span>','<div class="ticks" style="width:100%">'+chart.map(m=>'<i title="'+m.name+' · '+state(m.v)+'" class="'+(m.v>0?'high':m.v<0?'':'flat')+'"></i>').join('')+'</div>');
 const worst=chart.reduce((a,b)=>a.v>b.v?a:b);
 $('insight').textContent=worst.v>0?worst.name+' had the largest overrun at '+money(worst.v)+' ('+pct(worst)+').':'Spending stayed within budget in every month.';
 $('recordCount').textContent='Synthetic SAP data  ·  '+scope.length.toLocaleString('en-US')+' monthly records  ·  Company '+company;
 $('unit').textContent=currency;
 draw();bars();table()
}
function bars(){
 const rows=group($('group').value),max=Math.max(1,...rows.map(x=>Math.abs(x.v)));
 $('bars').innerHTML=rows.map(t=>'<div class="barrow" title="'+esc(t.name)+' · '+money(t.v,true)+'"><span class="bname">'+esc(t.name)+'</span><span class="track"><i class="'+(t.v>0?'high':'')+'" style="width:'+Math.abs(t.v)/max*49+'%"></i></span><span class="amt '+color(t.v)+'">'+short(t.v,true)+'</span></div>').join('');
 const high=rows[0];
 $('driver').textContent=high.v>0?high.name+' exceeded budget by '+money(high.v)+'.':rows.filter(t=>t.v<0).length+' of '+rows.length+' below budget.';
}
function table(){
 current=group(breakdown);
 for(const el of $('tabs').children)el.setAttribute('aria-pressed',el.dataset.k===breakdown);
 $('dim').textContent=dim[breakdown];
 const line=t=>'<tr'+(t.r && breakdown==='month'?' class="reversed"':'')+'><td>'+esc(t.name)+'</td><td>'+money(t.b)+'</td><td>'+money(t.p)+'</td><td class="'+(t.r?'':'zero')+'">'+(t.r?money(t.r,true):'—')+'</td><td>'+money(t.a)+'</td><td class="'+color(t.v)+'">'+money(t.v,true)+'</td><td><span class="chip '+color(t.v)+'">'+pct(t)+'</span></td></tr>';
 $('detail').innerHTML=current.map(line).join('');
 $('total').innerHTML=line(annual);
 const flipped=chart.find(m=>m.p>m.b && m.a<m.b);
 $('notice').hidden=!(flipped&&breakdown==='month');
 if(flipped)$('notice').textContent=flipped.name+' moved from '+money(flipped.p-flipped.b)+' over budget to '+money(-flipped.v)+' under budget after '+money(-flipped.r)+' in reversals.';
}
function draw(){
 const canvas=$('canvas'),ctx=canvas.getContext('2d'),W=$('trend').clientWidth,H=$('trend').clientHeight;
 if(!W)return;
 const ratio=window.devicePixelRatio||1;canvas.width=Math.round(W*ratio);canvas.height=Math.round(H*ratio);
 ctx.scale(ratio,ratio);const narrow=W<480,L=narrow?53:60,B=H-28,T=13,stepX=(W-L-4)/chart.length;
 const high=Math.max(1,...chart.map(x=>Math.max(x.a,x.b))),low=Math.min(0,...chart.map(x=>Math.min(x.a,x.b)));
 const approx=(high-low)/4.4,scale=10**Math.floor(Math.log10(approx));
 const step=[1,1.5,2,2.5,3,4,5,6,8,10].find(x=>x*scale>=approx)*scale;
 const hi=Math.ceil(high/step)*step,lo=Math.floor(low/step)*step;
 const y=n=>B-(n-lo)/(hi-lo)*(B-T),x=i=>L+(i+0.5)*stepX;
 ctx.font=(narrow?'10':'11')+'px -apple-system,Arial,sans-serif';ctx.textBaseline='middle';ctx.fillStyle='#61757d';
 for(let n=lo;n<=hi;n+=step){
  ctx.beginPath();ctx.strokeStyle=n===0?'#bacacc':'#e6eded';ctx.moveTo(L,y(n));ctx.lineTo(W-4,y(n));ctx.stroke();ctx.textAlign='right';
  const unit=Math.max(Math.abs(lo),hi)>=1e8?1e8:1e5;
  ctx.fillText(n===0?sign+'0':(n<0?'−':'')+sign+Number((Math.abs(n)/unit).toFixed(2))+(unit===1e8?'M':'K'),L-8,y(n))
 }
 ctx.textAlign='center';
 chart.forEach((m,i)=>{
  let w=stepX*.53,top=Math.min(y(0),y(m.a)),h=Math.abs(y(m.a)-y(0));
  ctx.fillStyle='#199481';ctx.beginPath();if(ctx.roundRect)ctx.roundRect(x(i)-w/2,top,w,h,[4,4,0,0]);else ctx.rect(x(i)-w/2,top,w,h);ctx.fill();
  ctx.fillStyle='#546a74';ctx.fillText(m.name.slice(0,narrow?1:3),x(i),B+17)
 });
 ctx.strokeStyle='#354f7a';ctx.lineWidth=2.2;ctx.setLineDash([5,4]);ctx.beginPath();chart.forEach((m,i)=>ctx.lineTo(x(i),y(m.b)));ctx.stroke();ctx.setLineDash([]);
 $('hit').replaceChildren();$('tip').hidden=true;
 chart.forEach((m,i)=>{
  ctx.beginPath();ctx.arc(x(i),y(m.b),3.4,0,Math.PI*2);ctx.fillStyle='#fff';ctx.fill();ctx.stroke();
  const btn=document.createElement('button');btn.className='hotspot';btn.style.left=(L+i*stepX)+'px';btn.style.width=stepX+'px';
  btn.setAttribute('aria-label',m.name+' budget '+money(m.b)+', actual '+money(m.a)+', variance '+money(m.v,true));
  const tip=$('tip');const show=()=>{
   tip.innerHTML='<strong>'+m.name+'</strong>'+[['Budget',money(m.b)],['Before reversals',money(m.p)],['Reversals',money(m.r,true)],['Net actual',money(m.a)],['Variance',money(m.v,true)]].map(([a,b])=>'<div class="tline"><span>'+a+'</span><b>'+b+'</b></div>').join('');
   tip.style.left=Math.min(Math.max(0,x(i)>W/2?x(i)-247:x(i)+12),W-235)+'px';tip.hidden=false
  };
  btn.onmouseenter=btn.onfocus=btn.onclick=show;
  btn.onmouseleave=btn.onblur=()=>tip.hidden=true;
  $('hit').append(btn)
 })
}
function download(){
 const cell=v=>{let s=String(v);if(typeof v==='string' && /^[=+@-]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'};
 const header=['Company','Year','Currency','Department filter','Cost center filter','GL filter',dim[breakdown],'Budget','Before reversals','Reversals','Net actual','Variance','Variance %'];
 const body=current.map(t=>[Number(company),Number(year),currency,$('dept').value||'All',$('center').value||'All',$('category').value||'All',t.name,...[t.b,t.p,t.r,t.a,t.v].map(n=>n/100),t.b?Number((100*t.v/t.b).toFixed(2)):'']);
 const blob=new Blob(['\uFEFF'+[header,...body].map(r=>r.map(cell).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8;'});
 const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='OPEX_'+company+'_'+year+'_'+breakdown+'.csv';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)
}
for(const key of keys)$(key).onchange=()=>{
 const wanted=Object.fromEntries(keys.map(k=>[k,$(k).value]));
 if(key==='company'||key==='dept')wanted.center='';
 setOptions(wanted)
};
$('group').onchange=bars;
for(const btn of $('tabs').children)btn.onclick=()=>{breakdown=btn.dataset.k;table()};
$('export').onclick=download;
$('case').onclick=()=>{breakdown='month';$('group').value='category';setOptions({company:'2000',year:'2025',dept:'RND',center:'20000008',category:'700000'})};
$('reset').onclick=()=>{breakdown='category';$('group').value='category';setOptions({company:'2000',year:'2025'})};
$('notes').onclick=()=>$('info').showModal();$('close').onclick=()=>$('info').close();
document.addEventListener('keydown',e=>{if(e.key==='Escape')$('tip').hidden=true});
document.addEventListener('pointerdown',e=>{if(!e.target.classList.contains('hotspot'))$('tip').hidden=true});
$('reset').click();
new ResizeObserver(()=>draw()).observe($('trend'));
</script>
</body></html>
'''

if __name__ == '__main__':
    main()
