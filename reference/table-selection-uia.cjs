const {chromium}=require("playwright-core"),path=require("node:path"),fs=require("node:fs"),assert=require("node:assert/strict");
const build=file=>require("esbuild").buildSync({entryPoints:[path.join(__dirname,file)],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{"process.env.NODE_ENV":'"production"'}}).outputFiles[0].text;
const dir=path.resolve(__dirname,"../.local/table-uia");
fs.mkdirSync(dir,{recursive:true});
(async()=>{
 const browser=await chromium.launch({channel:"chrome"});
 try {
  const output=[];
  const codes={table:build("table-select.jsx"),grid:build("grid.jsx")};
  for(const [grid,flex,single] of [[false,false,false],[false,true,false],[true,true,false],[true,true,true]])for(const rtl of [false,true]){
   const page=await browser.newPage({viewport:{width:640,height:560}});
   await page.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
   await page.addScriptTag({content:grid?codes.grid:codes.table});
   await page.evaluate(o=>show(o),{id:0,dark:false,flex,rtl,single,mode:"cell"});
   await page.waitForSelector(grid?".fui-DataGridBody":".fui-TableBody");
   const cdp=await page.context().newCDPSession(page);
   const steps=[];
   const actions=grid?(single?[0,1,1,2]:[1,0,2,0,0]):[1,0,2,0,0,4,5,5,6];
   for(const target of [null,...actions]){
    if(target!==null){
     const el=page.locator('input[type=checkbox],input[type=radio]').nth(target);
     await el.evaluate(e=>e.click());
     await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
    }
    const {nodes}=await cdp.send("Accessibility.getFullAXTree");
    const byId=new Map(nodes.map(n=>[n.nodeId,n]));
    function descendants(n,roles){
     return n.childIds.flatMap(id=>{const child=byId.get(id);
      return !child.ignored&&roles.includes(child.role.value)?[child]:descendants(child,roles);
     });
    }
    const tables=nodes.filter(n=>!n.ignored&&["grid","table"].includes(n.role.value)).map(t=>({
     name:t.name.value,rows:descendants(t,["row"]).map(row=>{
      const first=descendants(row,["cell","gridcell","columnheader"])[0];
      const control=descendants(first,["radio","checkbox"])[0];
      const prop=(n,k)=>n.properties.find(p=>p.name===k)?.value.value;
      return {name:row.name.value,selected:prop(row,"selected"),cell:first.name.value,cellSelected:prop(first,"selected"),
       control:control&&[control.role.value,control.name.value,prop(control,"checked")]};
     })
    }));
    assert.equal(tables.length,grid?1:6);
    assert.ok(tables.every(table=>table.rows.length===4));
    steps.push({target,tables});
   }
   output.push({grid,flex,rtl,single,steps});
   await page.close();
  }
  fs.writeFileSync(path.join(dir,"selection.json"),JSON.stringify(output));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
