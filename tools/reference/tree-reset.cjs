const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['tree-reset.jsx'],bundle:true,write:false}).outputFiles[0].text
const shared = process.argv.includes('--shared')
async function run(){
  const root=fs.mkdtempSync('../../target/rust/tree-reset-'+(shared?'shared-':'')+'web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:440,height:420},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(theme=>window.dark=theme==='dark',theme)
      await page.evaluate(flag => window.shared = flag, shared)
      await page.addScriptTag({content:code})
      await page.waitForSelector('[role=treeitem]')
      await settle(page)
      const cdp=await page.context().newCDPSession(page)
      const key=theme+'-'+scale,states=[]
      for(const action of ['start','Tab','Tab','ArrowDown','Tab','Shift+Tab',[115,120],'down','up','ArrowRight','ArrowDown','Home','End','Tab','Shift+Tab']){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(action==='down')await page.mouse.down()
        else if(action==='up')await page.mouse.up()
        else if(action!=='start')await page.keyboard.press(action)
        await page.waitForTimeout(250)
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png')
        const boxes=await page.evaluate(()=>[...document.querySelectorAll('[role=tree],[role=treeitem],[role=group],.fui-TreeItemLayout')].map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          return {x,y,width,height,cls:el.classList[0],level:el.ariaLevel,role:el.role,label:el.ariaLabel}
        }))
        const ax=(await cdp.send('Accessibility.getFullAXTree')).nodes.filter(n=>!n.ignored&&['tree','treeitem','group','button'].includes(n.role.value)).map(n=>({
          role:n.role.value,name:n.name?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({action,hashes,boxes,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
