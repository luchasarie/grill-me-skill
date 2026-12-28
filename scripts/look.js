/* render.py --look runs this in the page: what a person would trip over on the step that is shown */
window.LOOK=()=>{const out=[],q=t=>{t=String(t).replace(/\s+/g," ").trim();return`"${t.length>48?t.slice(0,47)+"…":t}"`},some=(l,n=3)=>[...new Set(l)].slice(0,n).join(", ")+(new Set(l).size>n?` and ${new Set(l).size-n} more`:"");
 const H=innerHeight,doc=document.documentElement,bar=document.querySelector("#bar"),floor=bar&&!bar.hidden?bar.getBoundingClientRect().top:H,inMain=e=>e.closest("#main"),name=e=>q((e.querySelector(".f,.c,label,h2")||e).textContent);
 const owner=e=>{const o=e.closest(".it,.card,.sc,.near button,.facts>div,.dec");return o?name(o):"the picture"};
 const over=doc.scrollHeight-H;
 if(over>1&&step!=="_end"){const low=[...document.querySelectorAll("#main .it,#main .card,#main .sc,#main .facts>div")].filter(e=>e.getBoundingClientRect().bottom>floor+2);out.push(`scrolls, ${over}px too tall${low.length?`; below the fold: ${some(low.map(name))}`:""}`)}
 if(doc.scrollWidth>innerWidth+1)out.push(`is ${doc.scrollWidth-innerWidth}px too wide`);
 /* every piece of visible text, and the part of it that is really on show */
 const T=[],cut=[],w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
 for(let n;n=w.nextNode();){const p=n.parentElement;if(!n.data.trim()||p.closest("script,style,textarea,pre,.vh,[hidden],nav small,nav span:has(+small),.f2 .t,.f3 .t,.f2 .bn,.f3 .bn,.f2.cht,.f3.cht")||!p.checkVisibility({opacityProperty:true,visibilityProperty:true}))continue;
  const r=document.createRange();r.selectNodeContents(n);const R=[...r.getClientRects()].filter(b=>b.width>1&&b.height>1);if(!R.length)continue;
  let lost=false;for(let a=p;a&&a!==document.body;a=a.parentElement){const c=getComputedStyle(a);if(c.overflowX==="visible"&&c.overflowY==="visible"||c.display==="inline")continue;const b=a.getBoundingClientRect(),m=R.some(x=>c.overflowX!=="visible"&&(x.right>b.right+2||x.left<b.left-2)||c.overflowY!=="visible"&&(x.bottom-x.height*.2>b.bottom+1||x.top+x.height*.2<b.top-1));if(m){lost=true;break}}
  if(lost)cut.push(q(n.data));T.push({n,p,R:R.map(b=>({l:b.left+1,r:b.right-1,t:b.top+b.height*.24,b:b.bottom-b.height*.24}))})}
 const clip=[...document.querySelectorAll("#main .bx,#main .fg svg")].filter(e=>{if(step==="_end"||!e.closest(".p"))return false;const b=e.getBoundingClientRect(),p=(e.closest(".pi")||e.closest(".p")).getBoundingClientRect();return b.width&&(b.left<p.left-.4||b.right>p.right+.4||b.top<p.top-.4||b.bottom>p.bottom+.4)}).map(owner);
 if(clip.length)out.push(`the picture is cut: ${some(clip)}`);
 if(cut.length)out.push(`text is cut: ${some(cut)}`);
 const hit=(a,b)=>Math.min(a.r,b.r)-Math.max(a.l,b.l)>2&&Math.min(a.b,b.b)-Math.max(a.t,b.t)>2,lap=[];
 T.forEach((a,i)=>{for(let j=i+1;j<T.length;j++){const b=T[j];if(!inMain(a.p)!==!inMain(b.p))continue;if(a.R.some(x=>b.R.some(y=>hit(x,y))))lap.push(`${q(a.n.data)} and ${q(b.n.data)}`)}});
 const B=[...document.querySelectorAll("#main .bub,#main .bx")].map(e=>{const b=e.getBoundingClientRect();return{e,l:b.left,r:b.right,t:b.top,b:b.bottom}});
 B.forEach((a,i)=>B.slice(i+1).forEach(b=>{if(hit(a,b))lap.push(`${q(a.e.textContent.trim()||"an icon")} and ${q(b.e.textContent.trim()||"an icon")}`)}));
 if(lap.length)out.push(`overlaps: ${some(lap,2)}`);
 /* a picture that had to drop its words */
 const mute=step==="_end"?[]:[...document.querySelectorAll("#main .f2,#main .f3")].filter(e=>e.textContent.trim()).map(e=>owner(e));
 if(mute.length)out.push(`the picture is too full to show its words: ${some(mute)}`);
 /* pictures with nothing in them */
 const empty=[];
 document.querySelectorAll("#main .p").forEach(e=>{const b=e.getBoundingClientRect();let bad=b.width<8||b.height<8;
  if(e.matches(".p-img"))bad=bad||!e.querySelector("img").naturalWidth;
  else if(e.matches(".p-html"))bad=bad||!e.querySelector("iframe");
  else if(e.matches(".raw")){const v=e.querySelector("svg");let g=null;try{g=v&&v.getBBox()}catch(x){}const V=v?.viewBox.baseVal;bad=bad||!g||g.width+g.height<1||V&&V.width>0&&(g.x>V.x+V.width||g.y>V.y+V.height||g.x+g.width<V.x||g.y+g.height<V.y)}
  else bad=bad||!e.textContent.trim()&&!e.querySelector("svg,i");
  if(bad)empty.push(owner(e))});
 if(empty.length)out.push(`empty picture: ${some(empty)}`);
 return out};
