// node render.js <print.html> <out.pdf> [pages.json]
const {chromium}=require('playwright'); const fs=require('fs');
(async()=>{
  const [src,out,pj]=process.argv.slice(2);
  const b=await chromium.launch(); const p=await b.newPage();
  await p.goto('file://'+src,{waitUntil:'load'}); await p.waitForTimeout(500);
  if(pj&&fs.existsSync(pj)){ const pages=JSON.parse(fs.readFileSync(pj,'utf8'));
    await p.evaluate(pg=>document.querySelectorAll('.pg').forEach(e=>{ const n=pg[e.dataset.id]; e.textContent=n?('본문 '+n+'쪽'):''; }),pages); }
  await p.pdf({path:out,format:'A4',printBackground:true,preferCSSPageSize:true,displayHeaderFooter:true,
    headerTemplate:'<div></div>',
    footerTemplate:'<div style="width:100%;font-size:9pt;font-family:Noto Sans CJK KR,sans-serif;color:#444;text-align:center"><span class="pageNumber"></span></div>'});
  await b.close();
})();
