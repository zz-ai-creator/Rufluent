const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['field.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../.local/m10/field'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const orientation of ['vertical','horizontal']) for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:orientation==="horizontal"?360:240,height:480},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(([s,o])=>{window.scheme=s;window.orientationMode=o},[scheme,orientation])
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Field')
      const key=scheme+'-'+scale+'-'+orientation
      const hashes=await capture(page,root+'/'+key+'.png')
      const rows=await page.locator('.fui-Field').evaluateAll(nodes=>nodes.map(el=>{
        function box(n){
          if(!n) return null
          const {x,y,width,height}=n.getBoundingClientRect()
          const {color,fontSize,lineHeight}=getComputedStyle(n)
          return {x,y,width,height,color,fontSize,lineHeight,text:n.textContent}
        }
        return Object.fromEntries(Object.entries({root:el,label:el.querySelector('label'),control:el.querySelector('.fui-Input'),
          message:el.querySelector('.fui-Field__validationMessage'),icon:el.querySelector('svg'),hint:el.querySelector('.fui-Field__hint')})
          .map(([name,node])=>[name,box(node)]))
      }))
      assert.equal(rows.length,5)
      const edits=[]
      for(const label of await page.locator('label').all()){
        await label.click()
        await page.keyboard.type(String.fromCharCode(65+edits.length))
        edits.push(await page.evaluate(()=>({name:document.activeElement.labels[0].textContent,value:document.activeElement.value})))
      }
      report.cases[key]={hashes,rows,edits}
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
