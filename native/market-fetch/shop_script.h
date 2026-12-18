/* Read only the public shop the user selected. Coordinates use the exact
 * room image under the marker. A failed image never discards the shop. */
#define SHOP_HEAD "(()=>{const seller='"
#define SHOP_TAIL "';" \
"if(location.origin!=='https://meso.watch'&&location.href!=='about:blank')return null;" \
"if(window.__lupinShop)return window.__lupinShop.result;" \
"const doc=window.MarketData?.doc;" \
"if(!doc||doc.kind!=='list'||doc.market!=='Classic World'||doc.version!==2||doc.preview!==false)return null;" \
"const root=document.querySelector('.sv-modal.sv-link');" \
"const txt=(el,selector)=>el.querySelector(selector)?.textContent.trim()||'';" \
"if(!root||txt(root,'.sv-tag').toLowerCase()!==seller.toLowerCase()||root.querySelector('.sv-loading'))return null;" \
"const title=txt(root,'.sv-title span');" \
"const elapsed=title.match(/updated\\s+(\\d+)\\s*(s(?:ec(?:ond)?s?)?|m(?:in(?:ute)?s?)?|h(?:ours?)?|d(?:ays?)?)\\b/i);" \
"const age=elapsed?Number(elapsed[1])*({h:3600,d:86400,m:60,s:1})[elapsed[2][0].toLowerCase()]:/updated (?:just )?now/i.test(title)?0:null;" \
"const tag=(cls,re)=>Number(txt(root,cls).match(re)?.[1])||null;" \
"const room=tag('.sv-fm',/^FM\\s*(\\d+)$/i),channel=tag('.sv-ch',/^CH\\s*(\\d+)$/i);" \
"const data={kind:'shop',v:1,market:doc.market,seller:txt(root,'.sv-tag'),channel,room,age};" \
"const job=window.__lupinShop={result:null};" \
"(async()=>{" \
"const sleep=ms=>new Promise(done=>setTimeout(done,ms));" \
"if(room&&channel&&age!==null&&age<7200){" \
"const url='https://meso.watch/data/shopmap/maps/'+(80002000+room)+'.jpg';" \
"for(let i=0;i<32&&(!root.querySelector('.sv-map-wrap .sv-dot')||!root.querySelector('.sv-map-wrap .sv-map')?.src);i++)await sleep(125);" \
"if(!root.isConnected||txt(root,'.sv-tag').toLowerCase()!==seller.toLowerCase())return;" \
"if(room!==tag('.sv-fm',/^FM\\s*(\\d+)$/i)||channel!==tag('.sv-ch',/^CH\\s*(\\d+)$/i))return;" \
"const dot=root.querySelector('.sv-map-wrap .sv-dot');" \
"const percent=s=>/^\\d+(?:\\.\\d+)?%$/.test(s)?parseFloat(s)/100:NaN;" \
"if(dot&&room>=1&&room<=20&&root.querySelector('.sv-map-wrap .sv-map')?.src===url){" \
"const x=percent(dot.style.left),y=percent(dot.style.top);" \
"if([x,y].every(v=>v>=0&&v<=1)){" \
"const abort=new AbortController(),timer=setTimeout(()=>abort.abort(),2000);" \
"try{" \
"const reply=await fetch(url,{credentials:'omit',redirect:'error',signal:abort.signal,mode:'same-origin'});" \
"if(!reply.ok||!reply.body)return;" \
"const chunks=[],stream=reply.body.getReader();" \
"let size=0;" \
"for(;;){const {value,done}=await stream.read();if(done)break;" \
"if((size+=value.byteLength)>524288){await stream.cancel();return}chunks.push(value)}" \
"const jpeg=await new Promise((resolve,reject)=>{const reader=new FileReader();" \
"reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=reject;reader.readAsDataURL(new Blob(chunks))});" \
"data.map={id:80002000+room,x,y,jpeg};" \
"}finally{clearTimeout(timer)}" \
"}" \
"}" \
"}" \
"})().catch(()=>{}).finally(()=>job.result=data);" \
"return null;" \
"})()"

#define SHOP_SELF_TEST "<!doctype html><meta charset=utf-8>" \
"<script>window.MarketData={doc:{kind:'list',market:'Classic World',version:2,preview:false}}</script>" \
"<div class='sv-modal sv-link'><span class='sv-tag'>Seller1</span>" \
"<div class='sv-title'><span>2 items seen &#183; updated 2m ago</span></div>" \
"<span class='sv-fm'>FM3</span><span class='sv-ch'>CH 8</span>" \
"</div>"

static int valid_shop_seller(const char *name) {
    size_t n=strlen(name);
    return n>0 && n<=20 && strspn(name,"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789")==n;
}
