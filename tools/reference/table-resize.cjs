const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['table-resize.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/table-resize-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:440,height:420},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(theme=>window.dark=theme==='dark',theme)
      await page.evaluate(noSelection=>window.noSelection=noSelection,process.argv.includes('--no-selection'))
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-TableResizeHandle')
      await settle(page)
      const cdp=await page.context().newCDPSession(page)
      const key=theme+'-'+scale,states=[]
      for(const action of ['start','Tab','Enter','ArrowRight','Shift+ArrowLeft','Escape','Enter','ArrowLeft','Space','Tab','Shift+Tab',[195,84],'down','up',[204,84],[195,84],'down',[230,84],[260,84],'up',[430,300],[260,84],'down',[50,84],'up',[10,300]]){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(action==='down')await page.mouse.down()
        else if(action==='up')await page.mouse.up()
        else if(action!=='start')await page.keyboard.press(action)
        await page.waitForTimeout(250)
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png')
        const boxes=await page.evaluate(()=>[...document.querySelectorAll('table,th,td,.fui-TableResizeHandle')].map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          return {x,y,width,height,cls:el.classList[0],valueText:el.ariaValueText,hidden:el.ariaHidden,tab:el.tabIndex,cursor:getComputedStyle(el).cursor,opacity:getComputedStyle(el).opacity,role:el.role,label:el.ariaLabel}
        }))
        const ax=(await cdp.send('Accessibility.getFullAXTree')).nodes.filter(n=>!n.ignored&&['separator','columnheader','table','button'].includes(n.role.value)).map(n=>({
          role:n.role.value,name:n.name?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        const status=await page.getByText(/^Width /).innerText()
        states.push({action,hashes,boxes,ax,status})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
