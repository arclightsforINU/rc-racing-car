{
// Stage 1 code downloads: design/code/bundles.json (from scripts/code_bundle.py) holds the text files;
// the WAV files are served beside it. Each zip is built here (stored, no compression) and offered through
// the artifact's downloads capability; without it the files can still be opened and copied.
const CRC=new Uint32Array(256).map((_,n)=>{for(let k=0;k<8;k++)n=n&1?0xEDB88320^n>>>1:n>>>1;return n});
const crc32=b=>{let c=-1;for(const x of b)c=CRC[(c^x)&255]^c>>>8;return(c^-1)>>>0};
const put=(v,f)=>{for(const[o,x,w]of f)w===4?v.setUint32(o,x,true):v.setUint16(o,x,true);return v.buffer};
const zipBlob=(files,date)=>{
 const enc=new TextEncoder(),head=[],dir=[];let off=0;
 for(const f of files){
  const nm=enc.encode(f.p),n=f.d.length,c=crc32(f.d);
  head.push(put(new DataView(new ArrayBuffer(30)),[[0,0x04034b50,4],[4,20,2],[6,0x800,2],[12,date,2],[14,c,4],[18,n,4],[22,n,4],[26,nm.length,2]]),nm,f.d);
  dir.push(put(new DataView(new ArrayBuffer(46)),[[0,0x02014b50,4],[4,0x314,2],[6,20,2],[8,0x800,2],[14,date,2],[16,c,4],[20,n,4],[24,n,4],[28,nm.length,2],[38,(0o100000|f.m)<<16>>>0,4],[42,off,4]]),nm);
  off+=30+nm.length+n;
 }
 const size=dir.reduce((s,p)=>s+p.byteLength,0);
 return new Blob([...head,...dir,put(new DataView(new ArrayBuffer(22)),[[0,0x06054b50,4],[8,files.length,2],[10,files.length,2],[12,size,4],[16,off,4]])],{type:'application/zip'});
};
let codeData;
const loadCode=()=>codeData??=fetch('code/bundles.json').then(r=>{if(!r.ok)throw new Error(r.status);return r.json()}).catch(e=>{codeData=null;throw e});
const buildZip=async id=>{
 const all=await loadCode(),b=all.bundles[id],enc=new TextEncoder();
 const media=await Promise.all(b.media.map(async f=>{const r=await fetch(f.u);if(!r.ok)throw new Error(r.status);return{p:f.p,m:f.m,d:new Uint8Array(await r.arrayBuffer())}}));
 const files=[...b.files.map(f=>({p:f.p,m:f.m,d:enc.encode(f.t)})),...media].sort((x,y)=>x.p<y.p?-1:1);
 return{name:b.zip,blob:zipBlob(files,all.dosDate)};
};
const SAY={declined:'저장을 취소했습니다.',rate_limited:'저장 창이 이미 열려 있습니다. 잠시 뒤 다시 누르세요.',host_unavailable:'이 앱에서는 파일을 저장할 수 없습니다. 컴퓨터 브라우저에서 이 페이지를 여세요.',unavailable:'이 화면에서는 내려받기가 안 됩니다. 아래 "파일 열어 보기"에서 복사하세요.',fetch:'파일을 불러오지 못했습니다. 페이지를 새로 고친 뒤 다시 누르세요.'};
const sec=document.getElementById('code'),say=sec.querySelector('.dlsay');
let dl=null;
(async()=>{try{dl=await window.claude?.use?.('downloads')??null}catch{dl=null}
 for(const b of sec.querySelectorAll('[data-zip]'))b.disabled=!dl;
 if(!dl)say.textContent=SAY.unavailable})();
sec.addEventListener('click',async e=>{
 const b=e.target.closest('[data-zip]');if(!b||!dl)return;
 b.disabled=true;say.textContent='압축 파일을 만드는 중...';
 try{
  let z;try{z=await buildZip(b.dataset.zip)}catch{say.textContent=SAY.fetch;return}
  try{await dl.save({filename:z.name,data:z.blob});say.textContent=`${z.name} 저장했습니다.`}
  catch(err){say.textContent=SAY[err?.code]??SAY.unavailable}
 }finally{b.disabled=false}
});
for(const v of sec.querySelectorAll('.codev')){
 const sel=v.querySelector('select'),pre=v.querySelector('pre'),cp=v.querySelector('.cp');
 const show=async()=>{const all=await loadCode(),f=all.bundles[v.dataset.id].files.find(x=>x.p===sel.value);pre.textContent=f.t};
 v.addEventListener('toggle',async()=>{
  if(!v.open||sel.options.length)return;
  try{const all=await loadCode();
   sel.innerHTML='';for(const f of all.bundles[v.dataset.id].files)sel.add(new Option(f.p,f.p));
   await show()}
  catch{pre.textContent='코드를 불러오지 못했습니다. 이 파일 사본에서는 볼 수 없으니 아티팩트 링크에서 여세요.'}
 });
 sel.addEventListener('change',show);
 cp.addEventListener('click',async()=>{try{await navigator.clipboard.writeText(pre.textContent);cp.textContent='복사됨'}catch{cp.textContent='복사 안 됨: 직접 선택해 복사'}setTimeout(()=>cp.textContent='복사',2000)});
}
}
