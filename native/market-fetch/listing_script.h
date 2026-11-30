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

#define LISTING_SCRIPT_HEAD "(()=>{const id='"
#define LISTING_SCRIPT_TAIL "';" \
"if(!window.MarketData?.doc)return null;" \
"if(!window.__lupinListings){window.__lupinListings={result:null};" \
"(async()=>{try{" \
"const doc=window.MarketData.doc;" \
"if(doc.market!=='Classic World'||doc.preview!==false||doc.kind!=='list'||doc.version!==2)throw Error();" \
"const matches=Array.isArray(doc.items)?doc.items.filter(x=>x.id===id):[];" \
"if(matches.length!==1)throw Error();const c=matches[0];" \
"const url='/data/markets/Classic%20World/item/'+id.replace(':','_')+'.json';" \
"const r=await fetch(url,{cache:'no-cache',credentials:'omit',redirect:'error'});" \
"if(!r.ok||!r.body)throw Error();" \
"const reader=r.body.getReader(),decoder=new TextDecoder('utf-8',{fatal:true});let body='',size=0;" \
"for(;;){const part=await reader.read();if(part.done)break;size+=part.value.byteLength;" \
"if(size>33554432){await reader.cancel();throw Error();}body+=decoder.decode(part.value,{stream:true});}" \
"body+=decoder.decode();const d=JSON.parse(body);if(!Array.isArray(d.listings))throw Error();" \
SALE_HISTORY_SCRIPT \
"window.__lupinListings.result={version:d.version,kind:d.kind,market:d.market,id:d.id,generated_at:d.generated_at," \
"catalog:{id:c.id,catalogId:c.catalogId,name:c.name,unitBasis:c.unitBasis}," \
"listings:d.listings.slice(0,500),truncated:d.listings.length>500,history:saleHistory(d)};" \
"}catch(_){window.__lupinListings.result={listingError:'unavailable'};}})();}" \
"return window.__lupinListings.result;})()"

#define LISTING_SELF_TEST "<!doctype html><meta charset=utf-8><script>" \
"const identity='basil:01082000',at=new Date().toISOString(),day=at.slice(0,10);" \
"window.MarketData={doc:{version:2,kind:'list',market:'Classic World',preview:false," \
"items:[{id:identity,catalogId:identity,name:'Work Gloves',unitBasis:'item'}]}};" \
"window.fetch=async()=>new Response(JSON.stringify({version:2,kind:'item',market:'Classic World'," \
"id:identity,generated_at:at,listings:[{seller:'Test seller',location:'Free Market &lt;7&gt;'," \
"channel:3,channelRoom:7,price:15000,qty:1,stock:null,lastSeen:at,up:true}]," \
"history:[{date:day,median:4000.5,sold:2,private:'omitted'}]," \
"sales:[{price:3000,time:at,qty:2,private:'omitted'},{price:5001,time:at,qty:1,private:'omitted'}]}));" \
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
