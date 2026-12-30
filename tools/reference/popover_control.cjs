const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const code=require('esbuild').buildSync({entryPoints:['popover_control.jsx'],bundle:true,write:false}).outputFiles[0].text
const paths={
  controlled:['rest','Tab','Enter','Space','Allow','Details','Inside','Escape','Escape','Inside','Escape','Details','Details','External','Allow','External','Escape','Allow','Escape'],
  local:['rest','Details','Details','Details','Escape','Details','Allow'],
  initial:['rest','Escape','Details','Allow']
}
async function run(){
  const root=fs.mkdtempSync('../../target/rust/popover-control-web-')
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
        let point
        if(['Details','Allow','External','Inside'].includes(action)){
          const b=await page.getByRole('button',{name:action,exact:true}).boundingBox({timeout:2500})
          point=[b.x+b.width/2,b.y+b.height/2]
          await page.mouse.click(...point)
        } else if(action!=='rest') await page.keyboard.press(action)
        await settle(page)
        const state=await page.evaluate(()=>({
          log:document.querySelector('#log').textContent,
          focus:document.activeElement===document.body?null:document.activeElement.textContent,
          expanded:document.querySelector('button').getAttribute('aria-expanded')==='true',
          visible:!!document.querySelector('.fui-PopoverSurface')
        }))
        assert.equal(state.expanded,state.visible)
        console.log(mode,action,state.log,state.focus,state.visible)
        states.push({action,point,...state})
        fs.writeFileSync(root+'/'+mode+'.json',JSON.stringify(states,null,2))
      }
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
