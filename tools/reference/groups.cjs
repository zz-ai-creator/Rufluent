const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['groups.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../.local/m10/groups'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:256,height:360},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-MenuGroupHeader')
      const states={}
      for(const name of ['rest','hover','press','release','disabled','send']){
        if(name==='hover') await page.getByText('Copy').hover()
        if(name==='press') await page.mouse.down()
        if(name==='release') await page.mouse.up()
        if(name==='disabled') await page.getByText('Print').click({force:true})
        if(name==='send') await page.getByText('Send').click()
        await require('./stable.cjs').settle(page)
        const hashes=await capture(page,root+'/'+scheme+'-'+scale+'-'+name+'.png')
        const rows=await page.locator('.fui-MenuGroup,.fui-MenuGroupHeader,.fui-MenuItem,.fui-MenuDivider').evaluateAll(nodes=>nodes.map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          const css=getComputedStyle(el)
          return {text:el.textContent,role:el.role,x,y,width,height,ink:css.color,fill:css.backgroundColor,
            stroke:css.borderBottomColor,weight:css.fontWeight,size:css.fontSize}
        }))
        assert.equal(rows.length,9)
        states[name]={rows,hashes,commands:await page.evaluate(()=>window.commands)}
      }
      report.cases[scheme+'-'+scale]=states
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
