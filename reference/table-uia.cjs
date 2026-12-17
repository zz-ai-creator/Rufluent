const {chromium}=require("playwright-core"),path=require("node:path"),fs=require("node:fs"),assert=require("node:assert/strict");
const build=file=>require("esbuild").buildSync({entryPoints:[path.join(__dirname,file)],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{"process.env.NODE_ENV":'"production"'}}).outputFiles[0].text;
const dir=path.resolve(__dirname,"../.local/table-uia");
fs.mkdirSync(dir,{recursive:true});
(async()=>{
 const browser=await chromium.launch({channel:"chrome"});
 try {
  const output=[];
  const codes={table:build("table.jsx"),grid:build("grid.jsx")};
  for(const [grid,flex] of [[false,false],[false,true],[true,true]])for(const rtl of [false,true]){
   const page=await browser.newPage({viewport:{width:640,height:520}});
   await page.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
   await page.addScriptTag({content:grid?codes.grid:codes.table});
   await page.evaluate(o=>show(o),{id:0,dark:false,flex,rtl,plain:true,mode:"cell"});
   await page.waitForSelector(grid?".fui-DataGridBody":".fui-TableBody");
   const cdp=await page.context().newCDPSession(page);
   const steps=[];
   for(const index of [-1,0,0,1,2]){
    if(index>=0)await page.locator(grid?".fui-DataGridHeaderCell":".fui-TableHeaderCell").nth(index).click();
    const {nodes}=await cdp.send("Accessibility.getFullAXTree");
    const ax=nodes.filter(n=>!n.ignored&&["table","grid","gridcell","row","columnheader","button","cell"].includes(n.role.value)).map(n=>[n.role.value,n.name?.value]);
    const sort=await page.locator(grid?".fui-DataGridHeaderCell":".fui-TableHeaderCell").evaluateAll(els=>els.map(e=>e.getAttribute("aria-sort")));
    assert.equal(ax.filter(([role])=>role===(grid?"grid":"table")).length,grid?1:3);
    steps.push({index,ax,sort});
   }
   output.push({grid,flex,rtl,steps});
   await page.close();
  }
  fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(output));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
