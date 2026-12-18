const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['tabs.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/tabs'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:360,height:360},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-TabList')
      const key=scheme+'-'+scale
      const tabs=page.locator('[role=tab]')
      const read=action=>page.evaluate(action=>{
        const all=Array.from(document.querySelectorAll('[role=tab]'))
        return {action,focused:all.indexOf(document.activeElement),changes:window.changes,
          selected:all.flatMap((n,i)=>n.ariaSelected==='true'?[i]:[])}
      },action)
      const trace=[]
      for(const action of ['Tab','ArrowRight','ArrowRight','ArrowRight','ArrowLeft','Home','End','Enter','Tab','Shift+Tab','Space']){
        await page.keyboard.press(action)
        trace.push(await read(action))
      }
      await page.reload()
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-TabList')
      const states={}
      for(const action of ['rest','hover','press','release','repeat','disabled','vertical']){
        if(action==='hover') await tabs.nth(1).hover()
        if(action==='press') await page.mouse.down()
        if(action==='release') await page.mouse.up()
        if(action==='repeat') await tabs.nth(1).click()
        if(action==='disabled') await tabs.nth(2).click({force:true})
        if(action==='vertical') await tabs.nth(13).click()
        // TabList schedules indicator translation after measuring the previous tab.
        await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
        await require('./stable.cjs').settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+action+'.png',{store:root+'/frames'})
        const rows=await tabs.evaluateAll(items=>items.map(el=>{
          function box(n){
            const {x,y,width,height}=n.getBoundingClientRect()
            const {color,fontSize,fontWeight,lineHeight,backgroundColor,padding,textAlign}=getComputedStyle(n)
            return {x,y,width,height,color,fontSize,fontWeight,lineHeight,backgroundColor,padding,textAlign}
          }
          return {root:box(el),text:box(el.querySelector('.fui-Tab__content')),disabled:el.disabled}
        }))
        assert.equal(rows.length,16)
          assert.ok(rows.every(row=>row.text.textAlign==='center'))
        states[action]={hashes,rows,...await read(action)}
      }
      report.cases[key]={states,trace}
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
