const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const code=require('esbuild').buildSync({entryPoints:['dialog_control.jsx'],bundle:true,write:false}).outputFiles[0].text
const paths={
  initial:['rest','Tab','Shift+Tab','Escape','Tab','Enter','Tab','Space','Enter','outside','Tab','Enter','Escape','Tab','Enter','Escape'],
  reverse:['rest','Tab','Shift+Tab','Escape','Shift+Tab','Shift+Tab','Enter','Shift+Tab','Enter','Enter','Escape','Tab','Shift+Tab','Space','Tab','Space'],
  action:['rest','Tab','Space','Tab','Shift+Tab','Enter','Tab','Enter','Enter','outside','Shift+Tab','Enter','Escape','Tab','Enter','Shift+Tab'],
  triggerless:['rest','Tab','Shift+Tab','Enter','Tab','Space'],
  controlled:['rest','Tab','Enter','Enter','Tab','Enter','Shift+Tab','Enter','Space','Escape','Escape','Tab','Enter','Shift+Tab','Enter','Escape'],
  nested:['rest','Tab','Enter','Enter','Tab','Tab','Shift+Tab','Escape','Enter','Enter','Tab','Enter','Enter','Enter','outside','Escape']
}
if(process.argv.includes('--trailing')){
  for(const key of ['Tab','Shift+Tab']){
    paths[key==='Tab'?'trailing':'trailingReverse']=['rest','Escape',key,'Enter','Shift+Tab','Shift+Tab','Enter','Escape']
  }
}
async function run(){
  const root=fs.mkdtempSync('../../target/rust/dialog-control-web-')
  console.log(root)
  assert.equal(require('./node_modules/@fluentui/react-components/package.json').version,'9.75.0')
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const [mode,keys] of Object.entries(paths)){
      const page=await browser.newPage({viewport:{width:800,height:520},reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(v=>{window.nested=v==='nested';window.triggerless=v==='triggerless';window.trailing=v.startsWith("trailing");window.initial=window.trailing||window.triggerless||['initial','reverse','action'].includes(v)},mode)
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      const states=[]
      for(const action of keys){
        if(action==='outside') await page.mouse.click(24,240)
        else if(action!=='rest') await page.keyboard.press(action)
        await page.waitForTimeout(200)
        await settle(page)
        const state=await page.evaluate(()=>({
          log:document.querySelector('#log').textContent,
          focus:document.activeElement===document.body?null:document.activeElement.textContent,
          visible:[...document.querySelectorAll('[role=dialog]')].filter(e=>e.offsetWidth>0).map(e=>e.querySelector('h2').textContent)
        }))
        console.log(mode,action,state.log,state.focus,state.visible)
        states.push({action,...state})
        fs.writeFileSync(root+'/'+mode+'.json',JSON.stringify(states,null,2))
      }
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
