const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['info_control.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/info-control-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const initial of [false,true])for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=(initial?'initial':'controlled')+'-'+theme+'-'+scale,states=[]
      const page=await browser.newPage({viewport:{width:480,height:320},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(flags=>Object.assign(window,flags),{initial,dark:theme==='dark'})
      await page.addScriptTag({content:code})
      await page.waitForSelector('#log')
      const cdp=await page.context().newCDPSession(page)
      const sequence=initial?['start','Escape','Details','Tab','Shift+Tab','Space','External','Locked']:
        ['start','Tab','Enter','Space','Tab','Enter','Shift+Tab','Enter','Escape','Space','Tab','Allow','Details','Escape','External','Locked']
      for(const action of sequence){
        if(['Allow','Details','Locked','External'].includes(action)){
          const b=await page.getByRole('button',{name:action,exact:true}).boundingBox()
          await page.mouse.click(b.x+b.width/2,b.y+b.height/2)
        }else if(action!=='start')await page.keyboard.press(action)
        await settle(page)
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['button','note'].includes(n.role.value)).map(n=>({
          role:n.role.value,name:n.name.value,...Object.fromEntries(n.properties.map(p=>[p.name,p.value.value]))
        }))
        const details=ax.find(n=>n.name==='Details')
        assert.equal(details.expanded,ax.some(n=>n.role==='note'))
        assert.equal(ax.find(n=>n.name==='Locked').disabled,true)
        const f=ax.find(n=>n.focused)
        states.push({action,expanded:details.expanded,focus:f?[f.role,f.name]:null,log:await page.locator('#log').textContent()})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
