const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['breadcrumb.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/breadcrumb'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:360,height:240},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Breadcrumb')
      const key=scheme+'-'+scale
      const buttons=page.locator('button')
      const trace=[]
      const states={}
      for(const action of ['rest','hover','press','release','current','tab','enter','space','next']){
        if(action==='hover') await buttons.nth(1).hover()
        if(action==='press') await page.mouse.down()
        if(action==='release') await page.mouse.up()
        if(action==='current') await buttons.nth(2).click({force:true})
        if(action==='tab'){await page.mouse.move(1,1);await page.keyboard.press('Tab')}
        if(action==='enter') await page.keyboard.press('Enter')
        if(action==='space') await page.keyboard.press('Space')
        if(action==='next') await page.keyboard.press('Tab')
        await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
        const hashes=await capture(page,root+'/'+key+'-'+action+'.png')
        const rows=await page.locator('.fui-Breadcrumb__list > li').evaluateAll(items=>items.map(el=>{
          const node=el.querySelector('button,svg')
          const {x,y,width,height}=node.getBoundingClientRect()
          const {color,backgroundColor,fontSize,fontWeight,borderTopWidth,padding,borderRadius,borderColor,boxShadow}=getComputedStyle(node)
          return {x,y,width,height,color,backgroundColor,fontSize,fontWeight,borderTopWidth,padding,borderRadius,borderColor,boxShadow,
            hidden:el.getAttribute('aria-hidden'),label:node.getAttribute('aria-label'),current:node.getAttribute('aria-current'),
            disabled:node.getAttribute('aria-disabled'),glyph:node.querySelector('path')?.getAttribute('d')}
        }))
        assert.equal(rows.length,20)
        const interaction=await page.evaluate(()=>({focus:document.activeElement.getAttribute('aria-label'),events:window.activations}))
        const lists=await page.locator('nav').evaluateAll(nodes=>nodes.map(nav=>({
          name:nav.getAttribute('aria-label'),role:nav.querySelector('ol').getAttribute('role'),
          items:nav.querySelectorAll('li:not([aria-hidden="true"])').length
        })))
        assert.equal(lists.length,4)
        states[action]={hashes,rows,lists,...interaction}
      }
      report.cases[key]=states
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