/* show one step: the question first, or the options; `_end` with every suggestion taken */
window.SHOW=async(id,options)=>{const errs=[];try{s=blank();epoch++;if(options)O.forEach(i=>s.done[i]=1);if(id==="_end")O.forEach(i=>{const v=rec(i).v;if(v!=null)pick(i,v)});go(id,false);await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode().catch(()=>0)));dense();fit();await framesIn();document.getAnimations().forEach(a=>a.finish());document.activeElement?.blur()}catch(e){errs.push(`script error: ${e.message}`)}
 try{errs.push(...LOOK())}catch(e){errs.push(`script error while looking: ${e.message}`)}
 if(options&&D[id]&&isLive(id)){const seen=[];try{for(const o of D[id].keys){peek[id]=o;flip();await new Promise(r=>setTimeout(r,120));for(const f of Object.values(LIVE))seen.push(...frameFaults(f,nameOf(id,o)))}delete peek[id];flip();await new Promise(r=>setTimeout(r,60))}catch(e){seen.push(`script error: ${e.message}`)}errs.push(...seen)}
 else for(const f of Object.values(LIVE))errs.push(...frameFaults(f));
 return[...new Set(errs)]};
/* another option of the live mockup on show, for the sheet; "same" when the last picture already had it */
window.PEEK=async(id,o)=>{if(sideBy(id)||shownOf(id)===o)return"same";peek[id]=o;flip();await new Promise(r=>setTimeout(r,200));delete peek[id];return[]};
/* the frames have loaded and told their size */
window.framesIn=async()=>{for(let i=0;i<60&&Object.values(LIVE).some(f=>!f.ready);i++)await new Promise(r=>setTimeout(r,50));await new Promise(r=>setTimeout(r,80))};
window.frameFaults=(f,o)=>{const l=[],n=f.x.name||o||HT[f.x.h].name||"a mockup",W=HT[f.x.h].w||1280;if(!f.ready)l.push(`the frame of "${n}" didn't finish loading`);else if(f.empty)l.push(`empty frame: "${n}"`);f.errs.forEach(e=>l.push(`error inside "${n}": ${e}`));if(f.missing?.length)l.push(`"${n}": the stage has no part ${f.missing.join(", ")}`);if(f.early)l.push(`"${n}" calls decide() before anybody touched it, so the page shows an answer they never gave`);
 if(f.size&&f.size[0]>f.size[2]+2)l.push(`"${n}" is ${f.size[0]}px wide and gets ${f.size[2]}px${f.x.free?"":`. Give it a \`size\`, now it is ${W}`}`);return l};
typeof go==="function"&&typeof s==="object"
