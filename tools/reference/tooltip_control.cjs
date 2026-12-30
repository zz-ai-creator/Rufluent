const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const code=require('esbuild').buildSync({entryPoints:['tooltip_control.jsx'],bundle:true,write:false}).outputFiles[0].text
const paths={
  controlled:['rest','Tab','Tab','Shift+Tab','Enter','Tab','Shift+Tab','Space','Escape','Escape','Enter','Escape','Tab','Enter','Escape','Enter','Enter'],
  local:['rest','Tab','Escape','Tab','Shift+Tab','Tab'],
  initial:['rest','Escape','Escape','Tab','Space','Escape','Tab']
}
async function run(){
  const root=fs.mkdtempSync('../../target/rust/tooltip-control-web-')
  console.log(root)
  assert.equal(require('./node_modules/@fluentui/react-components/package.json').version,'9.75.0')
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const [mode,keys] of Object.entries(paths)){
      const page=await browser.newPage({viewport:{width:480,height:320},reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(v=>window.mode=v,mode)
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      const states=[]
      for(const action of keys){
        if(action!=='rest') await page.keyboard.press(action)
        await page.waitForTimeout(200)
        await settle(page)
        const state=await page.evaluate(()=>({
          log:document.querySelector('#log').textContent,
          focus:document.activeElement===document.body?null:document.activeElement.textContent,
          visible:[...document.querySelectorAll('[role=tooltip]')].some(e=>e.offsetWidth>0)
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
