/* Shared WebKitGTK/WebView2 detail query. Item keys are validated before use.
 * Export 30 UTC days of daily aggregates and at most four prices per sparse
 * day. Entire transactions and seller information stay out of history IPC. */
#define SALE_HISTORY_SCRIPT \
"const saleHistory=(d)=>{" \
"const published=Date.parse(d.generated_at);" \
"if(!Array.isArray(d.history)||!Number.isFinite(published)||published<=0)return null;" \
"const end=new Date(published).toISOString().slice(0,10);" \
"const start=new Date(published-29*86400000).toISOString().slice(0,10);" \
"const recent=[],sparse=new Map();" \
"for(const h of d.history){" \
"if(typeof h?.date!=='string'||!/^\\d{4}-\\d{2}-\\d{2}$/.test(h.date))return null;" \
"if(h.date<start||h.date>end)continue;if(recent.length>=30)return null;" \
"const day={date:h.date,median:typeof h.median==='number'?h.median:null,sold:Number.isInteger(h.sold)?h.sold:null};" \
"if(day.sold>1&&day.sold<=4){day.prices=[];sparse.set(day.date,day);}recent.push(day);}" \
"if(sparse.size&&Array.isArray(d.sales))for(const s of d.sales){" \
"if(typeof s?.time!=='string'||s.time.length>30)continue;const day=sparse.get(s.time.slice(0,10));" \
"if(!day||!Number.isSafeInteger(s.price)||s.price<1)continue;" \
"const at=Date.parse(s.time);if(!Number.isFinite(at)||at>published+300000" \
"||new Date(at).toISOString().slice(0,10)!==day.date)continue;" \
"if(day.prices.length===day.sold){delete day.prices;sparse.delete(day.date);}else day.prices.push(s.price);}" \
"return recent;};"

/* The item page can show an integer for a fractional per-item bundle
 * price. Only accept an independently printed amount from that row. */
#define LISTING_PRICE_SCRIPT \
"const listingPrice=(value,shown,qty,basis)=>{" \
"const decimal=shown.match(/^(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)\\.([0-9]{1,4})$/);" \
"if(decimal&&basis==='item'&&Number.isSafeInteger(qty)&&qty>1){" \
"const amount=Number(shown.replace(/,/g,''));" \
"if(value==null||(Number.isFinite(value)&&value>0&&Math.abs(value-amount)<=0.5/10**decimal[1].length+1e-10))return amount;" \
"return null;}" \
"const displayed=/^(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)$/.test(shown)?Number(shown.replace(/,/g,'')):null;" \
"if(value==null)return displayed;" \
"if(Number.isSafeInteger(value))return value;" \
"if(basis!=='item'||!Number.isSafeInteger(qty)||qty<2||!Number.isFinite(value)||value<=0||Number.isInteger(value))return null;" \
"return displayed>0&&Math.abs(displayed-value)<=0.5?displayed:null;" \
"};"

/* The tab badge can exceed the offer count after the live rows merge.
 * Use the site's own remaining count. Require two growing, agreeing
 * prefixes before accepting a lower final count. Never guess the gap. */
#define LISTING_COUNT_SCRIPT \
"const offerCount=(job,total,n,partial,remaining,recognized)=>{" \
"const previous=job.count;" \
"if(!partial){" \
"if(n===total)return n;" \
"return recognized&&previous&&previous.confirmed&&previous.total===total&&" \
"previous.expected===n&&n>previous.rows?n:null;}" \
"if(!recognized||!Number.isSafeInteger(remaining)||remaining<1||n<1||n+remaining>total){" \
"job.count=null;return total;}" \
"const expected=n+remaining;" \
"const agrees=previous&&previous.total===total&&previous.expected===expected;" \
"job.count={total,expected,rows:n,confirmed:!!agrees&&(n>previous.rows||(n===previous.rows&&previous.confirmed))};" \
"return expected;};"

#include "shop_script.h"

