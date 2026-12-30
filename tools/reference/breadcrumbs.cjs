const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['breadcrumbs.jsx'],bundle:true,write:false}).outputFiles[0].text
const rtl=process.argv.includes('--rtl')
const links=process.argv.includes('--links')
const mixed=process.argv.includes('--mixed')
assert(!(links&&mixed))
async function run(){
  const root=fs.mkdtempSync('../../target/rust/breadcrumbs-'+(mixed?'mixed-':links?'links-':'')+(rtl?'rtl-':'')+'web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states={}
      const page=await browser.newPage({viewport:{width:360,height:180},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(config=>Object.assign(window,config),{dark:theme==='dark',links,rtl,mixed})
      await page.addScriptTag({content:code})
      await page.waitForSelector('button,a')
      await settle(page)
      const buttons=page.locator('button,a')
      const names=await buttons.allTextContents()
      const cdp=await page.context().newCDPSession(page)
      async function record(id){
        await settle(page)
        const frames=await capture(page,root+'/'+key+'-'+id+'.png',{store:root+'/frames'})
        const rows=await page.locator('li').evaluateAll(nodes=>nodes.map(el=>{
          const button=el.querySelector('button,a')
          const css=getComputedStyle(button||el)
          return {box:el.getBoundingClientRect().toJSON(),hidden:el.getAttribute('aria-hidden')==='true',
            explicitRole:button?.getAttribute('role'),
            tag:button?.localName,href:button?.getAttribute('href'),name:button?.textContent,current:button?.getAttribute('aria-current'),
            disabled:button?.disabled||button?.getAttribute('aria-disabled')==='true',
            focus:button===document.activeElement,color:css.color,font:css.font,padding:css.padding}
        }))
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        for(const row of rows.filter(r=>!r.hidden)){
          const controls=nodes.filter(n=>n.name?.value===row.name&&['button','link'].includes(n.role.value))
          assert.equal(controls.length,1)
          row.role=controls[0].role.value
          const properties=Object.fromEntries(controls[0].properties.map(p=>[p.name,p.value.value]))
          assert.equal(!!properties.disabled,row.disabled)
          assert.equal(!!properties.focused,row.focus)
          row.focusable=!!properties.focusable
        }
        states[id]={rows,frames,events:await page.evaluate(()=>window.events)}
      }
      await record('rest')
      const keys=links?['Tab','Enter','Tab','Tab','Space','Tab','Tab','Enter','Shift+Tab','Shift+Tab']:
        ['Tab','Enter','Tab','Tab','Space','Tab','Tab','Enter','Tab','Enter','Tab','Tab','Shift+Tab']
      for(const [i,k] of keys.entries()){
        await page.keyboard.press(k)
        await record('key'+i)
      }
      for(const i of [0,5,7]){
        const b=await buttons.nth(i).boundingBox()
        await page.mouse.move(Math.round(b.x+b.width/2),Math.round(b.y+b.height/2))
        await record('hover'+i)
        await page.mouse.down()
        await record('down'+i)
        await page.mouse.up()
        await record('up'+i)
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,names,states,browser:browser.version()},null,2))
      console.log(key,states.up7.events)
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
