const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const {buttonHistory}=require('./button_history.cjs')
const status=process.argv[2]==='--status'
assert.equal(process.argv.length,status?3:2)
const code=require('esbuild').buildSync({entryPoints:['menu_buttons.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/menu-buttons-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states={}
      const page=await browser.newPage({offline:true,viewport:{width:320,height:400},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      await settle(page)
      const buttons=page.locator('button')
      const names=['Actions','Save','Downloads','More','Tools','Custom','Locked']
      for(const name of names)assert.equal(await page.getByRole('button',{name,exact:true}).count(),1,name)
      async function record(name){
        const history=status?await buttonHistory(page,''):undefined
        const frames=await capture(page,root+'/'+key+'-'+name+'.png',{store:root+'/frames'})
        const rows=await buttons.evaluateAll(nodes=>nodes.map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          const style=getComputedStyle(el)
          return {x,y,width,height,focus:el===document.activeElement,disabled:el.disabled,
            expanded:el.getAttribute('aria-expanded'),background:style.backgroundColor,border:style.borderColor,
            icons:[...el.querySelectorAll('svg')].map(svg=>svg.getBoundingClientRect().toJSON())}
        }))
        states[name]={frames,rows,history,events:await page.evaluate(()=>window.events)}
      }
      await record('rest')
      await page.keyboard.press('Tab');await record('focus')
      await page.keyboard.press('Space');await record('expanded')
      await page.keyboard.press('Enter');await record('closed')
      await page.keyboard.press('Tab');await record('small')
      for(const i of [2,3,4,5,6]){
        const {x,y,width,height}=states.rest.rows[i].icons.at(-1)
        await page.mouse.click(x+width/2,y+height/2)
        await record('click'+i)
      }
      assert.deepEqual(states.click6.events,[0,0,2,3,4,5])
      assert.equal(states.expanded.rows[0].expanded,'true')
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,names,states,browser:browser.version()},null,2))
      console.log(key,states.rest.rows.map(r=>[r.width,r.height]))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
