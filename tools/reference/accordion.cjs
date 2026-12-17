const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['accordion.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(multiple){
  const root='../../.local/m10/accordion'+(multiple?'-multiple':'')
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:360,height:360},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(([v,m])=>{window.scheme=v;window.multiple=m},[scheme,multiple])
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Accordion')
      const key=scheme+'-'+scale
      const buttons=page.locator('button')
      const states={}
      const sequence=multiple?['rest','open','repeat','two','closeFirst','keepSecond','disabled','account','display','closeDisplay','closeAccount']:['rest','repeat','switch','disabled','collapse','expand','tab','space','enter']
      for(const action of sequence){
        const target={open:0,two:1,closeFirst:0,keepSecond:1,account:3,display:4,closeDisplay:4,closeAccount:3,repeat:0,switch:1,disabled:2,collapse:3,expand:4}[action]
        if(target!==undefined){
          await buttons.nth(target).click({force:true})
          await page.mouse.move(1,1)
        }
        if(action==='tab') await page.keyboard.press('Shift+Tab')
        if(action==='space') await page.keyboard.press('Space')
        if(action==='enter') await page.keyboard.press('Enter')
        await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
        await require('./stable.cjs').settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+action+'.png')
        const rows=await buttons.evaluateAll(nodes=>nodes.map(el=>{
          function box(n){
            if(!n) return null
            const {x,y,width,height}=n.getBoundingClientRect()
            const {fontSize,lineHeight,color,padding}=getComputedStyle(n)
            return {x,y,width,height,fontSize,lineHeight,color,padding}
          }
          const panel=el.closest('.fui-AccordionItem').querySelector('.fui-AccordionPanel')
          return {name:el.innerText,root:box(el),icon:box(el.querySelector('svg')),panel:box(panel),
            content:panel?.textContent,controls:el.getAttribute('aria-controls'),panelId:panel?.id,
            disabled:el.disabled,ariaDisabled:el.ariaDisabled==='true',expanded:el.ariaExpanded==='true',focused:el===document.activeElement}
        }))
        assert.equal(rows.length,6)
        states[action]={hashes,rows,events:await page.evaluate(()=>window.toggles)}
      }
      report.cases[key]=states
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run(process.argv[2]==='multiple').catch(e=>{console.error(e);process.exitCode=1})