#define LISTING_SCRIPT_HEAD "(()=>{const id='"
/* The selected page loads its own ID-checked item model. Use its
 * default table verbatim, including the order of local Show more pages.
 * Never open a shop, follow row links, report a listing or submit a form.
 * Once the item model resolves, advance on the native 200 ms polls.
 * Hidden-page JS timers can stall for seconds between preview and final.
 * Combine local page expansions to limit redraws in busy web views.
 * New verified rows get a 15-second stall budget after initial discovery.
 * The native 60-second deadline applies to the entire lookup. */
#define LISTING_SCRIPT_TAIL "';" \
SALE_HISTORY_SCRIPT \
LISTING_COUNT_SCRIPT \
"if(location.origin!=='https://meso.watch'&&location.href!=='about:blank')return null;" \
"const market=window.MarketData;" \
"if(!market?.doc||typeof market.loadItem!=='function')return null;" \
"if(!window.__lupinListings){" \
"const job=window.__lupinListings={result:null,sent:0};" \
"(async()=>{" \
"const doc=market.doc;" \
"if(doc.market!=='Classic World'||doc.preview!==false||doc.kind!=='list'||doc.version!==2)throw Error();" \
"const matches=Array.isArray(doc.items)?doc.items.filter(x=>x.id===id):[];" \
"if(matches.length!==1)throw Error();" \
"const c=matches[0];" \
"const d=await market.loadItem(id);" \
"if(d?.version!==2||d.kind!=='item'||d.market!==doc.market||d.id!==id||!Array.isArray(d.listings))throw Error();" \
"const data={version:d.version,kind:d.kind,market:d.market,id:d.id,generated_at:d.generated_at," \
"catalog:{id:c.id,catalogId:c.catalogId,name:c.name,unitBasis:c.unitBasis},history:saleHistory(d)};" \
"const readCount=s=>Number(s.replace(/,/g,'').trim());" \
"const text=(row,selector)=>row.querySelector(selector)?.textContent?.trim()||'';" \
"const number=(s,re)=>{const match=s.match(re);return match?readCount(match[1]):null};" \
"let displayClock;" \
"const displayedTime=label=>{" \
"if(displayClock===undefined)displayClock=Date.now();" \
"const age=label.toLowerCase();" \
"if(/\\bnow\\b/.test(age))return new Date(displayClock).toISOString();" \
"const duration=age.match(/(\\d+)\\s*(min|m|h)\\b/);" \
"if(!duration)throw Error();" \
"return new Date(displayClock-Number(duration[1])*(duration[2]==='h'?3600000:60000)).toISOString();" \
"};" \
LISTING_PRICE_SCRIPT \
"let issue='incomplete';" \
"const selectRow=row=>{" \
"const flag=row.querySelector('[data-lr-flag]')?.dataset.lrFlag;" \
"const fields=flag?JSON.parse(flag):null;" \
"if(fields&&(fields.item_id!==id||fields.item_name!==c.name))throw Error();" \
"const seller=text(row,'.sp3-seller-name');" \
"const chip=row.querySelector('.buy-where');" \
"const location=chip?.title||chip?.textContent?.trim()||'';" \
"const room=number(chip?.textContent||'',/^FM\\s*(\\d+)$/i);" \
"const channel=number(text(row,'.ch-chip'),/^CH\\s*(\\d+)/i);" \
"const sub=text(row,'.sp3-price-sub');" \
"const stock=number(sub,/([\\d,]+) in stock/i);" \
"const copies=number(text(row,'.stack-x'),/^([\\d,]+)x/i)||1;" \
"const qty=fields?.qty?? (number(sub,/in ([0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)s/i)||1);" \
"if(!Number.isSafeInteger(qty)||qty<1)throw Error();" \
"const shown=text(row,'.sp3-price-top .meso');" \
"const price=listingPrice(fields?.price,shown,qty,c.unitBasis);" \
"if(!Number.isFinite(price)||price<=0||price>2147483647){issue='price';throw Error()}" \
"const approximate=!fields?.seen;" \
"const lastSeen=approximate?displayedTime(text(row,'.sp3-meta-age')):fields.seen;" \
"if(!seller||!Number.isFinite(Date.parse(lastSeen)))throw Error();" \
"const gone=row.classList.contains('gone');" \
"return {seller,channel,channelRoom:room,location,price,qty,stock,lastSeen,up:!gone,copies,approximate," \
"printedEach:Number.isInteger(price)?undefined:shown," \
"near:!!row.querySelector('.stack-x-near')," \
"picked:!!row.querySelector('.ch-picked'),manual:!!row.querySelector('.own-only-mark,.self-chip')," \
"status:gone?'gone':row.querySelector('.sold-chip')?'likely':row.querySelector('.gone-chip')?'reported':''};" \
"};" \
"const readPage=()=>{" \
"const body=document.querySelector('#detail-body');" \
"const tab=body?.querySelector('button[type=\"button\"][data-detail-view=\"buying\"]');" \
"if(!tab)return null;" \
"if(tab.getAttribute('aria-selected')!=='true'){tab.click();return null}" \
"const label=text(tab,'.sp3-tab-cnt');" \
"const total=readCount(label);" \
"if(!label||!Number.isInteger(total)||total<0)return null;" \
"if(total>8192)throw Error();" \
"const table=body.querySelector('table.sp3-wtb');" \
"if(!table||!table.querySelector('.sp3-sorted[data-sp3-sort=\"new\"]')||table.querySelector('.sp3-sk-tr,.loading-note'))return null;" \
"if(!total&&!table.querySelector('.sp3-empty-row'))return null;" \
"const more=body.querySelector('button[type=\"button\"][data-sp3-more]');" \
"const all=[...table.querySelectorAll('tbody tr')];" \
"const rows=all.filter(row=>row.querySelector('.sp3-col-shop'));" \
"const extra=all.length===rows.length+1?all.find(row=>!row.querySelector('.sp3-col-shop')):null;" \
"const recognized=all.length===rows.length||(extra&&extra.matches('tr.sp3-rec-row')&&" \
"!!extra.querySelector('.sp3-rec-inner .list-shop-btn')&&" \
"!extra.matches('[data-sv]')&&!extra.querySelector('[data-lr-flag],.sp3-seller-name,.sp3-price-top,.buy-where'));" \
"const left=more?number(more.textContent||'',/[(]([0-9]+|[0-9]{1,3}(?:,[0-9]{3})+) remaining[)]/i):null;" \
"const expected=offerCount(job,total,rows.length,!!more,left,recognized);" \
"return {total,more,rows,expected};};" \
"const getTable=(first=false)=>{" \
"let page=readPage();" \
"if(!page||(first&&!page.more))return null;" \
"if(!first){" \
"const started=performance.now();" \
"let steps=Math.max(Math.ceil(page.total/480),Math.min(4,Math.ceil(page.total/100)));" \
"while(page.more&&steps-->0){" \
"const previous=page.rows.length;" \
"page.more.click();" \
"page=readPage();" \
"if(!page||page.rows.length<=previous)throw Error();" \
"lastProgress=performance.now();" \
"if(lastProgress-started>=2000)break;" \
"}}" \
"const {rows,more,expected}=page;" \
"const partial=!!more;" \
"if(partial&&(!window.__lupinProgressive||rows.length<=job.sent||rows.length>=expected))return null;" \
"if(expected===null){" \
"if(!rows.length||!job.sent)return null;" \
"if(!job.mismatch)job.mismatch=performance.now();" \
"if(performance.now()-job.mismatch<750)return null;" \
"throw Error();}" \
"issue='row';" \
"const batch={listingMode:'where-to-buy-v1',listingCount:rows.length,listings:rows.map(selectRow)};" \
"if(!partial)return batch;" \
"job.sent=rows.length;" \
"return {preview:{...data,history:undefined,...batch,expectedCount:expected}};" \
"};" \
"const start=performance.now();" \
"let lastProgress=start,retryAt=0;" \
"const fail=()=>job.result={...data,listingError:'table',listingReason:issue};" \
"job.read=()=>{" \
"const now=performance.now();" \
"if(now-lastProgress>=(job.sent?15000:10000))return fail();" \
"if(now<retryAt)return null;" \
"const loaded=performance.getEntriesByType('resource').some(r=>r.name.includes('/live-item/')&&decodeURIComponent(r.name).includes('/'+id+'.json')&&now-r.responseEnd>=180);" \
"if(!loaded&&location.href!=='about:blank'&&now-start<3500)return null;" \
"if(window.__lupinProgressive&&!job.sent&&!retryAt){" \
"let lead;" \
"try{lead=getTable(true)}catch(_){issue='incomplete'}" \
"if(lead)return lead;}" \
"try{" \
"issue='incomplete';" \
"const table=getTable();" \
"if(table?.preview)return table;if(table)return job.result={...data,...table};" \
"if(retryAt)return fail();" \
"}catch(error){" \
"if(issue!=='price'||retryAt)return fail();" \
"retryAt=performance.now()+240;}" \
"return null;};" \
"})().catch(()=>job.result={listingError:'unavailable'});" \
"}" \
"const current=window.__lupinListings;" \
"if(current.result)return current.result;" \
"if(current.read){const result=current.read();if(result)return result;}if(window.__lupinProgressive&&!current.sent&&location.href!=='about:blank'){" \
"const stage=current.read?'table':'item';" \
"if(current.stage!==stage){current.stage=stage;return {stage}}}" \
"return null;" \
"})()"

