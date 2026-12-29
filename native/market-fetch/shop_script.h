/* Read only the public shop the user selected. Coordinates use the exact
 * room image under the marker. A failed image never discards the shop. */
/* The foreground item is fixed at launch. The only accepted follow-up is
 * an ASCII seller and a 20-room bitmap, never a URL or arbitrary script. */
#define RESET_SHOP "document.querySelector('.sv-modal button.sv-x[data-sv-close]')?.click();" \
    "delete window.__lupinShop;delete window.__lupinShopRoute;" \
    "delete window.__lupinWaitingPin;delete window.__lupinPinStart;"

#define SHOP_HEAD "(()=>{const seller='"
#define SHOP_TAIL "';" \
"if(location.origin!=='https://meso.watch'&&location.href!=='about:blank')return null;" \
"if(window.__lupinShop)return window.__lupinShop.result;" \
"const doc=window.MarketData?.doc;" \
"if(!doc||doc.kind!=='list'||doc.market!=='Classic World'||doc.version!==2||doc.preview!==false)return null;" \
"if(!window.__lupinShopOpened&&location.href!=='about:blank'){window.__lupinShopOpened=true;return {stage:'shop'};}" \
"const id=window.__lupinItem,clock=performance.now(),test=location.href==='about:blank';" \
"const unavailable=()=>({kind:'unavailable'});" \
"const txt=(el,selector)=>el.querySelector(selector)?.textContent?.trim()||'';" \
"const shopName=el=>{" \
"const names=el.querySelectorAll(el.querySelector('.msh-hero-name')?'.msh-hero-name > span[data-no-ko]':'.sv-tag');" \
"return names.length===1?names[0].textContent.trim():'';};" \
"const matches=el=>shopName(el).toLowerCase()===seller.toLowerCase();" \
"const state=window.__lupinShopRoute||(window.__lupinShopRoute={start:clock,clicked:false});" \
"if(!state.clicked){" \
"if(clock-state.start>12000)return unavailable();" \
"const body=document.querySelector('#detail-body');" \
"const tab=body?.querySelector('button[type=\"button\"][data-detail-view=\"buying\"]');" \
"if(!tab)return null;" \
"if(tab.getAttribute('aria-selected')!=='true'){" \
"if(!state.tab){state.tab=true;tab.click();}" \
"return null;" \
"}" \
"const table=body.querySelector('table.sp3-wtb');" \
"if(!table||table.querySelector('.sp3-sk-tr,.loading-note'))return null;" \
"const rows=table.querySelectorAll('tbody tr');" \
"if(rows.length>8192)return unavailable();" \
"for(const row of rows){" \
"if(txt(row,'.sp3-seller-name').toLowerCase()!==seller.toLowerCase())continue;" \
"if(!row.matches('tr.sv-row.up[data-sv][role=\"button\"]')||row.matches('.gone')||row.querySelector('.ch-picked,.gone-chip,.sold-chip'))continue;" \
"let fields;" \
"try{fields=JSON.parse(row.querySelector('[data-lr-flag]')?.dataset.lrFlag);}catch{continue;}" \
"if(fields?.item_id!==id||typeof fields.seller!=='string'||fields.seller.toLowerCase()!==seller.toLowerCase())continue;" \
"state.clicked=true;state.opened=clock;" \
"row.click();" \
"return test?null:{stage:'table'};" \
"}" \
"const more=body.querySelector('button[type=\"button\"][data-sp3-more]');" \
"if(more&&state.expanded!==rows.length){state.expanded=rows.length;more.click();}" \
"if(!more&&(test||clock-state.start>4000))return unavailable();" \
"return null;" \
"}" \
"const root=document.querySelector('.sv-modal .sv-card');" \
"if(!root||!matches(root)||root.querySelector('.sv-loading'))return clock-state.opened>5000?unavailable():null;" \
"const title=txt(root,'.sv-ago');" \
"const elapsed=title.match(/^(?:updated\\s+)?(\\d+)\\s*(s(?:ec(?:ond)?s?)?|m(?:in(?:ute)?s?)?|h(?:ours?)?|d(?:ays?)?)(?:\\s+ago)?$/i);" \
"const age=elapsed?Number(elapsed[1])*({h:3600,d:86400,m:60,s:1})[elapsed[2][0].toLowerCase()]:/^(?:updated )?(?:just )?now$/i.test(title)?0:null;" \
"const tag=(cls,re)=>Number(txt(root,cls).match(re)?.[1])||null;" \
"const room=tag('.sv-fm',/^FM\\s*(\\d+)$/i),channel=tag('.sv-ch',/^CH\\s*(\\d+)$/i);" \
"const data={kind:'shop',v:1,market:doc.market,seller:shopName(root),channel,room,age};" \
"if(!Number.isFinite(window.__lupinPinStart))window.__lupinPinStart=clock;" \
"const recent=room&&channel&&age!==null&&age<7200;" \
"if(recent&&clock-window.__lupinPinStart<4000&&(!root.querySelector('.sv-map-wrap .sv-dot')||!root.querySelector('.sv-map-wrap .sv-map')?.src)){if(!window.__lupinWaitingPin&&location.href!=='about:blank'){window.__lupinWaitingPin=true;return {stage:'marker'}}return null;}" \
"const job=window.__lupinShop={result:null};" \
"(async()=>{" \
"if(recent){" \
"const base='https://meso.watch/data/shopmap/maps/',mapId=80002000+room;" \
"const url=root.querySelector('.sv-map-wrap .sv-map')?.src;" \
"const format=url===base+'small/'+mapId+'.webp'?'webp':url===base+mapId+'.jpg'?'jpeg':null;" \
"if(!root.isConnected||!matches(root))return;" \
"if(room!==tag('.sv-fm',/^FM\\s*(\\d+)$/i)||channel!==tag('.sv-ch',/^CH\\s*(\\d+)$/i))return;" \
"const dot=root.querySelector('.sv-map-wrap .sv-dot');" \
"const percent=s=>/^\\d+(?:\\.\\d+)?%$/.test(s)?parseFloat(s)/100:NaN;" \
"if(dot&&room>=1&&room<=20&&format){" \
"const x=percent(dot.style.left),y=percent(dot.style.top);" \
"if([x,y].every(v=>v>=0&&v<=1)){" \
"if(window.__lupinRooms?.[room-1]==='1'){data.map={id:80002000+room,x,y,cached:true};return;}" \
"if(location.href==='about:blank')return;" \
"job.image=true;" \
"const abort=new AbortController(),timer=setTimeout(()=>abort.abort(),2000);" \
"try{" \
"const reply=await fetch(url,{credentials:'omit',redirect:'error',signal:abort.signal,mode:'same-origin'});" \
"if(!reply.ok||!reply.body)return;" \
"const chunks=[],stream=reply.body.getReader();" \
"let size=0;" \
"for(;;){const {value,done}=await stream.read();if(done)break;" \
"if((size+=value.byteLength)>524288){await stream.cancel();return}chunks.push(value)}" \
"const encoded=await new Promise((resolve,reject)=>{const reader=new FileReader();" \
"reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=reject;reader.readAsDataURL(new Blob(chunks))});" \
"data.map={id:mapId,x,y,[format]:encoded};" \
"}finally{clearTimeout(timer)}" \
"}" \
"}" \
"}" \
"})().catch(()=>{}).finally(()=>job.result=data);" \
"return job.image?{stage:'image'}:null;" \
"})()"

