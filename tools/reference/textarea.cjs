const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({
  entryPoints:['textarea.jsx'],bundle:true,write:false,minify:true
}).outputFiles[0].text

async function run() {
  const trace=process.argv.includes('--layers')
  const root=trace?fs.mkdtempSync('../../target/textarea-layers-'):'../../target/textarea-web'
  console.log(root)
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try {
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const key=scheme+'-'+scale
      const page=await browser.newPage({viewport:{width:320,height:672},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(value=>window.scheme=value,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('textarea')
      const observations=[]
      const client=trace?await page.context().newCDPSession(page):null
      let layers=[]
      if(client){
        client.on('LayerTree.layerTreeDidChange',event=>{layers=event.layers||[]})
        await client.send('LayerTree.enable')
      }
      async function snapshot(){
        const result=[]
        for(const layer of layers.filter(layer=>layer.drawsContent)){
          const {layerId,width,height,backendNodeId}=layer
          const reasons=await client.send('LayerTree.compositingReasons',{layerId}).catch(()=>null)
          result.push({layerId,width,height,backendNodeId,reasons})
        }
        return result
      }
      async function record(action){
        const hashes=await capture(page,root+'/'+key+'-'+action+'.png')
        if(client){
          const initial=await snapshot()
          await page.waitForTimeout(1500)
          const late=await capture(page,root+'/'+key+'-'+action+'-late.png')
          const details={initial,settled:await snapshot(),hashes,late}
          fs.writeFileSync(root+'/'+key+'-'+action+'.json',JSON.stringify(details,null,2))
        }
        const rows=await page.locator('textarea').evaluateAll(nodes=>nodes.map(el=>{
          const box=node=>{
            const {x,y,width,height}=node.getBoundingClientRect()
            return {x,y,width,height}
          }
          const css=getComputedStyle(el)
          return {label:el.getAttribute('aria-label'),value:el.value,placeholder:el.placeholder,
            focus:document.activeElement===el,readOnly:el.readOnly,disabled:el.disabled,
            required:el.required,invalid:el.getAttribute('aria-invalid')==='true',
            box:box(el.parentElement),editor:box(el),fontSize:css.fontSize,
            lineHeight:css.lineHeight,resize:css.resize,padding:css.padding}
        }))
        assert.equal(rows.length,10)
        observations.push({action,hashes,rows,edits:await page.evaluate(()=>window.edits.slice())})
      }
      await record('rest')
      await page.keyboard.press('Tab')
      await record('focus')
      await page.keyboard.type('A')
      await page.keyboard.press('Enter')
      await page.keyboard.type('B')
      await record('multiline')
      assert.equal(observations.at(-1).rows[0].value,'A\nB')
      for(let i=0;i<3;i++) await page.keyboard.press('Tab')
      await page.keyboard.press('x')
      await record('readonly')
      assert.equal(observations.at(-1).rows[3].value,'Fixed')
      await page.keyboard.press('Tab')
      assert.equal(await page.evaluate(()=>document.activeElement.getAttribute('aria-label')),'Invalid')
      for(let i=0;i<4;i++) await page.keyboard.press('Tab')
      await page.keyboard.press('End')
      await page.keyboard.press('x')
      await record('reject')
      const final=observations.at(-1)
      assert.equal(final.rows[9].value,'Locked')
      assert.equal(final.edits.at(-1),'Lockedx')
      report.cases[key]=observations
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report,null,2))
  } finally {await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
