const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const {buttonHistory}=require('./button_history.cjs')
const status=process.argv[2]==='--status'
assert.equal(process.argv.length,status?3:2)
const code=require('esbuild').buildSync({entryPoints:['split_buttons.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/split-buttons-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states={}
      const page=await browser.newPage({offline:true,viewport:{width:320,height:520},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      await settle(page)
      const buttons=page.locator('button')
      const names=['Save','Export','Small','Large','Round','Square','Outline','Subtle','Clear','Locked']
        .flatMap(name=>[name,name+' options'])
      for(const name of names)assert.equal(await page.getByRole('button',{name,exact:true}).count(),1,name)
      async function record(name){
        const history=status?await buttonHistory(page,''):undefined
        const frames=await capture(page,root+'/'+key+'-'+name+'.png',{store:root+'/frames'})
        const rows=await buttons.evaluateAll(nodes=>nodes.map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          const style=getComputedStyle(el)
          return {x,y,width,height,focus:el===document.activeElement,disabled:el.disabled,
            expanded:el.getAttribute('aria-expanded'),background:style.backgroundColor,border:style.borderRightColor,
            radius:style.borderRadius,padding:style.padding,
            icons:[...el.querySelectorAll('svg')].map(svg=>svg.getBoundingClientRect().toJSON())}
        }))
        states[name]={frames,rows,history,events:await page.evaluate(()=>window.events)}
      }
      await record('rest')
      for(const [key,name] of [['Tab','main'],['Enter','save'],['Tab','menu'],['Space','open'],['Enter','close'],['Tab','brand'],['Tab','brandMenu']]){
        await page.keyboard.press(key)
        await record(name)
      }
      for(const i of [4,7,9,12,15,18,19]){
        const {x,y,width,height}=states.rest.rows[i]
        await page.mouse.click(x+width/2,y+height/2)
        await record('click'+i)
      }
      assert.deepEqual(states.click19.events,['P0','M0','M0','P2','M3','M4','P6','M7'])
      assert.equal(states.open.rows[1].expanded,'true')
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,names,states,browser:browser.version()},null,2))
      console.log(key,states.rest.rows.map(r=>[r.width,r.height]))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