#define SHOP_SELF_TEST "<!doctype html><meta charset=utf-8>" \
"<script>window.MarketData={doc:{kind:'list',market:'Classic World',version:2,preview:false}}</script>" \
"<div id=\"detail-body\"><button type=\"button\" data-detail-view=\"buying\" aria-selected=\"true\"></button>" \
"<table class=\"sp3-wtb\"><tbody>" \
"<tr class=\"sv-row up\" role=\"button\" data-sv=\"1\" onclick=\"document.querySelector('template').replaceWith(document.querySelector('template').content.cloneNode(true))\">" \
"<td><span class=\"sp3-seller-name\">Seller1</span>" \
"<button data-lr-flag='{\"item_id\":\"basil:04000014\",\"seller\":\"Seller1\"}'></button></td></tr>" \
"</tbody></table></div>" \
"<template><div class=\"sv-modal\"><div class=\"sv-card\">" \
"<div class=\"sv-title\"><span class=\"sv-ago\">2 minutes ago</span><span class=\"sv-count-items\">2 items seen</span></div>" \
"<div class=\"msh-hero-name\"><span data-no-ko>Seller1</span> Shop</div><span class=\"sv-fm\">FM3</span><span class=\"sv-ch\">CH 8</span>" \
"<div class=\"sv-map-wrap\"><span class=\"sv-dot\" style=\"left:21%;top:47%\"></span><img class=\"sv-map\"></div></div></div></template>" \
"<script>document.querySelector('template').content.querySelector('.sv-map').setAttribute('src','https://meso.watch/data/shopmap/maps/small/80002003.webp')</script>"

static int valid_shop_seller(const char *name) {
    size_t n=strlen(name);
    return n>0 && n<=20 && strspn(name,"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789")==n;
}

static int valid_shop_command(char *command, size_t length) {
    if (length<23 || length>42 || command[length-1]!='\n' ||
        command[length-22]!=' ' || memchr(command,0,length)) return 0;
    command[length-1]=0;
    command[length-22]=0;
    return valid_shop_seller(command) && strspn(command+length-21,"01")==20;
}