#define LISTING_SELF_TEST "<!doctype html><meta charset=utf-8>" \
"<div id=\"detail-body\">" \
"<button type=\"button\" data-detail-view=\"buying\" aria-selected=\"true\"><span class=\"sp3-tab-cnt\">3</span></button>" \
"<table class=\"sp3-wtb\"><thead><tr><th class=\"sp3-sorted\" data-sp3-sort=\"new\"></th></tr></thead><tbody>" \
"<tr class=\"sp3-rec-row\"><td>List my item</td></tr>" \
"</tbody></table>" \
"<button type=\"button\" data-sp3-more onclick=\"if(this.dataset.more){add(2,6,16000,'Third seller');this.remove()}else{add(3,7,15000,'Test seller');this.dataset.more='1'}\">Show more</button>" \
"</div>" \
"<script>" \
"const id='basil:01082000',at=new Date().toISOString(),day=at.slice(0,10);" \
"window.MarketData={doc:{version:2,kind:'list',market:'Classic World',preview:false,items:[{id,catalogId:id,name:'Work Gloves',unitBasis:'item'}]}," \
"loadItem:async()=>({version:2,kind:'item',market:'Classic World',id,generated_at:at,listings:[]," \
"history:[{date:day,median:4000.5,sold:2,private:'omitted'}],sales:[{price:3000,time:at,qty:2,private:'omitted'},{price:5001,time:at,qty:1,private:'omitted'}]})};" \
"function add(ch,room,price,name,qty=1){" \
"const td=document.querySelector('tbody').insertRow().insertCell();" \
"td.className='sp3-col-shop';" \
"td.innerHTML='<span class=\"sp3-seller-name\">'+name+'</span><span class=\"ch-chip\">CH '+ch+'</span><span class=\"buy-where\">FM'+room+'</span>';" \
"td.dataset.lrFlag=JSON.stringify({item_id:id,item_name:'Work Gloves',seller:name,price,qty,seen:at,private:'omitted'});" \
"}" \
"add(5,4,11999.5,'Live seller',2);" \
"const test=document.querySelector('.sp3-col-shop');" \
"const relative=JSON.parse(test.dataset.lrFlag);delete relative.seen;test.dataset.lrFlag=JSON.stringify(relative);" \
"test.insertAdjacentHTML('beforeend','<span class=sp3-meta-age>seen 2m ago</span>');" \
"test.insertAdjacentHTML('beforeend','<span class=\"sp3-price-top\"><span class=\"meso\">12,000</span></span>');" \
"test.querySelector('.ch-chip').classList.add('ch-picked');" \
"test.insertAdjacentHTML('beforeend','<span class=\"stack-x stack-x-near\">3x</span><span class=\"gone-chip\">may be gone</span>');" \
"</script>"


static int valid_listing_item(const char *item) {
    const char *digits;
    if (!strncmp(item,"basil:",6)) digits=item+6;
    else if (!strncmp(item,"cash:",5)) digits=item+5;
    else return 0;
    if (strlen(digits)!=8) return 0;
    for (int i=0;i<8;i++) if (digits[i]<'0'||digits[i]>'9') return 0;
    return 1;
}
