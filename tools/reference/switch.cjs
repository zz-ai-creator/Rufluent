const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['switch.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../.local/m10/switch'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:240,height:240},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Switch')
      const key=scheme+'-'+scale
      const item=page.locator('input').first()
      const states={}
      for(const state of ['rest','hover','press','checked','focus','enter','space']){
        if(state==='hover') await item.hover()
        if(state==='press') await page.mouse.down()
        if(state==='checked'){await page.mouse.up();await page.mouse.move(1,1)}
        if(state==='focus'){await page.keyboard.press('Tab');await page.keyboard.press('Shift+Tab')}
        if(state==='enter') await page.keyboard.press('Enter')
        if(state==='space') await page.keyboard.press('Space')
        const hashes=await capture(page,root+'/'+key+'-'+state+'.png')
        const rows=await page.locator('.fui-Switch').evaluateAll(items=>items.map(el=>{
          function box(n){
            const {x,y,width,height}=n.getBoundingClientRect()
            const {backgroundColor,color,borderColor,fontSize}=getComputedStyle(n)
            return {x,y,width,height,backgroundColor,color,borderColor,fontSize}
          }
          const input=el.querySelector('input')
          const track=el.querySelector('.fui-Switch__indicator')
          return {root:box(el),track:box(track),thumb:box(track.firstElementChild),label:box(el.querySelector('label')),
            checked:input.checked,disabled:input.disabled,focused:input===document.activeElement}
        }))
        assert.equal(rows.length,5)
        if(['focus','enter','space'].includes(state)) assert(rows[0].focused)
        states[state]={hashes,rows,changes:await page.evaluate(()=>window.changes)}
      }
      report.cases[key]=states
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
