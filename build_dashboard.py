"""
Генерирует dashboard.html — интерактивный дашборд из CSV.
"""
import csv, json, os
from collections import defaultdict

CSV_PATH = os.path.join(os.path.dirname(__file__), "PP12_ISP23_dashboard.csv")
OUT_PATH = os.path.join(os.path.dirname(__file__), "dashboard.html")

rows = []
with open(CSV_PATH, encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        rows.append({
            "date":     r["date"],
            "category": r["category"],
            "sales":    float(r["sales"]),
            "profit":   float(r["profit"]),
            "region":   r["region"],
        })

js_rows = json.dumps(rows, ensure_ascii=False)

out = []
out.append("""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Дашборд продаж</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Segoe UI',sans-serif;background:#100820;color:#fff;padding:28px 16px}
h1{color:#ffd19d;font-size:1.4rem;text-align:center;margin-bottom:24px}
.filters{display:flex;gap:12px;flex-wrap:wrap;justify-content:center;margin-bottom:28px}
.filters label{font-size:.8rem;color:#aeb5bd;display:flex;flex-direction:column;gap:4px}
select,input[type=date]{background:#1a1030;border:1px solid #4d80c9;border-radius:6px;color:#fff;padding:7px 10px;font-size:.85rem;outline:none}
select:focus,input:focus{border-color:#ffd19d}
.btn{padding:8px 20px;background:#054494;color:#fff;border:none;border-radius:6px;cursor:pointer;font-size:.85rem;align-self:flex-end}
.btn:hover{background:#4d80c9}
.kpi-row{display:flex;gap:16px;flex-wrap:wrap;max-width:1200px;margin:0 auto 24px}
.kpi{flex:1;min-width:150px;background:#1a1030;border:1px solid #4d80c9;border-radius:10px;padding:18px;text-align:center}
.kpi-val{font-size:1.7rem;font-weight:700;color:#ffd19d}
.kpi-sub{font-size:.72rem;color:#aeb5bd;margin-top:3px}
.kpi-delta{font-size:.78rem;margin-top:4px}
.up{color:#5ae150}.down{color:#e93841}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:20px;max-width:1200px;margin:0 auto 24px}
.card{background:#1a1030;border:1px solid #4d80c9;border-radius:10px;padding:20px}
h2{color:#ffd19d;font-size:.95rem;margin-bottom:14px}
canvas{max-height:280px}
.full{max-width:1200px;margin:0 auto 24px}
table{width:100%;border-collapse:collapse;font-size:.82rem}
thead th{color:#aeb5bd;padding:6px 10px;border-bottom:1px solid #2a2050;text-align:left;font-weight:500}
td{padding:7px 10px;border-bottom:1px solid #1e1540}
tr:last-child td{border-bottom:none}
tbody tr:hover{background:#1e1540}
</style>
</head>
<body>
<h1>Дашборд продаж</h1>

<div class="filters">
  <label>Дата с<input type="date" id="f-from"></label>
  <label>Дата по<input type="date" id="f-to"></label>
  <label>Регион
    <select id="f-region"><option value="">Все</option></select>
  </label>
  <label>Категория
    <select id="f-cat"><option value="">Все</option></select>
  </label>
  <button class="btn" id="btn-apply">Применить</button>
  <button class="btn" id="btn-reset" style="background:#511e43">Сбросить</button>
</div>

<div class="kpi-row" id="kpi-row"></div>

<div class="grid">
  <div class="card"><h2>Продажи по дням</h2><canvas id="ch-line"></canvas></div>
  <div class="card"><h2>Прибыль по дням</h2><canvas id="ch-profit"></canvas></div>
</div>
<div class="grid">
  <div class="card"><h2>Продажи по категориям</h2><canvas id="ch-cat-bar"></canvas></div>
  <div class="card"><h2>Доля продаж по категориям</h2><canvas id="ch-pie"></canvas></div>
</div>
<div class="grid">
  <div class="card"><h2>Продажи по регионам</h2><canvas id="ch-region"></canvas></div>
  <div class="card"><h2>Прибыль по регионам</h2><canvas id="ch-region-profit"></canvas></div>
</div>
<div class="full card"><h2>Детализация по периоду</h2><div id="tbl-wrap"></div></div>

<script>
const RAW = """)
out.append(js_rows)
out.append(""";

const PAL = ['#4d80c9','#f1892d','#5ae150','#e93841','#ffd19d','#7d3ebf','#eb6c82','#1e8a4c','#ffa9a9','#aeb5bd'];
const al = (h,a) => h + Math.round(a*255).toString(16).padStart(2,'0');

const charts = {};

function mkChart(id, type, data, options){
  if(charts[id]) charts[id].destroy();
  charts[id] = new Chart(document.getElementById(id), {type, data, options});
}

const baseOpts = (yLabel) => ({
  plugins:{legend:{labels:{color:'#aeb5bd'}}},
  scales:{
    x:{ticks:{color:'#aeb5bd',maxRotation:45},grid:{color:'#2a2050'}},
    y:{ticks:{color:'#aeb5bd'},grid:{color:'#2a2050'},title:{display:!!yLabel,text:yLabel||'',color:'#aeb5bd'}}
  }
});

// заполняем фильтры
const regions = [...new Set(RAW.map(r=>r.region))].sort();
const cats    = [...new Set(RAW.map(r=>r.category))].sort();
const dates   = RAW.map(r=>r.date).sort();

document.getElementById('f-from').value = dates[0];
document.getElementById('f-to').value   = dates[dates.length-1];

regions.forEach(v => document.getElementById('f-region').innerHTML += '<option>'+v+'</option>');
cats.forEach(v    => document.getElementById('f-cat').innerHTML    += '<option>'+v+'</option>');

function getFiltered(){
  const from = document.getElementById('f-from').value;
  const to   = document.getElementById('f-to').value;
  const reg  = document.getElementById('f-region').value;
  const cat  = document.getElementById('f-cat').value;
  return RAW.filter(r =>
    (!from || r.date >= from) &&
    (!to   || r.date <= to)   &&
    (!reg  || r.region === reg) &&
    (!cat  || r.category === cat)
  );
}

function groupBy(arr, key, val){
  const m = {};
  arr.forEach(r => { m[r[key]] = (m[r[key]]||0) + r[val]; });
  return m;
}

function fmt(n){ return n >= 1e6 ? (n/1e6).toFixed(1)+'M' : n >= 1e3 ? (n/1e3).toFixed(1)+'K' : n.toFixed(0); }

function render(){
  const data = getFiltered();
  if(!data.length){ return; }

  // KPI
  const totalSales  = data.reduce((s,r)=>s+r.sales,0);
  const totalProfit = data.reduce((s,r)=>s+r.profit,0);
  const margin      = totalSales ? (totalProfit/totalSales*100) : 0;
  const avgDay      = totalSales / [...new Set(data.map(r=>r.date))].length;

  document.getElementById('kpi-row').innerHTML = [
    ['Продажи',    fmt(totalSales),  'руб.'],
    ['Прибыль',    fmt(totalProfit), 'руб.'],
    ['Маржа',      margin.toFixed(1)+'%', ''],
    ['Ср./день',   fmt(avgDay), 'руб.'],
    ['Записей',    data.length, 'шт.'],
  ].map(([l,v,u])=>'<div class="kpi"><div class="kpi-val">'+v+'</div><div class="kpi-sub">'+l+(u?' ('+u+')':'')+'</div></div>').join('');

  // линейный — продажи по дням
  const byDate = groupBy(data,'date','sales');
  const profByDate = groupBy(data,'date','profit');
  const sortedDates = Object.keys(byDate).sort();

  mkChart('ch-line','line',{
    labels: sortedDates,
    datasets:[{label:'Продажи',data:sortedDates.map(d=>byDate[d]),borderColor:PAL[0],backgroundColor:al(PAL[0],0.1),tension:.3,fill:true,pointRadius:2}]
  }, baseOpts('руб.'));

  mkChart('ch-profit','line',{
    labels: sortedDates,
    datasets:[{label:'Прибыль',data:sortedDates.map(d=>profByDate[d]||0),borderColor:PAL[1],backgroundColor:al(PAL[1],0.1),tension:.3,fill:true,pointRadius:2}]
  }, baseOpts('руб.'));

  // столбчатая — по категориям
  const byCat = groupBy(data,'category','sales');
  const catKeys = Object.keys(byCat).sort();
  mkChart('ch-cat-bar','bar',{
    labels: catKeys,
    datasets:[{label:'Продажи',data:catKeys.map(k=>byCat[k]),backgroundColor:catKeys.map((_,i)=>al(PAL[i%PAL.length],0.85)),borderRadius:5}]
  }, baseOpts('руб.'));

  // круговая
  mkChart('ch-pie','doughnut',{
    labels: catKeys,
    datasets:[{data:catKeys.map(k=>byCat[k]),backgroundColor:catKeys.map((_,i)=>PAL[i%PAL.length]),borderWidth:2,borderColor:'#100820'}]
  },{plugins:{legend:{labels:{color:'#aeb5bd'}}}});

  // по регионам
  const byReg = groupBy(data,'region','sales');
  const byRegP = groupBy(data,'region','profit');
  const regKeys = Object.keys(byReg).sort();
  mkChart('ch-region','bar',{
    labels: regKeys,
    datasets:[{label:'Продажи',data:regKeys.map(k=>byReg[k]),backgroundColor:regKeys.map((_,i)=>al(PAL[i%PAL.length],0.85)),borderRadius:5}]
  }, baseOpts('руб.'));
  mkChart('ch-region-profit','bar',{
    labels: regKeys,
    datasets:[{label:'Прибыль',data:regKeys.map(k=>byRegP[k]||0),backgroundColor:regKeys.map((_,i)=>al(PAL[(i+2)%PAL.length],0.85)),borderRadius:5}]
  }, baseOpts('руб.'));

  // таблица топ-10 дней по продажам
  const top = [...data].sort((a,b)=>b.sales-a.sales).slice(0,10);
  let h='<table><thead><tr><th>Дата</th><th>Категория</th><th>Регион</th><th>Продажи</th><th>Прибыль</th></tr></thead><tbody>';
  top.forEach(r=>{
    h+='<tr><td>'+r.date+'</td><td>'+r.category+'</td><td>'+r.region+'</td><td>'+r.sales.toLocaleString()+'</td><td>'+r.profit.toLocaleString()+'</td></tr>';
  });
  document.getElementById('tbl-wrap').innerHTML = h+'</tbody></table>';
}

document.getElementById('btn-apply').addEventListener('click', render);
document.getElementById('btn-reset').addEventListener('click', ()=>{
  document.getElementById('f-from').value = dates[0];
  document.getElementById('f-to').value   = dates[dates.length-1];
  document.getElementById('f-region').value = '';
  document.getElementById('f-cat').value    = '';
  render();
});

render();
</script>
</body>
</html>""")

with open(OUT_PATH, "w", encoding="utf-8") as f:
    f.write("".join(out))

print("Done. Rows:", len(rows))
print("Dashboard:", OUT_PATH)
