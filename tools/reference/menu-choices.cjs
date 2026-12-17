const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['menu-choices.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../.local/m10/menu-choices'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:256,height:360},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      const items=page.locator('[role=menuitemcheckbox],[role=menuitemradio]')
      await items.first().waitFor({timeout:3000})
      const states={}
      for(const action of ['rest','Grid','Guides','clearGrid','Locked','Name','Date','repeat','Sync','space','enter']){
        if(['space','enter'].includes(action)) await page.keyboard.press(action==='space'?'Space':'Enter')
        else if(action!=='rest'){
          const label={clearGrid:'Grid',repeat:'Date'}[action]||action
          await page.getByText(label,{exact:true}).click({force:true,timeout:3000})
          await page.mouse.move(1,1)
        }
        await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
        await require('./stable.cjs').settle(page)
        const hashes=await capture(page,root+'/'+scheme+'-'+scale+'-'+action+'.png')
        const rows=await items.evaluateAll(nodes=>nodes.map(el=>{
          function box(n){
            if(!n) return null
            const {x,y,width,height}=n.getBoundingClientRect()
            const css=getComputedStyle(n)
            return {x,y,width,height,fill:css.backgroundColor,ink:css.color,stroke:css.borderColor}
          }
          const range=document.createRange()
          range.selectNodeContents(el.querySelector('[class*=__content]'))
          const {x,y,width,height}=range.getBoundingClientRect()
          return {label:el.textContent,role:el.role,checked:el.ariaChecked==='true',disabled:el.ariaDisabled==='true',
            focused:document.activeElement===el,root:box(el),caption:{x,y,width,height},
            mark:box(el.querySelector('[class*=__checkmark],[class*=__switchIndicator]')),glyph:box(el.querySelector('svg'))}
        }))
        assert.equal(rows.length,6)
        states[action]={rows,hashes,events:await page.evaluate(()=>window.events)}
      }
      report.cases[scheme+'-'+scale]=states
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
