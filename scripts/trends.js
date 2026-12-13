// SPDX-License-Identifier: Apache-2.0
(() => {
'use strict';
const byId=id=>document.getElementById(id);
const {catalog,history:seed,minimum}=JSON.parse(byId('data').textContent);
const names=Object.keys(catalog);
const date=byId('date'),period=byId('period'),area=byId('area'),order=byId('order');
const evidence=byId('evidence'),search=byId('search'),results=byId('results');
const format=new Intl.NumberFormat('en');
const iso=n=>new Date(n).toISOString().slice(0,10);
const prior=(stamp,days)=>iso(Date.parse(stamp)-days*86400000);
const raw='https://raw.githubusercontent.com/Davmunrey/anti-slop-index/star-history/history.json';
const dates=source=>Object.keys(source).sort().reverse();
let history=seed,limit=25,shown=[],touched=false;
for(const name of [...new Set(Object.values(catalog).flat().map(x=>x.area))].sort()){
  area.add(new Option(name,name));
}
function node(tag,value,cls){
  const n=document.createElement(tag);
  if(value!==undefined) n.textContent=value;
  if(cls) n.className=cls;
  return n;
}
function compare(repo,stars){
  const changes=[1,7,30].map(days=>{
    const previous=history[prior(date.value,days)]?.[repo];
    return previous===undefined ? null : stars-previous;
  });
  const delta=changes[[1,7,30].indexOf(Number(period.value))];
  const rate=delta===null || stars===delta ? null : delta/(stars-delta);
  return {repo,stars,changes,delta,rate};
}
function match(entry,repo,term){
  const ok=evidence.value==='verified' ? ['evals','benchmark','tests'].includes(entry.evidence) :
    !evidence.value || evidence.value===entry.evidence;
  return ok && (!area.value || entry.area===area.value) &&
    (repo+' '+entry.area+' '+entry.summary).toLowerCase().includes(term);
}
function sorted(rows){
  const key=order.value==='gains'||order.value==='losses' ? 'delta' : order.value;
  return rows.sort((a,b)=>{
    if((a[key]===null)!==(b[key]===null)) return a[key]===null ? 1 : -1;
    return (order.value==='losses' ? a[key]-b[key] : b[key]-a[key]) ||
      (b.stars ?? -1)-(a.stars ?? -1) || a.repo.localeCompare(b.repo,'en');
  });
}
function change(n){
  const value=n===null ? '—' : (n>0?'+':'')+format.format(n);
  return node('span',value,'delta '+(n>0?'positive':n<0?'negative':''));
}
function item({repo,stars,changes,rate,entries}){
  const details=node('details'), summary=node('summary'), name=node('span',undefined,'name');
  const label=entries.map(e=>e.area+' · '+e.evidence+(e.archived?' · archived':'')).join(' / ');
  name.append(node('b',repo),node('small',label));
  if(order.value==='rate') name.append(node('small',rate===null?'No growth rate':(rate*100).toFixed(2)+'% growth'));
  summary.append(name,node('span',format.format(stars)),...changes.map(change));
  const body=node('div',undefined,'details');
  for(const entry of entries) body.append(node('p',entry.summary));
  const list=node('ul');
  for(const stamp of dates(history)){
    if(stamp>date.value) continue;
    const value=history[stamp][repo];
    if(value!==undefined) list.append(node('li',stamp+' · '+format.format(value)));
  }
  const link=node('a','Inspect repository on GitHub');
  link.href='https://github.com/'+repo;
  body.append(list,link);
  details.append(summary,body);
  return details;
}
function draw(){
  const term=search.value.trim().toLowerCase();
  const rows=[];
  for(const repo of names){
    const stars=history[date.value][repo];
    if(stars===undefined || stars<minimum) continue;
    const entries=catalog[repo].filter(entry=>match(entry,repo,term));
    if(entries.length) rows.push({...compare(repo,stars),entries});
  }
  const up=rows.filter(r=>r.delta>0).length,down=rows.filter(r=>r.delta<0).length;
  const flat=rows.filter(r=>r.delta===0).length;
  byId('count').textContent=up+' rising · '+down+' falling · '+flat+' unchanged · '+
    (rows.length-up-down-flat)+' missing a comparison';
  byId('source').textContent=(history===seed?'Built-in history':'GitHub history')+' · '+rows.length+
    ' matching repositories on '+date.value+' · Compared with '+prior(date.value,Number(period.value))+'.';
  shown=sorted(rows);
  const headings=node('div',undefined,'headings');
  headings.append(...['Repository','Stars','1 day','7 days','30 days'].map(text=>node('span',text)));
  results.replaceChildren(headings);
  if(!shown.length) results.append(node('p','No matches. Try a different date, area or search.'));
  else if(!up && !down && !flat){
    results.append(node('p','No matching pair of dates. Choose a different snapshot or period.'));
  }
  results.append(...shown.slice(0,limit).map(item));
  byId('more').hidden=shown.length<=limit;
  byId('export').hidden=!shown.length;
}
function show(data){
  const keep=touched ? date.value : '';
  history=data;
  const days=dates(history);
  date.replaceChildren(...days.map(stamp=>new Option(stamp,stamp)));
  if(keep && days.includes(keep)) date.value=keep;
  else if(history===seed){
    // Start the offline archive on its most recent comparable day, with the date visible.
    date.value=days.find(stamp=>names.some(repo=>history[stamp][repo]>=minimum &&
      history[prior(stamp,1)]?.[repo]!==undefined)) || days[0];
  }
  draw();
}
byId('more').onclick=()=>{limit+=50; draw();};
for(const field of [date,period,area,order,evidence,search]){
  field.addEventListener('input',()=>{touched=true;limit=25;draw();});
}
byId('export').onclick=()=>{
  const data={date:date.value,days:Number(period.value),repos:shown.map(({repo,stars,changes,rate})=>
    ({repo,stars,d1:changes[0],d7:changes[1],d30:changes[2],rate}))};
  const link=node('a');
  link.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  link.download='anti-slop-stars-'+date.value+'.json';
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),30000);
};
function validated(data){
  if(!data || typeof data!=='object' || Array.isArray(data)) return null;
  const days=dates(data);
  if(!days.length || days.length>60 || days[0]<dates(seed)[0] || days[0]>iso(Date.now()+86400000)) return null;
  const cleaned={};
  let matched=false;
  for(const stamp of days){
    if(!/^\d{4}-\d\d-\d\d$/.test(stamp) || iso(Date.parse(stamp))!==stamp) return null;
    const values=data[stamp];
    if(!values || typeof values!=='object' || Array.isArray(values) || !Object.keys(values).length) return null;
    const set={};
    for(const repo of names){
      if(!Object.hasOwn(values,repo)) continue;
      const n=values[repo];
      if(!Number.isInteger(n) || n<0 || n>2147483647) return null;
      set[repo]=n;
      matched=true;
    }
    cleaned[stamp]=set;
  }
  // A sparse day can contain only repositories outside the current directory.
  return matched ? cleaned : null;
}
async function load(){
  const abort=new AbortController();
  const timer=setTimeout(()=>abort.abort(),8000);
  try{
    const response=await fetch(raw,{credentials:'omit',referrerPolicy:'no-referrer',redirect:'error',signal:abort.signal});
    if(!response.ok) return;
    const body=await response.text();
    if(body.length>4194304) return;
    const data=validated(JSON.parse(body));
    if(data) show(data);
  }catch{
    // An offline copy always retains the last reviewed, dated snapshots.
    byId('source').textContent+=' Live data unavailable.';
  }finally{clearTimeout(timer);}
}
document.querySelector('.filters').hidden=false;
show(seed);
if(location.protocol==='https:') load();
})();
